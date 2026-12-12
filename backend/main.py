from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.database import get_connection, init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Support Escalation Alert API", lifespan=lifespan)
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
    status = ticket.status.lower()

    if status not in ["open", "pending", "resolved", "closed"]:
        raise HTTPException(status_code=422, detail="Invalid ticket status")

    age_hours = (
        datetime.now(timezone.utc)
        - ticket.created_at.astimezone(timezone.utc)
    ).total_seconds() / 3600

    age_hours = round(age_hours, 2)

    if age_hours < 0:
        raise HTTPException(status_code=422, detail="Invalid ticket date")

    should_escalate = status in ["open", "pending"] and age_hours > 4
    decision = "escalate" if should_escalate else "no_escalation"

    alert_id = str(uuid4()) if should_escalate else None

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO tickets
                (ticket_id, status, created_at, age_hours, decision)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    ticket.ticket_id,
                    status,
                    ticket.created_at.isoformat(),
                    age_hours,
                    decision,
                ),
            )

            if should_escalate:
                connection.execute(
                    """
                    INSERT INTO alerts
                    (alert_id, ticket_id, status, age_hours, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        alert_id,
                        ticket.ticket_id,
                        "awaiting_approval",
                        age_hours,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )

    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(
                status_code=400,
                detail="Duplicate ticket event",
            )
        raise

    if should_escalate:
        return {
            "decision": "escalate",
            "alert_id": alert_id,
            "requires_human_approval": True,
            "age_hours": age_hours,
        }

    return {
        "decision": "no_escalation",
        "reason": "Ticket is resolved, closed, or below threshold",
        "age_hours": age_hours,
    }


@app.post("/approve/{alert_id}")
def approve(alert_id: str, approval: Approval):
    new_status = "approved" if approval.approved else "rejected"

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE alerts
            SET status = ?
            WHERE alert_id = ? AND status = 'awaiting_approval'
            """,
            (new_status, alert_id),
        )

        if cursor.rowcount == 0:
            exists = connection.execute(
                "SELECT alert_id FROM alerts WHERE alert_id = ?",
                (alert_id,),
            ).fetchone()

            if not exists:
                raise HTTPException(status_code=404, detail="Alert not found")

            raise HTTPException(status_code=400, detail="Alert already processed")

    return {"alert_id": alert_id, "status": new_status}


@app.get("/alerts")
def get_alerts():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM alerts ORDER BY created_at DESC"
        ).fetchall()

    return {
        row["alert_id"]: {
            "ticket_id": row["ticket_id"],
            "status": row["status"],
            "age_hours": row["age_hours"],
        }
        for row in rows
    }


app.mount(
    "/dashboard",
    StaticFiles(directory="frontend", html=True),
    name="dashboard",
)


from fastapi.staticfiles import StaticFiles
app.mount('/', StaticFiles(directory='frontend', html=True), name='frontend')
