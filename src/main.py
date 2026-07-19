"""Entry point: read Zillow alerts, filter to cool lofts, text the new ones.

Run from repo root:  python -m src.main
"""

import json
import os
import sys

from . import config, filters, notify
from .gmail_client import fetch_matching_emails
from .parser import parse_email


def load_state():
    if not os.path.exists(config.STATE_PATH):
        return {"notified": []}
    with open(config.STATE_PATH) as f:
        return json.load(f)


def save_state(state):
    os.makedirs(os.path.dirname(config.STATE_PATH), exist_ok=True)
    with open(config.STATE_PATH, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True)


def main():
    dry_run = "--dry-run" in sys.argv
    state = load_state()
    already = set(state.get("notified", []))

    emails = fetch_matching_emails(config.GMAIL_QUERY)
    print(f"Fetched {len(emails)} Zillow email(s).")

    # Collect unique listings across all emails this run.
    listings = {}
    for email in emails:
        for listing in parse_email(email["html"], email["text"]):
            listings.setdefault(listing["zpid"], listing)
    print(f"Parsed {len(listings)} unique listing(s).")

    new_matches = []
    for zpid, listing in listings.items():
        if zpid in already:
            continue
        if filters.is_match(listing):
            new_matches.append(listing)

    print(f"{len(new_matches)} new match(es) to notify.")

    for listing in new_matches:
        print(f"  -> {listing.get('address') or listing['url']} ({listing.get('price')})")
        if not dry_run:
            notify.send(listing)
        already.add(listing["zpid"])

    if not dry_run:
        state["notified"] = sorted(already)
        save_state(state)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
