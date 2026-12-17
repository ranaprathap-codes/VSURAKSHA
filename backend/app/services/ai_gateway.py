"""Hybrid AI Model Gateway: deterministic rules, local NLP, and optional external API with privacy & cost controls."""

from __future__ import annotations

import json
import re
import threading
from datetime import UTC, datetime

import httpx

from app.core.config import settings

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{7,}\d)")
_CARD_RE = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")

_budget_lock = threading.Lock()
_budget_state = {"day": "", "count": 0}


def scrub_pii(text: str) -> str:
    """Redact common victim PII patterns before any outbound external AI call."""
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", text or "")
    cleaned = _CARD_RE.sub("[REDACTED_CARD]", cleaned)
    cleaned = _PAN_RE.sub("[REDACTED_PAN]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    return cleaned


def _consume_external_budget() -> bool:
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    with _budget_lock:
        if _budget_state["day"] != today:
            _budget_state["day"] = today
            _budget_state["count"] = 0
        if _budget_state["count"] >= max(0, settings.ai_max_external_calls_per_day):
            return False
        _budget_state["count"] += 1
        return True


def get_gateway_status() -> dict:
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    with _budget_lock:
        used = _budget_state["count"] if _budget_state["day"] == today else 0
    external_configured = bool(settings.ai_provider_url.strip() and settings.ai_provider_api_key.strip())
    return {
        "mode": "hybrid_local_and_external" if external_configured else "local_deterministic_and_nlp",
        "local_engine": "vsuraksha-tfidf-rule-triage-v2",
        "external_configured": external_configured,
        "external_model": settings.ai_model_name if external_configured else None,
        "privacy_pii_scrubbing": True,
        "timeout_seconds": settings.ai_timeout_seconds,
        "daily_budget_limit": settings.ai_max_external_calls_per_day,
        "daily_budget_used": used,
        "authoritative_human_gate": True,
    }


def enrich_with_hybrid_ai(*, category: str, title: str, description: str, local_summary: str) -> dict:
    """Consult external LLM gateway when configured, falling back seamlessly to local model."""
    external_configured = bool(settings.ai_provider_url.strip() and settings.ai_provider_api_key.strip())
    if not external_configured:
        return {
            "gateway_mode": "local_only",
            "provider_used": "vsuraksha-local-nlp-v2",
            "pii_scrubbed": True,
            "summary": local_summary,
            "recommended_checks": [
                "Verify claimed organization identity out of band.",
                "Cross-check extracted domains and payment handles in Threat Graph.",
            ],
            "fallback_reason": None,
        }

    if not _consume_external_budget():
        return {
            "gateway_mode": "local_fallback",
            "provider_used": "vsuraksha-local-nlp-v2",
            "pii_scrubbed": True,
            "summary": local_summary,
            "recommended_checks": ["Daily external AI budget cap reached; local analysis used."],
            "fallback_reason": "DAILY_BUDGET_EXCEEDED",
        }

    redacted_title = scrub_pii(title)
    redacted_desc = scrub_pii(description)[:1800]
    prompt = (
        "You are an advisory scam-triage assistant for V-SURAKSHA. Never declare guilt or verify claims. "
        f"Category hint: {category}. Title: {redacted_title}. Description: {redacted_desc}. "
        "Return strict JSON with keys: summary (max 220 chars) and recommended_checks (array of up to 3 short verification steps)."
    )
    try:
        with httpx.Client(timeout=settings.ai_timeout_seconds) as client:
            resp = client.post(
                settings.ai_provider_url.strip(),
                headers={
                    "Authorization": f"Bearer {settings.ai_provider_api_key.strip()}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.ai_model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            parsed = json.loads(content) if content.strip().startswith("{") else {}
            return {
                "gateway_mode": "hybrid_external_and_local",
                "provider_used": settings.ai_model_name,
                "pii_scrubbed": True,
                "summary": (parsed.get("summary") or local_summary)[:300],
                "recommended_checks": parsed.get("recommended_checks") or [],
                "fallback_reason": None,
            }
    except Exception as exc:  # noqa: BLE001
        return {
            "gateway_mode": "local_fallback",
            "provider_used": "vsuraksha-local-nlp-v2",
            "pii_scrubbed": True,
            "summary": local_summary,
            "recommended_checks": ["External AI call timed out or errored; local analysis used."],
            "fallback_reason": type(exc).__name__,
        }
