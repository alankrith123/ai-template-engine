"""Export a project to DOCX or PPTX, list past exports and download them."""

import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_project
from app.config import settings
from app.core.document import assemble
from app.core.exporters import write_docx, write_pptx
from app.db import get_db
from app.models import Export, Project
from app.schemas import ExportOut

router = APIRouter(tags=["exports"])

MEDIA_TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


class ExportRequest(BaseModel):
    format: Literal["docx", "pptx"]


def _get_export(project: Project, export_id: str, db: Session) -> Export:
    export = db.get(Export, export_id)
    if export is None or export.project_id != project.id:
        raise HTTPException(status_code=404, detail="Export not found")
    return export


def _safe_name(title: str) -> str:
    name = re.sub(r"[^\w\s-]", "", title).strip()
    return re.sub(r"\s+", "_", name)[:60] or "document"


@router.post("/projects/{project_id}/exports", response_model=ExportOut, status_code=201)
async def create_export(body: ExportRequest, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    document = assemble(project)
    if not document.has_content:
        raise HTTPException(status_code=400, detail="Generate at least one section before exporting.")
    filename = f"{_safe_name(project.name)}_{datetime.now():%Y%m%d_%H%M%S}.{body.format}"
    path = settings.project_dir(project.id) / "exports" / filename
    writer = write_docx if body.format == "docx" else write_pptx
    await run_in_threadpool(writer, document, path)  # building files is CPU work; keep the event loop free
    export = Export(project_id=project.id, format=body.format, filename=filename, stored_path=str(path), size_bytes=path.stat().st_size)
    db.add(export)
    project.touch()
    db.commit()
    db.refresh(export)
    return export


@router.get("/projects/{project_id}/exports", response_model=list[ExportOut])
def list_exports(project: Project = Depends(get_project)):
    return project.exports


@router.get("/projects/{project_id}/exports/{export_id}/download")
def download_export(export_id: str, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    export = _get_export(project, export_id, db)
    path = Path(export.stored_path)
    if not path.exists():
        raise HTTPException(status_code=410, detail="The file is no longer on the server. Export again.")
    return FileResponse(path, media_type=MEDIA_TYPES[export.format], filename=export.filename)


@router.delete("/projects/{project_id}/exports/{export_id}", status_code=204)
def delete_export(export_id: str, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    export = _get_export(project, export_id, db)
    Path(export.stored_path).unlink(missing_ok=True)
    db.delete(export)
    db.commit()
    return Response(status_code=204)
