from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection, init_db

client = TestClient(app)


def setup_function():
    init_db()

    with get_connection() as connection:
        connection.execute("DELETE FROM alerts")
        connection.execute("DELETE FROM tickets")


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_escalate_old_open_ticket():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-001",
            "status": "open",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "escalate"
    assert response.json()["requires_human_approval"] is True

    with get_connection() as connection:
        ticket = connection.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?",
            ("TEST-001",),
        ).fetchone()

        assert ticket is not None
        assert ticket["decision"] == "escalate"


def test_no_escalation_for_resolved_ticket():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-002",
            "status": "resolved",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "no_escalation"


def test_invalid_status():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-003",
            "status": "waiting",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 422


def test_duplicate_ticket():
    payload = {
        "ticket_id": "TEST-004",
        "status": "open",
        "created_at": "2020-01-01T00:00:00Z",
    }

    first = client.post("/evaluate", json=payload)
    second = client.post("/evaluate", json=payload)

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == "Duplicate ticket event"


def test_approval():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-005",
            "status": "open",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    alert_id = response.json()["alert_id"]

    approval_response = client.post(
        f"/approve/{alert_id}",
        json={"approved": True},
    )

    assert approval_response.status_code == 200
    assert approval_response.json()["status"] == "approved"


def test_rejection():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-006",
            "status": "open",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    alert_id = response.json()["alert_id"]

    rejection = client.post(
        f"/approve/{alert_id}",
        json={"approved": False},
    )

    assert rejection.status_code == 200
    assert rejection.json()["status"] == "rejected"


def test_alerts_endpoint():
    response = client.post(
        "/evaluate",
        json={
            "ticket_id": "TEST-007",
            "status": "open",
            "created_at": "2020-01-01T00:00:00Z",
        },
    )

    alert_id = response.json()["alert_id"]

    alerts_response = client.get("/alerts")

    assert alerts_response.status_code == 200
    assert alert_id in alerts_response.json()
    assert alerts_response.json()[alert_id]["ticket_id"] == "TEST-007"
