"""Anthropic Claude client for reviewing Revit family rename plans."""

from __future__ import annotations

import json
from typing import Any

from anthropic import Anthropic


DEFAULT_MODEL = "claude-sonnet-4-5"


def summarize_rename_plan(
    plan_rows: list[dict[str, Any]],
    api_key: str,
    model: str = DEFAULT_MODEL,
) -> str:
    """
    Ask Claude to summarize and flag issues in a proposed rename plan.

    Returns a short human-readable summary string.
    Raises on API errors so the caller can fail soft in the UI.
    """
    if not api_key or not api_key.strip():
        raise ValueError("Anthropic API key is missing")

    payload = [
        {
            "old_name": row["old_name"],
            "new_name": row["new_name"],
            "needs_rename": row.get("needs_rename", row["old_name"] != row["new_name"]),
            "conflict": bool(row.get("conflict")),
            "conflict_reason": row.get("conflict_reason") or "",
        }
        for row in plan_rows
    ]

    system = (
        "You review proposed Revit family (.rfa) file renames. "
        "Names are normalized by replacing spaces and dashes/hyphens with underscores. "
        "Respond with a brief plain-text summary only: count of renames vs unchanged, "
        "count of conflicts, and any notable naming issues "
        "(leading/trailing underscores, empty stems, odd patterns). "
        "Do not invent new names. Keep the response under 200 words."
    )

    user_message = (
        "Review this rename plan JSON and summarize it:\n\n"
        f"{json.dumps(payload, indent=2)}"
    )

    client = Anthropic(api_key=api_key.strip())
    message = client.messages.create(
        model=model,
        max_tokens=500,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )

    parts: list[str] = []
    for block in message.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    text = "\n".join(parts).strip()
    if not text:
        raise RuntimeError("Claude returned an empty response")
    return text
