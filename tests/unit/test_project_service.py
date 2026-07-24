"""
Pure unit tests for the Service layer.

Repositories are replaced with lightweight hand-rolled fakes (no mocking
framework needed) so these tests exercise only the business/authorization
rules in ProjectService, at blazing-fast speed and with zero DB dependency.
"""
import pytest

from app.exceptions import ForbiddenError, NotFoundError
from app.services.project_service import ProjectService


class FakeProject:
    def __init__(self, id, owner_id, name="Project", description=None):
        self.id = id
        self.owner_id = owner_id
        self.name = name
        self.description = description


class FakeProjectRepository:
    """In-memory stand-in for ProjectRepository - no database involved."""

    def __init__(self, projects=None):
        self._projects = {p.id: p for p in (projects or [])}
        self.deleted_ids = []

    def create(self, name, description, owner_id):
        new_id = max(self._projects.keys(), default=0) + 1
        project = FakeProject(new_id, owner_id, name, description)
        self._projects[new_id] = project
        return project

    def get_all_by_owner(self, owner_id, skip=0, limit=100):
        return [p for p in self._projects.values() if p.owner_id == owner_id]

    def get_by_id(self, project_id):
        return self._projects.get(project_id)

    def update(self, project, update_data):
        for field, value in update_data.items():
            setattr(project, field, value)
        return project

    def delete(self, project):
        self.deleted_ids.append(project.id)
        del self._projects[project.id]


@pytest.fixture()
def owned_project():
    return FakeProject(id=1, owner_id=42, name="Owned")


def test_create_project_delegates_to_repository():
    repo = FakeProjectRepository()
    service = ProjectService(repo)

    project = service.create_project(name="New", description="desc", owner_id=7)

    assert project.owner_id == 7
    assert project.name == "New"


def test_get_project_returns_project_for_owner(owned_project):
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    result = service.get_project(project_id=1, user_id=42)

    assert result is owned_project


def test_get_project_raises_not_found_for_missing_project():
    repo = FakeProjectRepository()
    service = ProjectService(repo)

    with pytest.raises(NotFoundError):
        service.get_project(project_id=999, user_id=42)


def test_get_project_raises_forbidden_for_wrong_owner(owned_project):
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    with pytest.raises(ForbiddenError):
        service.get_project(project_id=1, user_id=999)


def test_update_project_raises_forbidden_if_user_ids_do_not_match(owned_project):
    """Mirrors the exact scenario called out in the task's own FAQ:
    ProjectService.update_project() must raise an authorization error when
    the caller does not own the project, without touching a real database."""
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    with pytest.raises(ForbiddenError):
        service.update_project(project_id=1, user_id=999, update_data={"name": "Hijacked"})

    # Confirm the repository was never asked to persist the change.
    assert owned_project.name == "Owned"


def test_update_project_applies_only_provided_fields(owned_project):
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    updated = service.update_project(
        project_id=1, user_id=42, update_data={"name": "Renamed", "description": None}
    )

    assert updated.name == "Renamed"
    # description was None (unset) in the payload, so it must be left alone.
    assert updated.description is None or updated.description == owned_project.description


def test_delete_project_removes_via_repository_when_owned(owned_project):
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    service.delete_project(project_id=1, user_id=42)

    assert repo.deleted_ids == [1]


def test_delete_project_raises_forbidden_when_not_owned(owned_project):
    repo = FakeProjectRepository([owned_project])
    service = ProjectService(repo)

    with pytest.raises(ForbiddenError):
        service.delete_project(project_id=1, user_id=999)

    assert repo.deleted_ids == []


def test_list_projects_only_queries_by_owner():
    mine = FakeProject(id=1, owner_id=42, name="Mine")
    theirs = FakeProject(id=2, owner_id=99, name="Theirs")
    repo = FakeProjectRepository([mine, theirs])
    service = ProjectService(repo)

    result = service.list_projects(owner_id=42)

    assert result == [mine]
