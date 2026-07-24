from app.exceptions import ForbiddenError, NotFoundError
from app.models.task import Task
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository


class TaskService:
    def __init__(self, task_repository: TaskRepository, project_repository: ProjectRepository):
        self.task_repository = task_repository
        self.project_repository = project_repository

    def _get_owned_project_or_raise(self, project_id: int, user_id: int):
        project = self.project_repository.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        if project.owner_id != user_id:
            raise ForbiddenError("You do not have access to this project")
        return project

    def create_task(self, project_id: int, user_id: int, **fields) -> Task:
        # 1. project must exist, 2. caller must own it, 3. field validation
        # already happened at the pydantic schema layer before this is called.
        self._get_owned_project_or_raise(project_id, user_id)
        return self.task_repository.create(project_id=project_id, **fields)

    def list_tasks(self, project_id: int, user_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
        self._get_owned_project_or_raise(project_id, user_id)
        return self.task_repository.get_all_by_project(project_id, skip=skip, limit=limit)

    def _get_owned_task_or_raise(self, task_id: int, user_id: int) -> Task:
        # Look up the task, then its parent project, then verify the
        # authenticated user owns that parent project.
        task = self.task_repository.get_with_project(task_id)
        if task is None:
            raise NotFoundError("Task not found")
        if task.project.owner_id != user_id:
            raise ForbiddenError("You do not have access to this task")
        return task

    def get_task(self, task_id: int, user_id: int) -> Task:
        return self._get_owned_task_or_raise(task_id, user_id)

    def update_task(self, task_id: int, user_id: int, update_data: dict) -> Task:
        task = self._get_owned_task_or_raise(task_id, user_id)
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        return self.task_repository.update(task, clean_data)

    def delete_task(self, task_id: int, user_id: int) -> None:
        task = self._get_owned_task_or_raise(task_id, user_id)
        self.task_repository.delete(task)
