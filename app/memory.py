"""Memory layer: full Hindsight stack when configured, local fallback otherwise.

Hindsight primitives used:
  retain          -> store an incident/post-mortem so the agent learns
  recall          -> retrieve similar past incidents for a new alert
  reflect         -> native server-side synthesis with a structured schema
  directives      -> standing rules (never repeat failed fixes, cite IDs)
  mental models   -> living "Active Shift Handoff Brief", auto-refreshed

The local fallback exists so the live demo never dies without network or
keys. Responses always report which backend answered (`memory_backend`),
so nothing is faked.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from pydantic import BaseModel, Field

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BANK_ID = os.environ.get("HINDSIGHT_BANK_ID", "looping-incident-agent")


class AvoidAction(BaseModel):
    action: str
    prior_incident_id: str
    why_it_failed: str


class TriageBriefing(BaseModel):
    likely_root_cause: str
    confidence: float = Field(ge=0.0, le=1.0)
    matched_incident_ids: list[str]
    recommended_fixes: list[str]
    do_not_repeat: list[AvoidAction]
    who_to_ping: str
    estimated_mttr_minutes: int
    reasoning_summary: str


def incident_to_text(incident: dict) -> str:
    return (
        f"Incident {incident['id']} on {incident['service']} ({incident.get('date', '')}): "
        f"{incident['title']}. Symptoms: {incident['symptoms']}. "
        f"Root cause: {incident['root_cause']}. "
        f"Fix that worked: {incident['fix_that_worked']} "
        f"What did not work: {incident['what_did_not_work']} "
        f"Resolved by {incident['owner']} in {incident['resolved_in_minutes']} minutes."
    )


class LocalMemory:
    """Keyword-overlap recall over seed + session incidents. Demo fallback."""

    backend = "local-fallback"

    def __init__(self) -> None:
        self.incidents: list[dict] = json.loads(
            (DATA_DIR / "seed_incidents.json").read_text()
        )
        self.recent_retained: list[dict] = []

    def retain(self, incident: dict) -> None:
        self.incidents = [i for i in self.incidents if i["id"] != incident["id"]]
        self.incidents.append(incident)
        self.recent_retained = (
            [i for i in self.recent_retained if i["id"] != incident["id"]]
            + [incident]
        )[-10:]

    def recall(self, query: str, limit: int = 3) -> list[dict]:
        words = set(re.findall(r"[a-z0-9]+", query.lower()))

        def score(incident: dict) -> int:
            text = incident_to_text(incident).lower()
            return sum(1 for w in words if len(w) > 2 and w in text)

        ranked = sorted(self.incidents, key=score, reverse=True)
        return [i for i in ranked if score(i) > 0][:limit]

    def reflect(self, service: str, symptoms: str) -> dict | None:
        return None  # native reflect needs Hindsight Cloud

    def handoff(self, force_refresh: bool = False) -> dict:
        return {
            "memory_backend": self.backend,
            "mental_model": None,
            "note": "Living shift-handoff mental model needs Hindsight Cloud.",
        }


DIRECTIVES = [
    (
        "Never Repeat Failed Fixes",
        "Never recommend a mitigation (such as restarting pods) if a prior "
        "incident with matching symptoms recorded that action as failed or "
        "wasted time. Always place failed actions inside do_not_repeat with "
        "the prior incident ID.",
    ),
    (
        "Cite Incident Provenance",
        "Always cite exact incident IDs (e.g. INC-1042), resolution minutes, "
        "and engineer owners from retained post-mortems. Distinguish verified "
        "root causes from guesses.",
    ),
]

HANDOFF_QUERY = (
    "Summarize recurring production failure patterns by service, fixes that "
    "consistently restored SLOs, failed mitigations on-call engineers must "
    "avoid, and primary service owners."
)


class HindsightMemory:
    """Hindsight Cloud via hindsight-client (retain/recall/reflect/...)."""

    backend = "hindsight-cloud"

    def __init__(self, api_key: str) -> None:
        from hindsight_client import Hindsight

        self.client = Hindsight(
            base_url=os.environ.get("HINDSIGHT_BASE_URL", "https://api.hindsight.ai"),
            api_key=api_key,
        )
        self.local = LocalMemory()  # timeline + structured fields + hot cache
        self._handoff_model_id: str | None = None
        self._bootstrapped = False
        self._seeded_ids: set[str] = set()
        try:
            self.client.create_bank(BANK_ID)
        except Exception:
            pass  # bank may already exist
        self.bootstrap()

    @property
    def incidents(self) -> list[dict]:
        return self.local.incidents

    @property
    def recent_retained(self) -> list[dict]:
        return self.local.recent_retained

    def bootstrap(self) -> dict:
        """Directives + living mental model. Idempotent-ish: failures ignored
        (already exists) so startup never dies on re-deploy."""
        for name, content in DIRECTIVES:
            try:
                self.client.create_directive(bank_id=BANK_ID, name=name, content=content)
            except Exception:
                pass
        try:
            model = self.client.create_mental_model(
                bank_id=BANK_ID,
                name="Active Shift Handoff Brief",
                source_query=HANDOFF_QUERY,
                trigger={"refresh_after_consolidation": True},
            )
            self._handoff_model_id = getattr(model, "id", None) or (
                model.get("id") if isinstance(model, dict) else None
            )
        except Exception:
            pass
        self._bootstrapped = self._handoff_model_id is not None
        return {"bank_id": BANK_ID, "mental_model_id": self._handoff_model_id, "bootstrapped": self._bootstrapped}

    def retain(self, incident: dict) -> None:
        self.local.retain(incident)  # hot cache covers consolidation lag
        self.client.retain(
            bank_id=BANK_ID,
            content=incident_to_text(incident),
            context=(
                f"incident:{incident['id']} service:{incident['service']} "
                f"owner:{incident['owner']}"
            ),
            document_id=incident["id"],
        )

    def recall(self, query: str, limit: int = 3) -> list[dict]:
        result = self.client.recall(bank_id=BANK_ID, query=query)
        texts = [getattr(r, "text", str(r)) for r in getattr(result, "results", [])]
        matched: list[dict] = []
        for text in texts:
            hit = next((i for i in self.local.incidents if i["id"] in text), None)
            if hit and hit not in matched:
                matched.append(hit)
        # Hot cache: incidents retained seconds ago may not be consolidated yet.
        words = set(re.findall(r"[a-z0-9]+", query.lower()))
        for incident in self.local.recent_retained:
            if incident not in matched and any(
                w in incident_to_text(incident).lower() for w in words if len(w) > 2
            ):
                matched.append(incident)
        if matched:
            return matched[:limit]
        return [
            {
                "id": "memory",
                "service": "",
                "title": text[:120],
                "symptoms": text,
                "root_cause": "",
                "fix_that_worked": "",
                "what_did_not_work": "",
                "owner": "",
                "resolved_in_minutes": 0,
                "date": "",
            }
            for text in texts[:limit]
        ]

    def reflect(self, service: str, symptoms: str) -> dict | None:
        """Native Hindsight reflect() with structured TriageBriefing schema."""
        query = (
            f"Production alert on service '{service}'. Symptoms: '{symptoms}'. "
            "Diagnose the most likely root cause from past incidents, list "
            "ranked fixes that worked before, explicitly warn against "
            "mitigations that failed in earlier incidents, name who solved "
            "it before, and estimate MTTR in minutes."
        )
        try:
            reflected = self.client.reflect(
                bank_id=BANK_ID,
                query=query,
                response_schema=TriageBriefing.model_json_schema(),
                apply_all_directives=True,
            )
        except Exception:
            return None
        structured = getattr(reflected, "structured_output", None)
        text = getattr(reflected, "text", None)
        return {
            "reflect_engine": "hindsight-native-reflect",
            "briefing": structured or text or str(reflected),
            "based_on": getattr(reflected, "based_on", []),
        }

    def handoff(self, force_refresh: bool = False) -> dict:
        if not self._bootstrapped:
            self.bootstrap()  # retry transient bootstrap failure
        model = None
        try:
            if self._handoff_model_id:
                found = self.client.get_mental_model(
                    bank_id=BANK_ID, mental_model_id=self._handoff_model_id,
                    detail="content",
                )
                model = {
                    "id": self._handoff_model_id,
                    "name": getattr(found, "name", "Active Shift Handoff Brief"),
                    "content": getattr(found, "content", None) or str(found),
                }
        except Exception:
            model = None
        return {"memory_backend": self.backend, "mental_model": model, "bootstrapped": self._bootstrapped}


def get_memory():
    api_key = os.environ.get("HINDSIGHT_API_KEY", "").strip()
    if api_key:
        try:
            return HindsightMemory(api_key)
        except Exception:
            pass  # fall through to local so the demo stays alive
    return LocalMemory()
