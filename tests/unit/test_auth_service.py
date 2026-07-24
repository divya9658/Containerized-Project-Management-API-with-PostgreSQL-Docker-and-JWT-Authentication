import pytest

from app.core.security import verify_password
from app.exceptions import ConflictError, UnauthorizedError
from app.services.auth_service import AuthService


class FakeUser:
    def __init__(self, id, email, password_hash):
        self.id = id
        self.email = email
        self.password_hash = password_hash


class FakeUserRepository:
    def __init__(self, users=None):
        self._by_email = {u.email: u for u in (users or [])}
        self._next_id = max((u.id for u in self._by_email.values()), default=0) + 1

    def get_by_email(self, email):
        return self._by_email.get(email)

    def get_by_id(self, user_id):
        return next((u for u in self._by_email.values() if u.id == user_id), None)

    def create(self, email, password_hash):
        user = FakeUser(self._next_id, email, password_hash)
        self._by_email[email] = user
        self._next_id += 1
        return user


def test_register_hashes_password_and_creates_user():
    repo = FakeUserRepository()
    service = AuthService(repo)

    user = service.register(email="new@example.com", password="PlainTextPass1")

    assert user.email == "new@example.com"
    # The password must never be stored in plain text.
    assert user.password_hash != "PlainTextPass1"
    assert verify_password("PlainTextPass1", user.password_hash)


def test_register_raises_conflict_for_duplicate_email():
    existing = FakeUser(id=1, email="taken@example.com", password_hash="x")
    repo = FakeUserRepository([existing])
    service = AuthService(repo)

    with pytest.raises(ConflictError):
        service.register(email="taken@example.com", password="whatever123")


def test_authenticate_succeeds_with_correct_password():
    repo = FakeUserRepository()
    service = AuthService(repo)
    service.register(email="user@example.com", password="CorrectHorse1")

    user = service.authenticate(email="user@example.com", password="CorrectHorse1")

    assert user.email == "user@example.com"


def test_authenticate_raises_unauthorized_for_wrong_password():
    repo = FakeUserRepository()
    service = AuthService(repo)
    service.register(email="user@example.com", password="CorrectHorse1")

    with pytest.raises(UnauthorizedError):
        service.authenticate(email="user@example.com", password="WrongPassword")


def test_authenticate_raises_unauthorized_for_unknown_email():
    repo = FakeUserRepository()
    service = AuthService(repo)

    with pytest.raises(UnauthorizedError):
        service.authenticate(email="ghost@example.com", password="whatever123")


def test_login_returns_a_jwt_string():
    repo = FakeUserRepository()
    service = AuthService(repo)
    service.register(email="user@example.com", password="CorrectHorse1")

    token = service.login(email="user@example.com", password="CorrectHorse1")

    assert isinstance(token, str)
    assert token.count(".") == 2  # header.payload.signature
