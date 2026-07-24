from fastapi import APIRouter, Depends, Query, status

from app.dependencies import get_current_user, get_task_service
from app.models.user import User
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services.task_service import TaskService

# Nested router: tasks scoped under a specific project.
project_tasks_router = APIRouter(prefix="/api/projects/{project_id}/tasks", tags=["tasks"])

# Standalone router: direct task access by id.
tasks_router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@project_tasks_router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    project_id: int,
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    return task_service.create_task(
        project_id=project_id,
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        due_date=payload.due_date,
    )


@project_tasks_router.get("", response_model=list[TaskOut])
def list_tasks(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    return task_service.list_tasks(project_id, current_user.id, skip=skip, limit=limit)


@tasks_router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    return task_service.get_task(task_id, current_user.id)


@tasks_router.put("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    return task_service.update_task(task_id, current_user.id, payload.model_dump())


@tasks_router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task_service.delete_task(task_id, current_user.id)
    return None
