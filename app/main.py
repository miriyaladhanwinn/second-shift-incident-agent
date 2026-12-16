"""Second Shift — incident response agent with Hindsight memory.

Run:  uvicorn app.main:app --reload --port 8000
Env:  HINDSIGHT_API_KEY (enables Hindsight Cloud retain/recall/reflect,
      directives + mental models)
      GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY (stateless
      memory-OFF briefing chain; template fallback otherwise)
      ADMIN_TOKEN (guards POST /admin/seed when set)
Without keys the app still runs end-to-end on local fallback memory and
template briefings, and every response says which backend answered.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.llm import GENERIC_BRIEFING, stateless_briefing
from app.memory import BANK_ID, get_memory, incident_to_text
from app.sanitize import sanitize_telemetry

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
        return None


def memory_on_triage(alert: Alert, clean_symptoms: str) -> dict:
    recalled = memory.recall(f"{alert.service} {clean_symptoms}")
    reflected = memory.reflect(alert.service, clean_symptoms)
    if reflected and reflected.get("briefing"):
        briefing = reflected["briefing"]
        if isinstance(briefing, dict):
            text = briefing.get("reasoning_summary") or str(briefing)
        else:
            text = str(briefing)
        return {
            "memory_backend": memory.backend,
            "reflect_engine": reflected["reflect_engine"],
            "briefing": text,
            "structured_briefing": briefing if isinstance(briefing, dict) else None,
            "based_on": reflected.get("based_on", []),
            "recalled": recalled,
        }
    briefing = groq_briefing(alert, recalled) or template_briefing(alert, recalled)
    return {
        "memory_backend": memory.backend,
        "reflect_engine": "groq" if os.environ.get("GROQ_API_KEY") else "template",
        "briefing": briefing,
        "structured_briefing": None,
        "based_on": [i["id"] for i in recalled],
        "recalled": recalled,
    }


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "memory_backend": memory.backend,
        "bank_id": BANK_ID if memory.backend == "hindsight-cloud" else None,
        "incidents": len(memory.incidents),
    }


@app.get("/incidents")
def list_incidents():
    return {"memory_backend": memory.backend, "incidents": memory.incidents}


@app.get("/memory/handoff")
def shift_handoff(refresh: bool = False):
    """Living Active Shift Handoff Brief mental model (Hindsight Cloud)."""
    return memory.handoff(force_refresh=refresh)


@app.post("/incidents")
def log_incident(incident: Incident):
    """Retain a resolved incident so the agent learns from it.

    Symptoms are untrusted log text: injection directives are quarantined
    before anything reaches long-term memory.
    """
    data = incident.model_dump()
    clean, flagged, patterns = sanitize_telemetry(data["symptoms"])
    data["symptoms"] = clean
    memory.retain(data)
    return {
        "retained": incident.id,
        "memory_backend": memory.backend,
        "sanitization": {"flagged": flagged, "redacted_patterns": patterns},
    }


@app.post("/admin/seed")
def seed_memory(x_admin_token: str | None = Header(default=None)):
    """Retain every seed incident into the memory bank (idempotent by
    document_id). Guarded by ADMIN_TOKEN when that env var is set."""
    expected = os.environ.get("ADMIN_TOKEN", "").strip()
    if expected and x_admin_token != expected:
        raise HTTPException(status_code=401, detail="invalid admin token")
    seeded, skipped = [], []
    seen = getattr(memory, "_seeded_ids", None)
    if seen is None:
        seen = memory._seeded_ids = set()
    for incident in list(memory.incidents):
        if incident["id"] in seen:
            skipped.append(incident["id"])
            continue
        memory.retain(incident)
        seen.add(incident["id"])
        seeded.append(incident["id"])
    return {"seeded": seeded, "skipped_already_seeded": skipped,
            "memory_backend": memory.backend}


@app.post("/alerts/triage")
def triage(alert: Alert, use_memory: bool = True, memory_param: str | None = Query(default=None, alias="memory")):
    """Recall + reflect into a briefing. A/B: ?use_memory=false or ?memory=off."""
    if memory_param == "off":
        use_memory = False
    clean, flagged, patterns = sanitize_telemetry(alert.symptoms)
    if not use_memory:
        baseline = stateless_briefing(alert.service, clean)
        return {
            "memory_backend": "off",
            "reflect_engine": baseline["engine"],
            "briefing": baseline["text"],
            "recalled": [],
            "sanitization": {"flagged": flagged, "redacted_patterns": patterns},
        }
    result = memory_on_triage(alert, clean)
    result["sanitization"] = {"flagged": flagged, "redacted_patterns": patterns}
    return result


@app.post("/alerts/compare")
def compare_triage(alert: Alert):
    """Side-by-side: same alert, memory OFF vs memory ON, with impact delta."""
    clean, flagged, patterns = sanitize_telemetry(alert.symptoms)
    baseline = stateless_briefing(alert.service, clean)
    with_memory = memory_on_triage(alert, clean)
    structured = with_memory.get("structured_briefing") or {}
    recalled = with_memory.get("recalled", [])
    dead_ends = structured.get("do_not_repeat") or [
        {"action": i["what_did_not_work"], "prior_incident_id": i["id"]}
        for i in recalled[:1]
        if i.get("what_did_not_work")
    ]
    est_mttr = structured.get("estimated_mttr_minutes") or (
        recalled[0]["resolved_in_minutes"] if recalled else 12
    )
    baseline_mttr = 45
    return {
        "sanitization": {"flagged": flagged, "redacted_patterns": patterns},
        "without_memory": {
            "memory_backend": "off",
            "engine": baseline["engine"],
            "briefing": baseline["text"],
        },
        "with_memory": with_memory,
        "impact_delta": {
            "dead_ends_avoided": len(dead_ends),
            "do_not_repeat": dead_ends,
            "estimated_minutes_saved": max(0, baseline_mttr - est_mttr),
            "cited_incidents": structured.get("matched_incident_ids")
            or [i["id"] for i in recalled],
            "who_to_ping": structured.get("who_to_ping")
            or (recalled[0]["owner"] if recalled else None),
        },
    }
