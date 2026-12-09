"""Edit a project's outline from a plain-English instruction."""

import json
import re

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.llm import LLMError, LLMProvider
from app.models import Project

OUTLINE_SYSTEM = """You edit document outlines. You receive the current outline as JSON and an instruction.
Reply with JSON only, in exactly this shape:
{"message": "<one sentence telling the user what you changed>",
 "sections": [{"id": "<existing id, or null for a new section>", "title": "...", "tone": "...", "length": "short|medium|long", "focus": "..."}]}
Rules:
- Return the COMPLETE outline in the order it should appear, not just the changes.
- Keep the "id" of every section you keep or modify; use null only for brand-new sections.
- Leave sections the instruction doesn't mention exactly as they were.
- "tone" is one or two words (e.g. formal, persuasive, analytical). "focus" is a short phrase saying what the section should cover.
- "length" maps word counts: short ~120 words, medium ~250, long ~450."""


class OutlineItem(BaseModel):
    id: str | None = None
    title: str = Field(min_length=1, max_length=200)
    tone: str = "professional"
    length: str = "medium"
    focus: str = ""

    @field_validator("length", mode="before")
    @classmethod
    def _length(cls, v):
        v = str(v or "medium").lower()
        return v if v in ("short", "medium", "long") else "medium"

    @field_validator("tone", "focus", mode="before")
    @classmethod
    def _text(cls, v):
        return str(v or "").strip()[:2000]


class OutlineReply(BaseModel):
    message: str = "Outline updated."
    sections: list[OutlineItem]


def outline_json(project: Project) -> str:
    return json.dumps(
        [{"id": s.id, "title": s.title, "tone": s.tone, "length": s.length, "focus": s.focus} for s in project.sections],
        indent=2,
    )


async def propose_outline(llm: LLMProvider, project: Project, instruction: str) -> OutlineReply:
    prompt = f"DOCUMENT: {project.name}\n\nCURRENT OUTLINE:\n{outline_json(project)}\n\nINSTRUCTION: {instruction}\n\nReply with the JSON now."
    raw = await llm.complete(prompt, system=OUTLINE_SYSTEM, temperature=0.2, max_tokens=2048, json_mode=True)
    return parse_outline_reply(raw)


def parse_outline_reply(raw: str) -> OutlineReply:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError("The AI's reply wasn't a valid outline. Try rephrasing the instruction.")
    try:
        data = json.loads(text[start : end + 1])
        if isinstance(data, dict) and "sections" not in data and isinstance(data.get("outline"), list):
            data["sections"] = data.pop("outline")
        return OutlineReply.model_validate(data)
    except (ValueError, ValidationError) as exc:
        raise LLMError("The AI's reply wasn't a valid outline. Try rephrasing the instruction.") from exc
