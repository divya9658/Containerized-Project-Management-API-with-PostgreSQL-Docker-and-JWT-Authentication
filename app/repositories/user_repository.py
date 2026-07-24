from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """All direct DB access for the User entity lives here. Services never
    touch `db.query`/`db.execute` directly - they call these methods."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, email: str, password_hash: str) -> User:
        user = User(email=email, password_hash=password_hash)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.id == user_id).first()
