from sqlalchemy.orm import Session, joinedload

from app.models.task import Task


class TaskRepository:
    """All direct DB access for the Task entity lives here."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, project_id: int, **fields) -> Task:
        task = Task(project_id=project_id, **fields)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_all_by_project(self, project_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
        return (
            self.db.query(Task)
            .filter(Task.project_id == project_id)
            .order_by(Task.id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_id(self, task_id: int) -> Task | None:
        return self.db.query(Task).filter(Task.id == task_id).first()

    def get_with_project(self, task_id: int) -> Task | None:
        """Eager-loads the parent Project so services can check ownership
        (task -> project -> owner_id) without a second round trip."""
        return (
            self.db.query(Task)
            .options(joinedload(Task.project))
            .filter(Task.id == task_id)
            .first()
        )

    def update(self, task: Task, update_data: dict) -> Task:
        for field, value in update_data.items():
            setattr(task, field, value)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()
