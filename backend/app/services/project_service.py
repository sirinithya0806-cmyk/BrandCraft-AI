from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import Project
from app.schemas import ProjectCreate, ProjectUpdate


def create_project(
    db: Session, payload: ProjectCreate, user_id: Optional[int] = None
) -> Project:
    """Create and persist a new BrandCraft project owned by user_id."""
    project = Project(**payload.model_dump(), user_id=user_id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def list_projects(db: Session, user_id: Optional[int] = None) -> list[Project]:
    """Return branding projects scoped to user_id when provided."""
    query = db.query(Project)
    if user_id is not None:
        query = query.filter(Project.user_id == user_id)
    return query.order_by(Project.updated_at.desc(), Project.created_at.desc()).all()


def get_project_or_404(
    db: Session,
    project_id: int,
    include_relations: bool = False,
    user_id: Optional[int] = None,
) -> Project:
    """Fetch a project by ID, raising 404 if missing or 403 if not owned by user_id."""
    query = db.query(Project)
    if include_relations:
        query = query.options(
            joinedload(Project.brand_identities),
            joinedload(Project.generated_contents),
            joinedload(Project.generated_assets),
            joinedload(Project.uploaded_documents),
        )
    project = query.filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} was not found.",
        )
    if user_id is not None and project.user_id is not None and project.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this project.",
        )
    return project


def update_project(
    db: Session,
    project_id: int,
    payload: ProjectUpdate,
    user_id: Optional[int] = None,
) -> Project:
    """Update fields on an existing owned project."""
    project = get_project_or_404(db, project_id, user_id=user_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )
    for field, value in updates.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(
    db: Session, project_id: int, user_id: Optional[int] = None
) -> None:
    """Delete an owned project and its related records."""
    project = get_project_or_404(db, project_id, user_id=user_id)
    db.delete(project)
    db.commit()
