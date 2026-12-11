from fastapi.testclient import TestClient
from backend.main import app, tickets, alerts

client = TestClient(app)


def setup_function():
    tickets.clear()
    alerts.clear()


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

    first_response = client.post("/evaluate", json=payload)
    second_response = client.post("/evaluate", json=payload)

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Duplicate ticket event"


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
