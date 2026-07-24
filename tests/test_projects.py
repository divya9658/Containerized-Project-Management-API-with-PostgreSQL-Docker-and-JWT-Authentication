def _create_project(client, headers, name="Website Revamp", description="Q3 redesign"):
    return client.post("/api/projects", json={"name": name, "description": description}, headers=headers)


def test_create_project_requires_auth(client):
    response = client.post("/api/projects", json={"name": "No Auth"})
    assert response.status_code == 401


def test_create_project_success(client, auth_headers):
    response = _create_project(client, auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Website Revamp"
    assert "id" in body
    assert "owner_id" in body


def test_create_project_missing_name_returns_400(client, auth_headers):
    response = client.post("/api/projects", json={"description": "no name"}, headers=auth_headers)
    assert response.status_code == 400


def test_list_projects_only_returns_own_projects(client, auth_headers, other_auth_headers):
    _create_project(client, auth_headers, name="Alice Project")
    _create_project(client, other_auth_headers, name="Bob Project")

    response = client.get("/api/projects", headers=auth_headers)
    assert response.status_code == 200
    names = [p["name"] for p in response.json()]
    assert names == ["Alice Project"]


def test_get_project_by_id(client, auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.get(f"/api/projects/{created['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_nonexistent_project_returns_404(client, auth_headers):
    response = client.get("/api/projects/99999", headers=auth_headers)
    assert response.status_code == 404


def test_get_other_users_project_is_forbidden(client, auth_headers, other_auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.get(f"/api/projects/{created['id']}", headers=other_auth_headers)
    assert response.status_code in (403, 404)


def test_update_project_success(client, auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.put(
        f"/api/projects/{created['id']}",
        json={"name": "Renamed Project"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed Project"


def test_update_other_users_project_is_forbidden(client, auth_headers, other_auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.put(
        f"/api/projects/{created['id']}",
        json={"name": "Hijacked"},
        headers=other_auth_headers,
    )
    assert response.status_code in (403, 404)


def test_delete_project_success(client, auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.delete(f"/api/projects/{created['id']}", headers=auth_headers)
    assert response.status_code == 204

    follow_up = client.get(f"/api/projects/{created['id']}", headers=auth_headers)
    assert follow_up.status_code == 404


def test_delete_other_users_project_is_forbidden(client, auth_headers, other_auth_headers):
    created = _create_project(client, auth_headers).json()
    response = client.delete(f"/api/projects/{created['id']}", headers=other_auth_headers)
    assert response.status_code in (403, 404)


def test_delete_project_cascades_to_tasks(client, auth_headers):
    project = _create_project(client, auth_headers).json()
    task_resp = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Task to be cascaded"},
        headers=auth_headers,
    )
    task_id = task_resp.json()["id"]

    delete_resp = client.delete(f"/api/projects/{project['id']}", headers=auth_headers)
    assert delete_resp.status_code == 204

    follow_up = client.get(f"/api/tasks/{task_id}", headers=auth_headers)
    assert follow_up.status_code == 404
