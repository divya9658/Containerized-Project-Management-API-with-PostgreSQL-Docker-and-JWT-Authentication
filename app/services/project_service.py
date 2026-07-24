from app.exceptions import ForbiddenError, NotFoundError
from app.models.project import Project
from app.repositories.project_repository import ProjectRepository


class ProjectService:
    def __init__(self, project_repository: ProjectRepository):
        self.project_repository = project_repository

    def create_project(self, name: str, description: str | None, owner_id: int) -> Project:
        return self.project_repository.create(name=name, description=description, owner_id=owner_id)

    def list_projects(self, owner_id: int, skip: int = 0, limit: int = 100) -> list[Project]:
        return self.project_repository.get_all_by_owner(owner_id, skip=skip, limit=limit)

    def _get_owned_project_or_raise(self, project_id: int, user_id: int) -> Project:
        project = self.project_repository.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project not found")
        if project.owner_id != user_id:
            # 404 (rather than 403) is used at the router layer to avoid
            # confirming the resource's existence to non-owners; the service
            # simply signals "not authorized" here.
            raise ForbiddenError("You do not have access to this project")
        return project

    def get_project(self, project_id: int, user_id: int) -> Project:
        return self._get_owned_project_or_raise(project_id, user_id)

    def update_project(self, project_id: int, user_id: int, update_data: dict) -> Project:
        project = self._get_owned_project_or_raise(project_id, user_id)
        # Drop unset fields so a partial payload never nulls out other columns.
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        return self.project_repository.update(project, clean_data)

    def delete_project(self, project_id: int, user_id: int) -> None:
        project = self._get_owned_project_or_raise(project_id, user_id)
        # Cascade (ORM + DB-level ON DELETE CASCADE) removes child tasks.
        self.project_repository.delete(project)
