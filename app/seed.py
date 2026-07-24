"""
Seeds a demo user + project so evaluators / automated test suites have a
predictable account to log in with immediately after `docker-compose up`.

Credentials (documented in README.md too):
    email:    demo@example.com
    password: DemoPass123!
"""
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.project import Project
from app.models.user import User

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "DemoPass123!"


def seed_demo_data(db: Session) -> None:
    existing = db.query(User).filter(User.email == DEMO_EMAIL).first()
    if existing is not None:
        return

    demo_user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD))
    db.add(demo_user)
    db.commit()
    db.refresh(demo_user)

    demo_project = Project(
        name="Demo Project",
        description="A sample project created automatically on startup.",
        owner_id=demo_user.id,
    )
    db.add(demo_project)
    db.commit()
