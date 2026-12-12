from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Support Escalation Alert API")

tickets = {}
alerts = {}


class Ticket(BaseModel):
    ticket_id: str
    status: str
    created_at: datetime


class Approval(BaseModel):
    approved: bool


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/evaluate")
def evaluate(ticket: Ticket):
    if ticket.ticket_id in tickets:
        raise HTTPException(status_code=400, detail="Duplicate ticket event")

    if ticket.status.lower() not in ["open", "pending", "resolved", "closed"]:
        raise HTTPException(status_code=422, detail="Invalid ticket status")

    tickets[ticket.ticket_id] = ticket

    age_hours = (
        datetime.now(timezone.utc)
        - ticket.created_at.astimezone(timezone.utc)
    ).total_seconds() / 3600

    should_escalate = (
        ticket.status.lower() in ["open", "pending"]
        and age_hours > 4
    )

    if should_escalate:
        alert_id = str(uuid4())
        alerts[alert_id] = {
            "ticket_id": ticket.ticket_id,
            "status": "awaiting_approval",
            "age_hours": round(age_hours, 2),
        }

        return {
            "decision": "escalate",
            "alert_id": alert_id,
            "requires_human_approval": True,
            "age_hours": round(age_hours, 2),
        }

    return {
        "decision": "no_escalation",
        "reason": "Ticket is resolved, closed, or below threshold",
        "age_hours": round(age_hours, 2),
    }


@app.post("/approve/{alert_id}")
def approve(alert_id: str, approval: Approval):
    if alert_id not in alerts:
        raise HTTPException(status_code=404, detail="Alert not found")

    if alerts[alert_id]["status"] != "awaiting_approval":
        raise HTTPException(status_code=400, detail="Alert already processed")

    alerts[alert_id]["status"] = "approved" if approval.approved else "rejected"

    return {
        "alert_id": alert_id,
        "status": alerts[alert_id]["status"],
    }


@app.get("/alerts")
def get_alerts():
    return alerts

from fastapi.staticfiles import StaticFiles

app.mount("/dashboard", StaticFiles(directory="frontend", html=True), name="dashboard")
