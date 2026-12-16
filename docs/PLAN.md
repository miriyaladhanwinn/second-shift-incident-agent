# HackWithHyderabad 4.0 — Incident Response Agent plan

Team: Looping (Miriyala Dhanwinn + Eswar Aditya)
Event: Fri 18 Dec 2026, Microsoft Office Hyderabad; shortlist Wed 16 Dec; finale Mon 21 Dec.

## Problem (from the official doc)
Every team builds an AI agent using **Hindsight** memory (Vectorize) and must also
download/use **Band AI desktop**. Avoid student-centric projects. Memory must be
central and visible, with a clear before/after: generic without memory, dramatically
better with it.

Judging: Innovation 30% · Hindsight memory 25% · Technical 20% · UX 15% · Impact 10%.

Submission: GitHub repo, demo video, live demo, explanation of Hindsight memory use,
and content deliverables (article + social post + video) from **every** team member,
per the official content guide.

## Product: "Second Shift" — the on-call engineer who never forgets
An incident response agent for engineering teams. When production breaks at 3 AM,
the agent recalls every past incident with similar symptoms, what the root cause
turned out to be, which runbook/fix actually worked, and what wasted time — then
briefs the on-call engineer in seconds and learns from the outcome.

### Why memory is the star
- Interaction 1 (no memory): generic checklist — "check logs, check CPU, restart".
- After retaining past incidents: "This matches INC-1042 (payments API, pool
  exhaustion after deploy). Restarting did NOT help last time; raising pool size
  20→50 and rolling back migration 0041 fixed it in 11 minutes. Owner: Priya."
- Every resolved incident is retained, so the agent measurably improves:
  the demo shows the same alert answered before and after learning.

### Core loop (Hindsight operations)
1. **Retain** — every incident report, post-mortem, runbook outcome and
   "what didn't work" note is retained into the team's memory bank.
2. **Recall** — a new alert (service + symptoms + error text) recalls similar
   past incidents, root causes and successful fixes.
3. **Reflect** — the agent synthesises a briefing: most likely cause, ranked
   fixes with past success evidence, who solved it before, what to avoid.

## Architecture
- Backend: FastAPI (Python) — `app/main.py`
  - `POST /incidents` — log a resolved incident → retained to Hindsight
  - `POST /alerts/triage` — new alert → recall + reflect → briefing
  - `POST /alerts/triage?memory=off` — same alert with memory disabled (demo A/B)
  - `GET /incidents` — incident timeline (seed + logged)
  - `GET /health`
- Memory layer: `app/memory.py`
  - Hindsight Cloud via `hindsight-client` when `HINDSIGHT_API_KEY` is set
    (base URL `https://api.hindsight.ai`, bank per team).
  - Local fallback (keyword recall over seed data) so the demo never dies
    without network/keys — clearly labelled in responses as `memory_backend`.
- LLM: Groq (`openai/gpt-oss-120b` or `qwen/qwen3-32b`, per doc) when
  `GROQ_API_KEY` is set; deterministic template briefing otherwise.
- Frontend: single-page UI served by FastAPI (`app/static/index.html`) —
  alert form, A/B toggle (memory on/off), briefing card, incident timeline,
  "log resolution" form that feeds memory live during the demo.
- Seed data: `data/seed_incidents.json` — 8 realistic past incidents across
  payments, auth, search, notifications, checkout (synthetic, realistic names).

## Demo script (60–90 seconds)
1. Alert arrives: "payments-api p99 latency 8s, DB connection timeouts after deploy."
2. Memory OFF → generic checklist. (5 seconds, judges feel the pain)
3. Memory ON → briefing cites INC-1042 + INC-0987, exact fix, what not to do,
   who to ping. 
4. Resolve it live, log the outcome → retained.
5. Fire a variant alert → agent now also cites the incident resolved 30 seconds
   ago. "It learned during this demo."

## Build order (18 Dec is 3 days away; shortlist 16 Dec)
1. [x] Scaffold: backend, memory layer, seed data, UI, tests
2. [~] Hindsight Cloud account created 15 Dec via GitHub, $50 promo applied,
       API key `looping-incident-agent` created (shown once — still to copy via
       secure entry and set `HINDSIGHT_API_KEY`); verify retain/recall pending
3. [ ] Groq API key — sign-in still unresolved as of 16 Dec 00:55 IST, no key
       yet; verify briefing generation once created; keep template fallback.
       Note: Google Colab checked 16 Dec — 0 compute units, free tier; Colab
       is not needed for Second Shift (Groq + Hindsight cover LLM + memory,
       no GPU training in this build)
4. [~] Band account created 15 Dec (free, miriyaladhanwinn@gmail.com);
       Band AI desktop install on Dhanwinn's Windows PC still pending,
       then use during build + screenshot for submission
5. [ ] Seed the live bank with seed incidents; rehearse A/B demo end-to-end
6. [ ] Deploy live demo (free host); GitHub repo public + README
7. [ ] Demo video (≤3 min), article + social post + video per member
8. [ ] Submission form when shared; memory-use explanation from README

## Roles
- Dhanwinn: backend, Hindsight integration, demo script
- Eswar: frontend polish, seed data realism, video/content

## Risks
- Venue Wi-Fi / API outage → local fallback memory + template briefing keep
  the demo alive; pre-seed and pre-record the video as backup.
- Hindsight extraction latency on retain → seed early; live-log step uses a
  short incident so recall picks it up fast; fallback covers the gap.
- Scope creep → one workflow (triage briefing), one persona (on-call engineer).
