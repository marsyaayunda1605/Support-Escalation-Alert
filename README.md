# Support Escalation Alert API

A Python FastAPI project that identifies unresolved support tickets older than 4 hours.

## Features
- Health check endpoint
- Ticket evaluation
- Escalation for open or pending tickets older than 4 hours
- Human approval
- Duplicate event detection
- Input validation

## API Endpoints
- GET /health
- POST /evaluate
- POST /approve/{alert_id}
- GET /alerts

## Installation
Install dependencies:

    python -m pip install -r requirements.txt

## Run the API

    python -m uvicorn backend.main:app --reload

Open API documentation:

    http://127.0.0.1:8000/docs

## Run Tests

    python -m pytest backend/test_main.py -v

## Escalation Rules
- Open or pending tickets older than 4 hours are flagged.
- Resolved or closed tickets are not escalated.
- Human approval is required.

## Limitations
- Data is stored in memory and cleared when the application restarts.
- Uses mock ticket data.
- Does not perform real external actions.
