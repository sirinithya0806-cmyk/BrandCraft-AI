from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.schemas import ProjectCreate, ProjectDetailOut, ProjectOut, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new branding project owned by the authenticated user."""
    return project_service.create_project(db, payload, user_id=current_user.user_id)


@router.get("/", response_model=list[ProjectOut])
def get_all_projects(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List all saved branding projects owned by the authenticated user."""
    return project_service.list_projects(db, user_id=current_user.user_id)


@router.get("/{project_id}", response_model=ProjectDetailOut)
def get_project(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve an owned project along with its identities, content, assets, and documents."""
    return project_service.get_project_or_404(
        db, project_id, include_relations=True, user_id=current_user.user_id
    )


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Update an owned project's business profile."""
    return project_service.update_project(
        db, project_id, payload, user_id=current_user.user_id
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an owned project and its associated records."""
    project_service.delete_project(db, project_id, user_id=current_user.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
