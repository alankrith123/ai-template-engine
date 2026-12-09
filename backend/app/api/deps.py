"""Shared helpers for the API routers."""

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Project, Section


def get_project(project_id: str, db: Session = Depends(get_db)) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def get_section(project: Project, section_id: str, db: Session) -> Section:
    section = db.get(Section, section_id)
    if section is None or section.project_id != project.id:
        raise HTTPException(status_code=404, detail="Section not found")
    return section
