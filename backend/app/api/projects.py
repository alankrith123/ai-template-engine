"""Projects and their outline sections."""

import shutil

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_project, get_section
from app.config import settings
from app.core.vector_store import drop_index
from app.db import get_db
from app.models import Document, Project, Section
from app.presets import PRESETS
from app.schemas import (
    PresetOut,
    ProjectCreate,
    ProjectOut,
    ProjectSummary,
    ProjectUpdate,
    SectionCreate,
    SectionOrder,
    SectionOut,
    SectionUpdate,
)

router = APIRouter(tags=["projects"])


@router.get("/presets", response_model=list[PresetOut])
def list_presets():
    return list(PRESETS.values())


@router.get("/projects", response_model=list[ProjectSummary])
def list_projects(db: Session = Depends(get_db)):
    doc_counts = dict(db.execute(select(Document.project_id, func.count()).group_by(Document.project_id)).all())
    section_counts = dict(db.execute(select(Section.project_id, func.count()).group_by(Section.project_id)).all())
    generated_counts = dict(
        db.execute(
            select(Section.project_id, func.count()).where(Section.status == "done").group_by(Section.project_id)
        ).all()
    )
    projects = db.scalars(select(Project).order_by(Project.updated_at.desc())).all()
    return [
        ProjectSummary(
            id=p.id,
            name=p.name,
            description=p.description,
            created_at=p.created_at,
            updated_at=p.updated_at,
            document_count=doc_counts.get(p.id, 0),
            section_count=section_counts.get(p.id, 0),
            generated_count=generated_counts.get(p.id, 0),
        )
        for p in projects
    ]


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    preset = PRESETS.get(body.preset)
    if preset is None:
        raise HTTPException(status_code=400, detail=f"Unknown preset '{body.preset}'")
    project = Project(name=body.name.strip(), description=body.description.strip())
    project.sections = [Section(position=i, **s.model_dump()) for i, s in enumerate(preset.sections)]
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectOut)
def read_project(project: Project = Depends(get_project)):
    return project


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(body: ProjectUpdate, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(project, field, value.strip() if isinstance(value, str) else value)
    project.touch()
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project: Project = Depends(get_project), db: Session = Depends(get_db)):
    project_id = project.id
    db.delete(project)
    db.commit()
    drop_index(project_id)
    shutil.rmtree(settings.project_dir(project_id), ignore_errors=True)
    return Response(status_code=204)


# ---------- sections ----------


def _renumber(project: Project) -> None:
    for i, section in enumerate(sorted(project.sections, key=lambda s: s.position)):
        section.position = i


@router.post("/projects/{project_id}/sections", response_model=SectionOut, status_code=201)
def add_section(body: SectionCreate, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    data = body.model_dump(exclude={"position"})
    count = len(project.sections)
    position = count if body.position is None else max(0, min(body.position, count))
    for s in project.sections:
        if s.position >= position:
            s.position += 1
    section = Section(position=position, **data)
    project.sections.append(section)
    project.touch()
    db.commit()
    db.refresh(section)
    return section


@router.patch("/projects/{project_id}/sections/{section_id}", response_model=SectionOut)
def update_section(
    section_id: str, body: SectionUpdate, project: Project = Depends(get_project), db: Session = Depends(get_db)
):
    section = get_section(project, section_id, db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(section, field, value)
    if "content" in body.model_fields_set and body.content is not None:
        section.status = "done" if body.content.strip() else "empty"
    project.touch()
    db.commit()
    db.refresh(section)
    return section


@router.delete("/projects/{project_id}/sections/{section_id}", status_code=204)
def delete_section(section_id: str, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    section = get_section(project, section_id, db)
    project.sections.remove(section)
    _renumber(project)
    project.touch()
    db.commit()
    return Response(status_code=204)


@router.put("/projects/{project_id}/sections/order", response_model=list[SectionOut])
def reorder_sections(body: SectionOrder, project: Project = Depends(get_project), db: Session = Depends(get_db)):
    by_id = {s.id: s for s in project.sections}
    if set(body.section_ids) != set(by_id) or len(body.section_ids) != len(by_id):
        raise HTTPException(status_code=400, detail="section_ids must list every section of the project exactly once")
    for i, section_id in enumerate(body.section_ids):
        by_id[section_id].position = i
    project.touch()
    db.commit()
    return sorted(project.sections, key=lambda s: s.position)
