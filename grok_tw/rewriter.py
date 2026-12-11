"""Put the two passes together.

1. The offline rules always run.
2. When a key is configured and the caller does not ask for offline mode, the
   model gets a short brief and tightens the wording.
"""
from __future__ import annotations

from . import grok, rules

SYSTEM_PROMPT = (
    "You rewrite Traditional Chinese so it reads like a person wrote it.\n"
    "Rules:\n"
    "- Keep every fact, number, date, condition and proper name unchanged.\n"
    "- Keep Taiwan wording and full width punctuation for Chinese sentences.\n"
    "- Cut filler, empty conclusions and formulaic openings; do not add a new "
    "closing line.\n"
    "- Be concrete. If a sentence carries no information, delete it.\n"
    "- Do not invent personal experience, statistics or sources.\n"
    "- Reply with the rewritten text only."
)

OFFLINE_NOTE = "離線規則版：offline rules pass only, no API call was made."


def rewrite(text: str, use_api: bool | None = None, chat_fn=None) -> dict:
    """Rewrite a piece of Chinese text.

    ``use_api`` defaults to "call the model when a key is configured".
    """
    original = text or ""
    offline_text = rules.rewrite_offline(original)
    result = {
        "input": original,
        "offline_text": offline_text,
        "text": offline_text,
        "mode": "offline",
        "notes": rules.changes(original),
        "error": None,
    }

    if use_api is None:
        use_api = bool(grok.api_key())
    if not use_api:
        result["notes"] = list(result["notes"]) + [OFFLINE_NOTE]
        return result

    if chat_fn is None:
        chat_fn = grok.chat
    try:
        polished = chat_fn([
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": original},
        ])
    except Exception as exc:
        result["error"] = str(exc)
        result["notes"] = list(result["notes"]) + [
            OFFLINE_NOTE, "model pass failed: %s" % exc]
        return result

    result["text"] = polished or offline_text
    if not (polished or "").strip():
        # An empty answer is a failed pass, not a result.
        result["error"] = "the model returned an empty answer"
        result["notes"] = list(result["notes"]) + [
            OFFLINE_NOTE, "model pass failed: empty answer"]
        return result
    result["mode"] = "api"
    return result
