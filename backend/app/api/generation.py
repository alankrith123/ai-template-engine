"""AI features: model status, outline editing, and streaming section generation."""

import asyncio
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_project, get_section
from app.core.outline import propose_outline
from app.core.retrieval import retrieve
from app.core.writer import WORD_TARGETS, WRITER_SYSTEM, build_section_prompt, resolve_citations, strip_title_heading
from app.db import SessionLocal, get_db
from app.llm import LLMError, get_llm
from app.models import Project, Section, utcnow
from app.schemas import ProjectOut, SectionOut

router = APIRouter(tags=["ai"])


class LLMStatusOut(BaseModel):
    provider: str
    model: str
    ready: bool
    detail: str


@router.get("/llm/status", response_model=LLMStatusOut)
async def llm_status():
    status = await get_llm().status()
    return LLMStatusOut(**status.__dict__)


# ---------- outline assistant ----------


class OutlineAssistRequest(BaseModel):
    instruction: str = Field(min_length=2, max_length=2000)


class OutlineAssistResponse(BaseModel):
    message: str
    project: ProjectOut


_CLEAR_WORDS = re.compile(r"\b(clear|remove all|delete all|start over|empty|from scratch)\b", re.I)


@router.post("/projects/{project_id}/outline/assist", response_model=OutlineAssistResponse)
async def outline_assist(body: OutlineAssistRequest, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    try:
        reply = await propose_outline(get_llm(), project, body.instruction)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if not reply.sections and project.sections and not _CLEAR_WORDS.search(body.instruction):
        raise HTTPException(status_code=502, detail="The AI returned an empty outline, so nothing was changed. Try rephrasing.")

    existing = {s.id: s for s in project.sections}
    ordered: list[Section] = []
    for position, item in enumerate(reply.sections):
        section = existing.pop(item.id, None) if item.id else None
        if section is None:
            section = Section(project_id=project.id)
        section.title, section.tone, section.length, section.focus = item.title, item.tone or project.tone, item.length, item.focus
        section.position = position
        ordered.append(section)
    for removed in existing.values():
        db.delete(removed)
    project.sections = ordered
    project.touch()
    db.commit()
    db.refresh(project)
    return OutlineAssistResponse(message=reply.message, project=ProjectOut.model_validate(project))


# ---------- section generation (Server-Sent Events) ----------


class GenerateRequest(BaseModel):
    document_ids: list[str] | None = None  # limit sources to these documents
    max_sources: int = Field(default=6, ge=1, le=12)


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _update_section(section_id: str, **values) -> dict | None:
    with SessionLocal() as db:
        section = db.get(Section, section_id)
        if section is None:  # deleted while generating
            return None
        for key, value in values.items():
            setattr(section, key, value)
        if section.project:
            section.project.touch()
        db.commit()
        return SectionOut.model_validate(section).model_dump(mode="json")


@router.post("/projects/{project_id}/sections/{section_id}/generate")
async def generate_section(
    section_id: str,
    body: GenerateRequest | None = None,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
):
    """Stream the section as it is written. Events: sources, delta (text pieces), done (saved section) or error."""
    body = body or GenerateRequest()
    section = get_section(project, section_id, db)
    if not any(d.status == "ready" for d in project.documents):
        raise HTTPException(status_code=400, detail="Upload at least one document and wait until it's ready.")
    query = f"{section.title}. {section.focus}".strip()
    sources = retrieve(db, project.id, query, k=body.max_sources, document_ids=body.document_ids)
    if not sources:
        # Broad sections ("Executive Summary", "Conclusion") often match nothing strongly:
        # fall back to the best passages available rather than refusing.
        sources = retrieve(db, project.id, query, k=body.max_sources, document_ids=body.document_ids, min_score=-1.0)
    if not sources:
        raise HTTPException(
            status_code=422,
            detail="No searchable text in the selected documents. Upload more sources or wait for processing to finish.",
        )

    prompt = build_section_prompt(project, section, sources)
    max_tokens = int(WORD_TARGETS.get(section.length, 250) * 2.5) + 200
    title, had_content = section.title, bool(section.content.strip())
    llm = get_llm()

    async def events():
        yield _sse(
            {
                "type": "sources",
                "sources": [
                    {"number": i, "filename": s.filename, "location": s.location, "score": s.score}
                    for i, s in enumerate(sources, 1)
                ],
            }
        )
        _update_section(section_id, status="generating", error=None)
        parts: list[str] = []
        try:
            async for piece in llm.stream(prompt, system=WRITER_SYSTEM, temperature=0.3, max_tokens=max_tokens):
                parts.append(piece)
                yield _sse({"type": "delta", "text": piece})
            text, citations = resolve_citations(strip_title_heading("".join(parts), title), sources)
            if not text:
                raise LLMError("The model returned an empty reply. Try again.")
            saved = _update_section(
                section_id, content=text, citations=citations, status="done", error=None, generated_at=utcnow()
            )
            yield _sse({"type": "done", "section": saved})
        except LLMError as exc:
            _update_section(section_id, status="done" if had_content else "error", error=str(exc))
            yield _sse({"type": "error", "message": str(exc)})
        except (asyncio.CancelledError, GeneratorExit):
            # The browser stopped listening (closed tab or pressed Stop): keep the previous content.
            _update_section(section_id, status="done" if had_content else "empty")
            raise

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}
    )
