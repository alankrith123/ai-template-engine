"""Upload, list, retry and delete a project's source documents; search their contents."""

import os
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_project
from app.config import settings
from app.core.indexing import process_document, remove_document_vectors
from app.core.ingestion import FILE_TYPES, file_type_for
from app.core.retrieval import retrieve
from app.db import get_db
from app.models import Chunk, Document, Project, new_id
from app.schemas import DocumentOut

router = APIRouter(tags=["documents"])

CHUNK = 1024 * 1024


class SearchHit(BaseModel):
    chunk_id: int
    document_id: str
    filename: str
    location: str
    text: str
    score: float


def _get_document(project: Project, document_id: str, db: Session) -> Document:
    doc = db.get(Document, document_id)
    if doc is None or doc.project_id != project.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.get("/projects/{project_id}/documents", response_model=list[DocumentOut])
def list_documents(project: Project = Depends(get_project)):
    return project.documents


@router.post("/projects/{project_id}/documents", response_model=list[DocumentOut], status_code=202)
async def upload_documents(
    background: BackgroundTasks,
    files: list[UploadFile] = File(...),
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
):
    """Save the files and process them in the background. Poll the list to watch their status."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    for f in files:
        if not file_type_for(f.filename or ""):
            supported = ", ".join(sorted(FILE_TYPES))
            raise HTTPException(status_code=415, detail=f"'{f.filename}' is not a supported file type. Supported: {supported}")

    upload_dir = settings.project_dir(project.id) / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    limit = settings.max_upload_mb * 1024 * 1024
    created: list[Document] = []
    for f in files:
        doc_id = new_id()
        path = upload_dir / f"{doc_id}{Path(f.filename).suffix.lower()}"
        size = 0
        with open(path, "wb") as out:
            while chunk := await f.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    out.close()
                    path.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail=f"'{f.filename}' is larger than {settings.max_upload_mb} MB")
                out.write(chunk)
        if size == 0:
            path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"'{f.filename}' is empty")
        doc = Document(
            id=doc_id,
            project_id=project.id,
            filename=os.path.basename(f.filename),
            file_type=file_type_for(f.filename),
            size_bytes=size,
            stored_path=str(path),
        )
        db.add(doc)
        created.append(doc)
    project.touch()
    db.commit()
    for doc in created:
        background.add_task(process_document, doc.id)
    return created


@router.post("/projects/{project_id}/documents/{document_id}/retry", response_model=DocumentOut, status_code=202)
def retry_document(
    document_id: str, background: BackgroundTasks, project: Project = Depends(get_project), db: Session = Depends(get_db)
):
    doc = _get_document(project, document_id, db)
    if doc.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="The document is already being processed")
    old_ids = list(db.scalars(select(Chunk.id).where(Chunk.document_id == doc.id)))
    remove_document_vectors(project.id, old_ids)
    for chunk in list(doc.chunks):
        db.delete(chunk)
    doc.status, doc.error, doc.chunk_count = "queued", None, 0
    db.commit()
    background.add_task(process_document, doc.id)
    return doc


@router.delete("/projects/{project_id}/documents/{document_id}", status_code=204)
def delete_document(document_id: str, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    doc = _get_document(project, document_id, db)
    chunk_ids = list(db.scalars(select(Chunk.id).where(Chunk.document_id == doc.id)))
    remove_document_vectors(project.id, chunk_ids)
    Path(doc.stored_path).unlink(missing_ok=True)
    db.delete(doc)
    project.touch()
    db.commit()
    return Response(status_code=204)


@router.get("/projects/{project_id}/search", response_model=list[SearchHit])
def search(
    q: str = Query(min_length=1, max_length=500),
    k: int = Query(default=6, ge=1, le=30),
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
):
    return [SearchHit(**{f: getattr(hit, f) for f in SearchHit.model_fields}) for hit in retrieve(db, project.id, q, k)]
