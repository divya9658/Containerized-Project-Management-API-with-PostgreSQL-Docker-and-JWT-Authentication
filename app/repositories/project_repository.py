from sqlalchemy.orm import Session

from app.models.project import Project


class ProjectRepository:
    """All direct DB access for the Project entity lives here."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, name: str, description: str | None, owner_id: int) -> Project:
        project = Project(name=name, description=description, owner_id=owner_id)
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def get_all_by_owner(self, owner_id: int, skip: int = 0, limit: int = 100) -> list[Project]:
        return (
            self.db.query(Project)
            .filter(Project.owner_id == owner_id)
            .order_by(Project.id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_id(self, project_id: int) -> Project | None:
        return self.db.query(Project).filter(Project.id == project_id).first()

    def update(self, project: Project, update_data: dict) -> Project:
        for field, value in update_data.items():
            setattr(project, field, value)
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()
