# Second Shift — submission pack (HackWithHyderabad 4.0, Team Looping)

Status 16 Dec 2026: build complete locally, 4/4 tests pass. Submission form
not yet shared by organisers; shortlist announcement expected 16 Dec;
finale Mon 21 Dec, Microsoft Office Hyderabad. Nothing can be submitted
until the form link arrives — this pack is ready to paste into it.

## Project name
Second Shift — Incident Response Agent

## One-liner
The on-call engineer who never forgets: an AI agent that recalls every past
incident with similar symptoms, the root cause, the fix that actually
worked, what wasted time, and who solved it — then briefs the on-call
engineer in seconds and learns from every resolution.

## Problem
When production breaks at 3 AM, the knowledge of how the same failure was
fixed last time lives in one engineer's head, a buried post-mortem, or
nowhere. Teams re-diagnose known failures from scratch, retry fixes that
already failed, and lose the lesson when people rotate off on-call.

## How Hindsight memory is used (the core)
- **Retain** — every incident report / post-mortem (symptoms, root cause,
  fix that worked, what did not work, owner, resolution time) is retained
  into the team's Hindsight memory bank (`looping-incident-agent`) via
  `hindsight-client`.
- **Recall** — a new alert (service + symptoms) recalls similar past
  incidents from the bank.
- **Reflect** — Hindsight native `reflect()` with structured schema under
  directives (never repeat failed fixes, cite provenance) + living Active
  Shift Handoff mental model. Side-by-side `/alerts/compare` shows memory
  OFF vs ON with minutes-saved/dead-ends-avoided delta; poisoned-log
  injection directives are quarantined before retain.
- Memory is visibly central: the UI A/B toggle triages the same alert with
  memory off (generic checklist) vs on (cites INC-1042, exact fix, owner).
  Logging a resolution during the demo is retained live, and the next
  triage cites it — the agent learns in front of the judges.
- Honest fallback: without a Hindsight key the app uses local keyword
  recall over seed data and every response reports `memory_backend`, so
  the demo never dies and nothing is faked.

## Stack
FastAPI · Hindsight Cloud · Groq · vanilla JS frontend · Docker/Render
deploy (`Dockerfile`, `render.yaml`) · pytest (11/11 offline).

## Demo script (60–90 s)
1. Alert: "payments-api p99 latency 8s, DB connection timeouts after deploy."
2. Memory OFF → generic checklist.
3. Memory ON → briefing cites INC-1042 + INC-0987: migration 0041 pool
   exhaustion, raise pool 20→50 + roll back, restarting did NOT help,
   Priya Nair fixed it in 11 minutes.
4. Log the resolution live → retained.
5. Variant alert → agent also cites the incident resolved 30 seconds ago.

## Still needed before final submission
- [ ] Groq API key (signup was blocked 15 Dec; retry in progress 16 Dec)
- [ ] Hindsight key wired into deployment env; verify live retain/recall;
      seed bank via `POST /admin/seed`
- [x] Public GitHub repo: https://github.com/miriyaladhanwinn/second-shift-incident-agent
- [x] Live demo: https://second-shift-incident-agent.onrender.com (Render free, Docker, Singapore; health ok, local-fallback until HINDSIGHT_API_KEY env added — browser paste failed, key in Hindsight tab/clipboard)
- [x] Demo video recorded 16 Dec (20s real screen recording, compare + poisoned-log flow)
- [x] Band AI desktop installed 16 Dec (screenshot proof), agent @miriyaladhanwinn/second-shift + room "Second Shift — HackWithHyderabad" created, work assigned
- [ ] Article + social post + video from EACH member (Dhanwinn + Eswar) —
      drafts below, each member posts their own
- [ ] Submission form link from organisers

## Article draft (each member adapts in own words)
Title: "Second Shift: building an on-call agent that never forgets at
HackWithHyderabad 4.0"
Outline: the 3 AM problem → why memory, not another chatbot → Hindsight
retain/recall/reflect loop → A/B demo moment → what we learned → what's next.

## Social post draft (each member posts their own)
"Built Second Shift at HackWithHyderabad 4.0 with Team Looping — an
incident response agent powered by Hindsight memory. Same alert, memory
off: generic checklist. Memory on: it remembers INC-1042, the exact fix,
and who solved it. Every resolution it logs makes the next briefing
smarter. #HackWithHyderabad #Hindsight #BandAI"

## Finale runbook (Mon 21 Dec, Microsoft Office Hyderabad)
- Wake Render 10 min before pitching: GET /health (avoid cold start).
- Fresh incident ID on stage (check /incidents first; INC-1140/1141).
- Backups: local uvicorn + recorded demo MP4 open in separate tab.
- Open Glass-Box Memory Trace once: based_on IDs, directives, mental model.
- Hindsight explanation for form: five primitives — Retain (sanitized),
  Recall (glass-box trace), native Reflect (schema-validated briefing),
  Directives (never repeat failed fixes; cite provenance), Living Mental
  Model (Active Shift Handoff Brief). Side-by-side OFF vs ON comparator;
  every response honestly reports memory_backend.
