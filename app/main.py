"""Second Shift — incident response agent with Hindsight memory.

Run:  uvicorn app.main:app --reload --port 8000
Env:  HINDSIGHT_API_KEY (optional, enables Hindsight Cloud memory)
      GROQ_API_KEY      (optional, enables LLM-written briefings)
Without keys the app still runs end-to-end on local fallback memory and
template briefings, and every response says which backend answered.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.memory import get_memory, incident_to_text

app = FastAPI(title="Second Shift — Incident Response Agent")
memory = get_memory()
STATIC = Path(__file__).resolve().parent / "static"


class Alert(BaseModel):
    service: str
    symptoms: str


class Incident(BaseModel):
    id: str
    service: str
    title: str
    symptoms: str
    root_cause: str
    fix_that_worked: str
    what_did_not_work: str
    owner: str
    resolved_in_minutes: int
    date: str = ""


GENERIC_BRIEFING = (
    "No memory available for this alert. Generic checklist: check recent "
    "deploys, look at error logs and dashboards, check CPU/memory/disk, "
    "consider restarting the service, and escalate to the service owner "
    "if it does not recover."
)


def template_briefing(alert: Alert, recalled: list[dict]) -> str:
    if not recalled:
        return GENERIC_BRIEFING
    top = recalled[0]
    lines = [
        f"This looks like {top['id']} on {top['service']}: {top['title']}.",
        f"Last time the root cause was: {top['root_cause']}.",
        f"Fix that worked ({top['resolved_in_minutes']} min, {top['owner']}): "
        f"{top['fix_that_worked']}",
        f"Avoid: {top['what_did_not_work']}",
    ]
    for other in recalled[1:]:
        lines.append(
            f"Also relevant: {other['id']} ({other['service']}) — "
            f"{other['title']}; fix: {other['fix_that_worked']}"
        )
    return "\n".join(lines)


def groq_briefing(alert: Alert, recalled: list[dict]) -> str | None:
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key or not recalled:
        return None
    try:
        from groq import Groq

        context = "\n\n".join(incident_to_text(i) for i in recalled)
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an incident response agent briefing the on-call "
                        "engineer. Use ONLY the recalled past incidents provided. "
                        "Cite incident IDs. Give: most likely cause, ranked fixes "
                        "with past evidence, what to avoid, who to ping. Be concise."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"New alert on {alert.service}: {alert.symptoms}\n\n"
                        f"Recalled past incidents:\n{context}"
                    ),
                },
            ],
        )
        return completion.choices[0].message.content
    except Exception:
        return None  # template fallback keeps the demo alive


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "memory_backend": memory.backend}


@app.get("/incidents")
def list_incidents():
    return {"memory_backend": memory.backend, "incidents": memory.incidents}


@app.post("/incidents")
def log_incident(incident: Incident):
    """Retain a resolved incident so the agent learns from it."""
    memory.retain(incident.model_dump())
    return {"retained": incident.id, "memory_backend": memory.backend}


@app.post("/admin/seed")
def seed_memory():
    """Retain every seed incident into the memory bank (run once after deploy
    so Hindsight recall has the team's history before the demo)."""
    seeded = []
    for incident in list(memory.incidents):
        memory.retain(incident)
        seeded.append(incident["id"])
    return {"seeded": seeded, "memory_backend": memory.backend}


@app.post("/alerts/triage")
def triage(alert: Alert, use_memory: bool = True):
    """Recall similar incidents and reflect into a briefing.

    use_memory=false is the demo A/B switch: same alert, no memory.
    """
    if not use_memory:
        return {
            "memory_backend": "off",
            "briefing": GENERIC_BRIEFING,
            "recalled": [],
        }
    recalled = memory.recall(f"{alert.service} {alert.symptoms}")
    briefing = groq_briefing(alert, recalled) or template_briefing(alert, recalled)
    return {
        "memory_backend": memory.backend,
        "briefing": briefing,
        "recalled": recalled,
    }
