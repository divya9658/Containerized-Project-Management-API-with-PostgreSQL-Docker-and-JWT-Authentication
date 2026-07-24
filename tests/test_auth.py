def test_register_creates_user_without_leaking_password_hash(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "new@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "password" not in body
    assert "password_hash" not in body
    assert "id" in body


def test_register_duplicate_email_is_rejected(client, registered_user):
    response = client.post("/api/auth/register", json=registered_user)
    assert response.status_code in (400, 409)


def test_register_missing_fields_returns_400(client):
    response = client.post("/api/auth/register", json={"email": "no-password@example.com"})
    assert response.status_code == 400


def test_login_with_valid_credentials_returns_jwt(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 10


def test_login_with_wrong_password_returns_401(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_login_with_unknown_email_returns_401(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "whatever123"},
    )
    assert response.status_code == 401


def test_get_me_requires_token(client):
    response = client.get("/api/users/me")
    assert response.status_code == 401


def test_get_me_with_invalid_token_returns_401(client):
    response = client.get("/api/users/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_get_me_with_valid_token_returns_profile(client, auth_headers, registered_user):
    response = client.get("/api/users/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == registered_user["email"]
    assert "password_hash" not in body
