"""Search criteria and tunable settings for the rental agent.

Most of your hard filters (neighborhood, price, beds) are already applied by
your Zillow saved searches, so this file mainly controls the "is it a cool
loft?" judgment and a few safety-net checks.
"""

import os

# --- Hard filters (safety net; Zillow already applies these too) ---
MIN_PRICE = 3800
MAX_PRICE = 5000
MIN_BEDS = 1  # 1+ bedroom; studios are excluded

# Neighborhoods you care about. Used only as a soft signal — the saved
# searches already scope by area, so a listing is NOT dropped just because we
# can't detect its neighborhood from the email text.
NEIGHBORHOODS = [
    "soma",
    "south of market",
    "potrero hill",
    "rincon hill",
    "russian hill",
    "hayes valley",
    "dogpatch",
    "noe valley",
    "north beach",
    "mission",
]

# --- "Cool loft / character unit" detection ---
# Any of these appearing in the listing title/description marks it as a match
# when running in keyword mode (the default, no API key required).
LOFT_KEYWORDS = [
    "loft",
    "exposed brick",
    "exposed beam",
    "industrial",
    "high ceiling",
    "soaring ceiling",
    "vaulted",
    "mezzanine",
    "open floor plan",
    "open concept",
    "concrete floor",
    "polished concrete",
    "timber",
    "warehouse",
    "converted",
    "live/work",
    "live work",
    "gallery",
    "skylight",
    "floor-to-ceiling",
    "floor to ceiling",
    "factory",
    "historic",
    "character",
    "brick wall",
]

# --- Gmail search ---
# Zillow sends alerts from several subdomains; `from:zillow.com` matches them.
# Lookback window should comfortably exceed the cron interval so nothing is
# missed if a run is delayed. Dedup makes overlap harmless.
GMAIL_QUERY = "from:zillow.com newer_than:3h"

# --- LLM judge (optional upgrade) ---
# When true, Claude reads each listing and decides whether it's a genuinely
# cool place for a couple in their late 20s, instead of keyword matching.
# Requires the ANTHROPIC_API_KEY secret.
USE_LLM_JUDGE = os.environ.get("USE_LLM_JUDGE", "false").lower() == "true"
LLM_MODEL = "claude-sonnet-5"

# The vibe we ask the LLM to score against, in your words.
LLM_CRITERIA = (
    "A loft, or otherwise a genuinely cool, characterful place to live as a "
    "couple in their late 20s. Think exposed brick/beams, industrial or "
    "warehouse conversions, high ceilings, open floor plans, lots of light, "
    "unique architecture. Generic boxy new-construction apartments do NOT "
    "count unless they're unusually striking. Must be 1+ bedroom (not a studio)."
)

# Path to the dedup store, relative to repo root.
STATE_PATH = os.environ.get("STATE_PATH", "state/notified.json")
