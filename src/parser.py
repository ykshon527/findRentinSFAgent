"""Extract listing records from Zillow alert emails.

Zillow links each listing as .../homedetails/<slug>/<zpid>_zpid/ . We anchor on
that zpid (Zillow's stable listing id) and pull the nearest price / beds /
address text out of the surrounding HTML.

NOTE: Zillow's exact email markup isn't documented and changes over time. This
parser is heuristic and should be calibrated against a real alert email — see
the calibration note in the README. Each listing dict looks like:

    {"zpid": "12345678", "url": "...", "price": 4200, "beds": 1,
     "address": "123 Main St", "text": "<all nearby text for judging>"}
"""

import re
from urllib.parse import unquote

from bs4 import BeautifulSoup

ZPID_RE = re.compile(r"/(\d+)_zpid", re.IGNORECASE)
PRICE_RE = re.compile(r"\$\s?([\d,]{3,})")
BEDS_RE = re.compile(r"(\d+)\s*(?:bd|bed)", re.IGNORECASE)
STUDIO_RE = re.compile(r"\bstudio\b", re.IGNORECASE)


def _find_zpid(url: str):
    # zpid may be in the visible URL or inside a URL-encoded tracking redirect.
    for candidate in (url, unquote(url)):
        m = ZPID_RE.search(candidate)
        if m:
            return m.group(1)
    return None


def _canonical_url(zpid: str) -> str:
    return f"https://www.zillow.com/homedetails/{zpid}_zpid/"


def _count_listing_links(node) -> int:
    """How many distinct listing (zpid) links live under this node."""
    zpids = set()
    for a in node.find_all("a", href=True):
        zpid = _find_zpid(a["href"])
        if zpid:
            zpids.add(zpid)
    return len(zpids)


def _listing_card(anchor):
    """Climb to the tightest ancestor that still wraps only this one listing.

    Zillow nests each listing card several tables deep, so a fixed number of
    hops is unreliable. Instead we climb as long as the ancestor contains a
    single listing link, and stop right before it would swallow a sibling
    listing. That isolates one card's price / beds / description text.
    """
    card = anchor
    while card.parent is not None and _count_listing_links(card.parent) <= 1:
        card = card.parent
    return card


def parse_email(html: str, text: str):
    """Return a list of listing dicts found in one email."""
    listings = {}

    if html:
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            zpid = _find_zpid(a["href"])
            if not zpid:
                continue
            # Use the enclosing card's text as context for price/beds/vibe.
            context = _listing_card(a).get_text(" ", strip=True)

            existing = listings.get(zpid)
            # Keep whichever context is richer (longer) for this zpid.
            if existing and len(existing["text"]) >= len(context):
                continue

            listings[zpid] = {
                "zpid": zpid,
                "url": _canonical_url(zpid),
                "price": _extract_price(context),
                "beds": _extract_beds(context),
                "address": _extract_address(a, context),
                "text": context,
            }

    # Fall back to plain text if HTML yielded nothing.
    if not listings and text:
        for m in ZPID_RE.finditer(text):
            zpid = m.group(1)
            window = text[max(0, m.start() - 200) : m.end() + 200]
            listings[zpid] = {
                "zpid": zpid,
                "url": _canonical_url(zpid),
                "price": _extract_price(window),
                "beds": _extract_beds(window),
                "address": "",
                "text": window,
            }

    return list(listings.values())


def _extract_price(text: str):
    prices = [int(p.replace(",", "")) for p in PRICE_RE.findall(text)]
    # Rent is the plausible-monthly-rent figure; ignore stray large/small numbers.
    plausible = [p for p in prices if 500 <= p <= 20000]
    return plausible[0] if plausible else None


def _extract_beds(text: str):
    if STUDIO_RE.search(text):
        return 0
    m = BEDS_RE.search(text)
    return int(m.group(1)) if m else None


def _extract_address(anchor, context: str):
    # Prefer the anchor's own text if it looks like an address; else first
    # street-like fragment in the context.
    label = anchor.get_text(" ", strip=True)
    if re.search(r"\d+\s+\w+", label):
        return label
    m = re.search(r"\d{1,5}\s+[A-Za-z0-9.\s]+(?:St|Ave|Blvd|Rd|Dr|Ct|Ln|Way|Pl|Ter)\b", context)
    return m.group(0).strip() if m else ""
