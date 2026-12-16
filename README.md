# Second Shift — Incident Response Agent

**HackWithHyderabad 4.0 · Team Looping (Miriyala Dhanwinn + Eswar Aditya)**

The on-call engineer who never forgets. When production breaks at 3 AM,
Second Shift recalls every past incident with similar symptoms — root cause,
the fix that actually worked, what wasted time, and who solved it — and
briefs the on-call engineer in seconds. Every resolved incident is retained,
so the agent gets measurably better with each outage.

## How Hindsight memory is used

- **Retain** — every incident report / post-mortem (symptoms, root cause,
  fix that worked, what did not work, owner, resolution time) is retained
  into the team's Hindsight memory bank via `hindsight-client`.
- **Recall** — a new alert (service + symptoms) recalls similar past
  incidents from the bank.
- **Reflect** — the recalled incidents are synthesised into a triage
  briefing: most likely cause, ranked fixes with past evidence, what to
  avoid, who to ping (Groq LLM when configured, template otherwise).

Memory is the product, not a feature: triage the same alert with memory
off and you get a generic checklist; with memory on you get "this is
INC-1042 again — restarting won't help, raise the pool and roll back the
migration, Priya fixed it in 11 minutes last time." The UI has an A/B
toggle so judges can see the difference live, and logging a resolution
during the demo makes the very next triage cite it.

If no Hindsight key is configured, the app falls back to local keyword
recall over the seed data so the demo never dies — and every response
honestly reports which backend answered (`memory_backend`).

**Live demo:** https://second-shift-incident-agent.onrender.com

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env   # add HINDSIGHT_API_KEY (+ GROQ/GEMINI/OPENROUTER for memory-OFF LLM)
uvicorn app.main:app --reload --port 8000
# open http://localhost:8000
```

Tests: `pytest -q` (runs fully offline on the local fallback).

## API

| Endpoint | What it does |
| --- | --- |
| `POST /alerts/triage` | New alert → recall + reflect briefing (`?use_memory=false` or `?memory=off` for A/B) |
| `POST /alerts/compare` | Same alert memory OFF vs ON + impact delta (minutes saved, dead ends avoided) |
| `GET /memory/handoff` | Living shift-handoff mental model |
| `POST /admin/seed` | Seed bank (guarded by `ADMIN_TOKEN` when set, idempotent) |
| `POST /incidents` | Log a resolved incident → retained to memory |
| `GET /incidents` | Incident timeline |
| `GET /health` | Status + active memory backend |

## Stack

FastAPI · Hindsight Cloud (`hindsight-client`) · Groq · vanilla JS frontend.
Seed incidents in `data/seed_incidents.json` are synthetic but realistic.

![Band AI desktop](docs/band-ai-desktop.png)
