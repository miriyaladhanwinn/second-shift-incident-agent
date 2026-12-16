# Second Shift — content pack (HackWithHyderabad 4.0, Team Looping)

Each member publishes their OWN article + post + video. Drafts below are
starting points — rewrite in your own voice before posting. Nothing here
claims live Hindsight backend until HINDSIGHT_API_KEY is set on Render and
/health shows hindsight-cloud; update wording then.

## Dhanwinn article draft
Title: Second Shift: the on-call engineer who never forgets

When production breaks at 3 AM, the fix for the same failure last month
lives in one person's head. We built Second Shift at HackWithHyderabad 4.0
so the agent remembers instead. Every resolved incident is retained into a
Hindsight memory bank — symptoms, root cause, the fix that worked, what
wasted time, who solved it. A new alert recalls similar incidents, and
Hindsight's native reflect() synthesises a structured briefing under two
directives: never repeat failed fixes, and always cite incident provenance.
A living shift-handoff mental model summarises recurring failure patterns
across services. The demo is side-by-side: same alert, memory off gives a
generic checklist (restart pods); memory on cites INC-1042, warns that
restarting did not help, gives the exact fix, names Priya, and estimates
34 minutes saved. We also quarantine prompt-injection directives hiding in
untrusted log text before they can enter long-term memory. Memory is not a
feature here — it is the product.

## Eswar article draft (distinct angle)
Title: Designing the 5-second before/after: glass-box memory for on-call

Most agent demos hide memory behind a chat box. We made memory visible:
side-by-side memory OFF vs ON, a do-not-repeat warning card, minutes-saved
delta, a memory trace drawer showing recalled incidents and reflect
provenance, and a shift-handoff panel. Judges should not have to toggle and
remember — the contrast has to land in five seconds. This post covers the
UX decisions, preset demo scenarios, and how we evaluated the A/B honestly
(same alert, stateless LLM baseline vs Hindsight-backed briefing).

## Social posts (each member posts their own)
Dhanwinn: Built Second Shift at HackWithHyderabad 4.0 with Team Looping —
an incident response agent powered by Hindsight memory. Memory off: generic
checklist. Memory on: it remembers INC-1042, the exact fix, what not to
repeat, and who solved it. Live: https://second-shift-incident-agent.onrender.com
Repo: https://github.com/miriyaladhanwinn/second-shift-incident-agent
#HackWithHyderabad #Hindsight #BandAI

Eswar: Same alert, two answers. Without memory: restart pods. With
Hindsight memory: don't — that failed on INC-1042, do this instead, ping
Priya, save ~34 minutes. That's Second Shift, our HackWithHyderabad 4.0
build with Team Looping. #HackWithHyderabad #Hindsight #BandAI

## Demo video script (≤3 min, real screen recording)
0:00 Problem + status bar (backend, bank, incident count)
0:20 Side-by-side payments-api alert: OFF generic vs ON INC-1042,
     do-not-repeat, Priya, minutes saved
1:00 Memory trace drawer + shift-handoff mental model
1:45 Log a new resolution live -> variant alert cites it
2:30 Poisoned-log preset: injection quarantined + Band AI usage shot
2:50 Repo + live URL + team

## Eswar message draft (send yourself)
Hi Eswar, Second Shift update: repo + live demo are up, Gemini-reviewed
improvements shipped (native reflect, side-by-side compare, sanitizer,
9/9 tests). Pending: Hindsight key into Render env, Band desktop install +
screenshot, demo video, and each of us needs article + post + video.
Shortlist expected today, finale 21 Dec Microsoft Hyderabad. Your article
angle draft is in docs/CONTENT.md — please rewrite in your voice.
