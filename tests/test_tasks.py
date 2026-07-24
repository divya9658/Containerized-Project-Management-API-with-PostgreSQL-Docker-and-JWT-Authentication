def _create_project(client, headers, name="Backend Overhaul"):
    return client.post("/api/projects", json={"name": name}, headers=headers).json()


def test_create_task_requires_project_ownership(client, auth_headers, other_auth_headers):
    project = _create_project(client, auth_headers)
    response = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Sneaky task"},
        headers=other_auth_headers,
    )
    assert response.status_code in (403, 404)


def test_create_task_success(client, auth_headers):
    project = _create_project(client, auth_headers)
    response = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Set up CI pipeline", "status": "TODO"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Set up CI pipeline"
    assert body["status"] == "TODO"
    assert body["project_id"] == project["id"]


def test_create_task_invalid_status_returns_400(client, auth_headers):
    project = _create_project(client, auth_headers)
    response = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Bad status task", "status": "NOT_A_REAL_STATUS"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_create_task_missing_title_returns_400(client, auth_headers):
    project = _create_project(client, auth_headers)
    response = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"description": "no title provided"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_create_task_on_nonexistent_project_returns_404(client, auth_headers):
    response = client.post(
        "/api/projects/99999/tasks",
        json={"title": "Orphan task"},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_list_tasks_for_project(client, auth_headers):
    project = _create_project(client, auth_headers)
    client.post(f"/api/projects/{project['id']}/tasks", json={"title": "Task A"}, headers=auth_headers)
    client.post(f"/api/projects/{project['id']}/tasks", json={"title": "Task B"}, headers=auth_headers)

    response = client.get(f"/api/projects/{project['id']}/tasks", headers=auth_headers)
    assert response.status_code == 200
    titles = {t["title"] for t in response.json()}
    assert titles == {"Task A", "Task B"}


def test_list_tasks_requires_project_ownership(client, auth_headers, other_auth_headers):
    project = _create_project(client, auth_headers)
    response = client.get(f"/api/projects/{project['id']}/tasks", headers=other_auth_headers)
    assert response.status_code in (403, 404)


def test_get_update_delete_task_by_id(client, auth_headers):
    project = _create_project(client, auth_headers)
    task = client.post(
        f"/api/projects/{project['id']}/tasks", json={"title": "Write docs"}, headers=auth_headers
    ).json()

    get_resp = client.get(f"/api/tasks/{task['id']}", headers=auth_headers)
    assert get_resp.status_code == 200

    update_resp = client.put(
        f"/api/tasks/{task['id']}", json={"status": "IN_PROGRESS"}, headers=auth_headers
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "IN_PROGRESS"

    delete_resp = client.delete(f"/api/tasks/{task['id']}", headers=auth_headers)
    assert delete_resp.status_code == 204

    missing_resp = client.get(f"/api/tasks/{task['id']}", headers=auth_headers)
    assert missing_resp.status_code == 404


def test_task_access_denied_for_non_owner_via_parent_project(client, auth_headers, other_auth_headers):
    project = _create_project(client, auth_headers)
    task = client.post(
        f"/api/projects/{project['id']}/tasks", json={"title": "Private task"}, headers=auth_headers
    ).json()

    get_resp = client.get(f"/api/tasks/{task['id']}", headers=other_auth_headers)
    assert get_resp.status_code in (403, 404)

    update_resp = client.put(
        f"/api/tasks/{task['id']}", json={"title": "Hijacked"}, headers=other_auth_headers
    )
    assert update_resp.status_code in (403, 404)

    delete_resp = client.delete(f"/api/tasks/{task['id']}", headers=other_auth_headers)
    assert delete_resp.status_code in (403, 404)
