"""Stateless (memory-OFF) briefing via any OpenAI-compatible provider.

Chain: Groq -> Gemini (AI Studio) -> OpenRouter -> template. The A/B
demo is only honest if the memory-off side is a real LLM too, so we do
not depend on a single provider's signup.
"""

from __future__ import annotations

import os

GENERIC_BRIEFING = (
    "No memory available for this alert. Generic checklist: check recent "
    "deploys, look at error logs and dashboards, check CPU/memory/disk, "
    "consider restarting the service, and escalate to the service owner "
    "if it does not recover."
)

PROVIDERS = [
    ("groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions",
     lambda: os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")),
    ("gemini", "GEMINI_API_KEY",
     "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     lambda: os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")),
    ("openrouter", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     lambda: os.environ.get("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")),
]


def stateless_briefing(service: str, symptoms: str) -> dict:
    prompt = (
        "You are an on-call SRE with NO access to past incident history or "
        f"runbooks. Alert on {service}: {symptoms}. Give a concise generic "
        "triage checklist (likely causes, first 4 steps, who to escalate to)."
    )
    for name, env_key, url, model_fn in PROVIDERS:
        key = os.environ.get(env_key, "").strip()
        if not key:
            continue
        try:
            import httpx

            response = httpx.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": model_fn(),
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                },
                timeout=15.0,
            )
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"]
            return {"engine": f"{name}:{model_fn()}", "text": text}
        except Exception:
            continue
    return {"engine": "template-fallback", "text": GENERIC_BRIEFING}
