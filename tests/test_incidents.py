"""
Базовые тесты API: проверяем потоки работы с инцидентами и идемпотентность.
"""

from fastapi.testclient import TestClient


def test_create_incident(client: TestClient) -> None:
    """Создание инцидента должно вернуть 201 и статус new."""

    response = client.post(
        "/incidents",
        json={"description": "Scooter offline", "source": "operator"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["description"] == "Scooter offline"
    assert body["source"] == "operator"
    assert body["status"] == "new"
    assert "id" in body


def test_incident_filtering(client: TestClient) -> None:
    """Фильтр по статусу возвращает только нужные записи."""

    first = client.post(
        "/incidents",
        json={"description": "Station unreachable", "source": "monitoring"},
    ).json()
    second = client.post(
        "/incidents",
        json={"description": "Partner delayed", "source": "partner"},
    ).json()
    # Продвигаем первый инцидент по жизненному циклу.
    client.patch(f"/incidents/{first['id']}/status", json={"status": "in_progress"})

    all_incidents = client.get("/incidents").json()
    assert len(all_incidents) == 2

    only_in_progress = client.get("/incidents", params={"status": "in_progress"}).json()
    assert len(only_in_progress) == 1
    assert only_in_progress[0]["id"] == first["id"]
    assert only_in_progress[0]["status"] == "in_progress"
    assert second["id"] in {incident["id"] for incident in all_incidents}


def test_update_not_found(client: TestClient) -> None:
    """Обновление несуществующего инцидента должно дать 404."""

    response = client.patch("/incidents/999/status", json={"status": "resolved"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found."


def test_idempotent_create(client: TestClient) -> None:
    """Повторный POST с тем же ключом возвращает 200 и тот же id."""

    headers = {"Idempotency-Key": "create-123"}
    first = client.post(
        "/incidents",
        json={"description": "Report duplicated", "source": "operator"},
        headers=headers,
    )
    second = client.post(
        "/incidents",
        json={"description": "Report duplicated", "source": "operator"},
        headers=headers,
    )
    assert first.json()["id"] == second.json()["id"]
    assert first.status_code == 201
    assert second.status_code == 200


def test_idempotency_conflict(client: TestClient) -> None:
    """Повтор с другим телом и тем же ключом должен давать 409."""

    headers = {"Idempotency-Key": "conflict-321"}
    client.post(
        "/incidents",
        json={"description": "Original", "source": "operator"},
        headers=headers,
    )
    response = client.post(
        "/incidents",
        json={"description": "Changed body", "source": "operator"},
        headers=headers,
    )
    assert response.status_code == 409
    assert "Idempotency key was reused" in response.json()["detail"]


def test_idempotent_update(client: TestClient) -> None:
    """Повторный PATCH с тем же ключом возвращает 200 и тот же статус."""

    created = client.post(
        "/incidents",
        json={"description": "Needs triage", "source": "monitoring"},
    ).json()
    headers = {"Idempotency-Key": "update-001"}
    first = client.patch(
        f"/incidents/{created['id']}/status",
        json={"status": "resolved"},
        headers=headers,
    )
    second = client.patch(
        f"/incidents/{created['id']}/status",
        json={"status": "resolved"},
        headers=headers,
    )
    assert first.json()["status"] == "resolved"
    assert second.json()["status"] == "resolved"
    assert first.json()["id"] == second.json()["id"]
    assert first.status_code == 200
    assert second.status_code == 200


def test_invalid_status_filter_returns_422(client: TestClient) -> None:
    """Неверный статус в query-параметре должен валидироваться в 422."""

    response = client.get("/incidents", params={"status": "invalid"})
    assert response.status_code == 422


def test_update_validation_error(client: TestClient) -> None:
    """Неверный статус в теле PATCH возвращает 422."""

    created = client.post(
        "/incidents",
        json={"description": "Needs validation", "source": "monitoring"},
    ).json()

    response = client.patch(
        f"/incidents/{created['id']}/status",
        json={"status": "bad-status"},
    )
    assert response.status_code == 422
