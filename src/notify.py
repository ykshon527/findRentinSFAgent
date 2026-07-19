"""Send SMS alerts via Twilio."""

import os

from twilio.rest import Client


def _client_and_from():
    missing = [
        k
        for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER", "ALERT_TO_NUMBER")
        if not os.environ.get(k)
    ]
    if missing:
        raise RuntimeError(f"Missing Twilio secrets: {', '.join(missing)}")
    client = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
    return client, os.environ["TWILIO_FROM_NUMBER"], os.environ["ALERT_TO_NUMBER"]


def format_message(listing) -> str:
    price = f"${listing['price']:,}/mo" if listing.get("price") else "price N/A"
    beds = f"{listing['beds']}bd" if listing.get("beds") is not None else ""
    addr = listing.get("address") or "New Zillow listing"
    reason = listing.get("_reason")
    parts = [f"🏠 {addr}", f"{price} {beds}".strip(), listing["url"]]
    if reason:
        parts.insert(1, f"({reason})")
    return "\n".join(parts)


def send(listing) -> None:
    client, from_number, to_number = _client_and_from()
    client.messages.create(
        body=format_message(listing),
        from_=from_number,
        to=to_number,
    )
