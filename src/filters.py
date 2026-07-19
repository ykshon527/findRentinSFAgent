"""Decide whether a listing is worth texting you about.

Two modes:
  - keyword (default): match against LOFT_KEYWORDS. Free, no API key.
  - LLM judge (USE_LLM_JUDGE=true): Claude scores the vibe. Needs ANTHROPIC_API_KEY.

Price/beds are a safety net only — your saved searches already enforce them, and
we don't drop a listing just because those fields couldn't be parsed.
"""

import json

from . import config


def passes_hard_filters(listing) -> bool:
    price = listing.get("price")
    beds = listing.get("beds")
    if price is not None and not (config.MIN_PRICE <= price <= config.MAX_PRICE):
        return False
    if beds is not None and beds < config.MIN_BEDS:  # excludes studios (beds == 0)
        return False
    return True


def keyword_is_cool(listing) -> bool:
    blob = f"{listing.get('address', '')} {listing.get('text', '')}".lower()
    return any(kw in blob for kw in config.LOFT_KEYWORDS)


def llm_is_cool(listing) -> bool:
    import anthropic

    client = anthropic.Anthropic()
    prompt = (
        f"You are screening rental listings against this preference:\n\n"
        f"{config.LLM_CRITERIA}\n\n"
        f"Listing text:\n\"\"\"\n{listing.get('text', '')[:2000]}\n\"\"\"\n\n"
        f'Reply with a JSON object only: {{"cool": true|false, "reason": "<short>"}}.'
    )
    msg = client.messages.create(
        model=config.LLM_MODEL,
        max_tokens=512,
        # This is a cheap classification; disable thinking so the token budget
        # isn't consumed before the JSON answer (adaptive thinking is on by
        # default on Sonnet 5 and counts against max_tokens).
        thinking={"type": "disabled"},
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    raw = raw[raw.find("{") : raw.rfind("}") + 1]
    try:
        verdict = json.loads(raw)
    except json.JSONDecodeError:
        return False
    listing["_reason"] = verdict.get("reason", "")
    return bool(verdict.get("cool"))


def is_match(listing) -> bool:
    if not passes_hard_filters(listing):
        return False
    if config.USE_LLM_JUDGE:
        return llm_is_cool(listing)
    return keyword_is_cool(listing)
