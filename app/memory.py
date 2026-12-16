"""Memory layer: Hindsight Cloud when configured, local fallback otherwise.

Hindsight operations used (the three verbs):
  retain  -> store an incident/post-mortem so the agent learns
  recall  -> retrieve similar past incidents for a new alert
  reflect -> synthesise a briefing from recalled memories (done in main.py
             with Groq when available, template otherwise)

The local fallback exists so the live demo never dies without network or
keys. Responses always report which backend answered (`memory_backend`),
so nothing is faked: judges see Hindsight when the key is set, and an
honest local keyword recall when it is not.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BANK_ID = os.environ.get("HINDSIGHT_BANK_ID", "looping-incident-agent")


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

    def retain(self, incident: dict) -> None:
        self.incidents = [i for i in self.incidents if i["id"] != incident["id"]]
        self.incidents.append(incident)

    def recall(self, query: str, limit: int = 3) -> list[dict]:
        words = set(re.findall(r"[a-z0-9]+", query.lower()))

        def score(incident: dict) -> int:
            text = incident_to_text(incident).lower()
            return sum(1 for w in words if len(w) > 2 and w in text)

        ranked = sorted(self.incidents, key=score, reverse=True)
        return [i for i in ranked if score(i) > 0][:limit]


class HindsightMemory:
    """Hindsight Cloud via hindsight-client (retain / recall)."""

    backend = "hindsight-cloud"

    def __init__(self, api_key: str) -> None:
        from hindsight_client import Hindsight

        self.client = Hindsight(
            base_url=os.environ.get("HINDSIGHT_BASE_URL", "https://api.hindsight.ai"),
            api_key=api_key,
        )
        self.local = LocalMemory()  # timeline + structured fields for the UI
        try:
            self.client.create_bank(BANK_ID)
        except Exception:
            pass  # bank may already exist

    def retain(self, incident: dict) -> None:
        self.local.retain(incident)
        self.client.retain(bank_id=BANK_ID, content=incident_to_text(incident))

    def recall(self, query: str, limit: int = 3) -> list[dict]:
        result = self.client.recall(bank_id=BANK_ID, query=query)
        texts = [getattr(r, "text", str(r)) for r in getattr(result, "results", [])]
        # Map recalled memory text back to structured incidents when possible
        # so the UI can show IDs/owners; otherwise surface the raw memory.
        matched: list[dict] = []
        for text in texts:
            hit = next(
                (i for i in self.local.incidents if i["id"] in text), None
            )
            if hit and hit not in matched:
                matched.append(hit)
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

    @property
    def incidents(self) -> list[dict]:
        return self.local.incidents


def get_memory():
    api_key = os.environ.get("HINDSIGHT_API_KEY", "").strip()
    if api_key:
        try:
            return HindsightMemory(api_key)
        except Exception:
            pass  # fall through to local so the demo stays alive
    return LocalMemory()
