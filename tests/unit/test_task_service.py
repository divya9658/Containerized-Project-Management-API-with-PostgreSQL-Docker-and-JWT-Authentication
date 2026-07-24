"""
Pure unit tests for TaskService, using lightweight fakes for both
TaskRepository and ProjectRepository so no database is involved.
"""
import pytest

from app.exceptions import ForbiddenError, NotFoundError
from app.services.task_service import TaskService


class FakeProject:
    def __init__(self, id, owner_id):
        self.id = id
        self.owner_id = owner_id


class FakeTask:
    def __init__(self, id, project_id, title="Task", status="TODO"):
        self.id = id
        self.project_id = project_id
        self.title = title
        self.status = status
        self.project = None  # populated by FakeTaskRepository.get_with_project


class FakeProjectRepository:
    def __init__(self, projects=None):
        self._projects = {p.id: p for p in (projects or [])}

    def get_by_id(self, project_id):
        return self._projects.get(project_id)


class FakeTaskRepository:
    def __init__(self, tasks=None, projects_by_id=None):
        self._tasks = {t.id: t for t in (tasks or [])}
        self._projects_by_id = projects_by_id or {}
        self.deleted_ids = []

    def create(self, project_id, **fields):
        new_id = max(self._tasks.keys(), default=0) + 1
        task = FakeTask(new_id, project_id, **fields)
        self._tasks[new_id] = task
        return task

    def get_all_by_project(self, project_id, skip=0, limit=100):
        return [t for t in self._tasks.values() if t.project_id == project_id]

    def get_by_id(self, task_id):
        return self._tasks.get(task_id)

    def get_with_project(self, task_id):
        task = self._tasks.get(task_id)
        if task is not None:
            task.project = self._projects_by_id.get(task.project_id)
        return task

    def update(self, task, update_data):
        for field, value in update_data.items():
            setattr(task, field, value)
        return task

    def delete(self, task):
        self.deleted_ids.append(task.id)
        del self._tasks[task.id]


@pytest.fixture()
def project_and_task():
    project = FakeProject(id=10, owner_id=42)
    task = FakeTask(id=1, project_id=10, title="Do the thing")
    return project, task


def _build_service(project, task):
    project_repo = FakeProjectRepository([project])
    task_repo = FakeTaskRepository([task], projects_by_id={project.id: project})
    return TaskService(task_repo, project_repo), task_repo, project_repo


def test_create_task_succeeds_for_project_owner(project_and_task):
    project, _ = project_and_task
    task_repo = FakeTaskRepository(projects_by_id={project.id: project})
    project_repo = FakeProjectRepository([project])
    service = TaskService(task_repo, project_repo)

    task = service.create_task(project_id=project.id, user_id=42, title="New task")

    assert task.project_id == project.id
    assert task.title == "New task"


def test_create_task_raises_forbidden_for_non_owner(project_and_task):
    project, _ = project_and_task
    task_repo = FakeTaskRepository(projects_by_id={project.id: project})
    project_repo = FakeProjectRepository([project])
    service = TaskService(task_repo, project_repo)

    with pytest.raises(ForbiddenError):
        service.create_task(project_id=project.id, user_id=999, title="Sneaky task")


def test_create_task_raises_not_found_for_missing_project():
    task_repo = FakeTaskRepository()
    project_repo = FakeProjectRepository()
    service = TaskService(task_repo, project_repo)

    with pytest.raises(NotFoundError):
        service.create_task(project_id=999, user_id=42, title="Orphan task")


def test_get_task_returns_task_for_owner(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    result = service.get_task(task_id=task.id, user_id=42)

    assert result is task


def test_get_task_raises_not_found_for_missing_task(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    with pytest.raises(NotFoundError):
        service.get_task(task_id=999, user_id=42)


def test_get_task_raises_forbidden_when_parent_project_not_owned(project_and_task):
    """Task ownership is derived by navigating task -> project -> owner_id,
    exactly as required, without ever loading a real DB relationship."""
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    with pytest.raises(ForbiddenError):
        service.get_task(task_id=task.id, user_id=999)


def test_update_task_applies_changes_for_owner(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    updated = service.update_task(task_id=task.id, user_id=42, update_data={"status": "DONE"})

    assert updated.status == "DONE"


def test_update_task_raises_forbidden_for_non_owner(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    with pytest.raises(ForbiddenError):
        service.update_task(task_id=task.id, user_id=999, update_data={"status": "DONE"})

    assert task.status == "TODO"


def test_delete_task_removes_via_repository_for_owner(project_and_task):
    project, task = project_and_task
    service, task_repo, _ = _build_service(project, task)

    service.delete_task(task_id=task.id, user_id=42)

    assert task_repo.deleted_ids == [task.id]


def test_delete_task_raises_forbidden_for_non_owner(project_and_task):
    project, task = project_and_task
    service, task_repo, _ = _build_service(project, task)

    with pytest.raises(ForbiddenError):
        service.delete_task(task_id=task.id, user_id=999)

    assert task_repo.deleted_ids == []


def test_list_tasks_requires_project_ownership(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    with pytest.raises(ForbiddenError):
        service.list_tasks(project_id=project.id, user_id=999)


def test_list_tasks_returns_tasks_for_owned_project(project_and_task):
    project, task = project_and_task
    service, _, _ = _build_service(project, task)

    result = service.list_tasks(project_id=project.id, user_id=42)

    assert result == [task]
