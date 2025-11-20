"""
Базовые тесты API: проверяем потоки работы с инцидентами и идемпотентность.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.db.session import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


def _setup_test_client(tmp_path) -> TestClient:
    """
    Создает TestClient, подключенный к изолированной SQLite-базе.

    Параметры
    ---------
    tmp_path : pathlib.Path
        Временная директория, которую дает pytest.

    Возвращает
    ----------
    TestClient
        Клиент FastAPI, работающий с временной SQLite.
    """

    db_file = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_create_incident(tmp_path) -> None:
    client = _setup_test_client(tmp_path)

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


def test_incident_filtering(tmp_path) -> None:
    client = _setup_test_client(tmp_path)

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


def test_update_not_found(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
    response = client.patch("/incidents/999/status", json={"status": "resolved"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found."


def test_idempotent_create(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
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


def test_idempotency_conflict(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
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


def test_idempotent_update(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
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


def test_invalid_status_filter_returns_422(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
    response = client.get("/incidents", params={"status": "invalid"})
    assert response.status_code == 422


def test_update_validation_error(tmp_path) -> None:
    client = _setup_test_client(tmp_path)
    created = client.post(
        "/incidents",
        json={"description": "Needs validation", "source": "monitoring"},
    ).json()

    response = client.patch(
        f"/incidents/{created['id']}/status",
        json={"status": "bad-status"},
    )
    assert response.status_code == 422
