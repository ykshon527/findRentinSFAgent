"""Read-only Gmail access using an OAuth refresh token.

The refresh token is minted once locally with scripts/get_gmail_token.py and
stored as a GitHub Actions secret. This module never needs interactive login.
"""

import base64
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _credentials() -> Credentials:
    missing = [
        k
        for k in ("GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET", "GMAIL_REFRESH_TOKEN")
        if not os.environ.get(k)
    ]
    if missing:
        raise RuntimeError(f"Missing Gmail secrets: {', '.join(missing)}")

    return Credentials(
        token=None,
        refresh_token=os.environ["GMAIL_REFRESH_TOKEN"],
        client_id=os.environ["GMAIL_CLIENT_ID"],
        client_secret=os.environ["GMAIL_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )


def _service():
    return build("gmail", "v1", credentials=_credentials(), cache_discovery=False)


def _walk_parts(payload):
    """Yield every MIME part in a message payload, depth-first."""
    stack = [payload]
    while stack:
        part = stack.pop()
        yield part
        for child in part.get("parts", []) or []:
            stack.append(child)


def _decode(data: str) -> str:
    return base64.urlsafe_b64decode(data.encode("utf-8")).decode("utf-8", "replace")


def fetch_matching_emails(query: str):
    """Return a list of {id, subject, html, text} for messages matching query."""
    svc = _service()
    listed = (
        svc.users()
        .messages()
        .list(userId="me", q=query, maxResults=50)
        .execute()
    )
    results = []
    for meta in listed.get("messages", []):
        msg = (
            svc.users()
            .messages()
            .get(userId="me", id=meta["id"], format="full")
            .execute()
        )
        payload = msg.get("payload", {})
        headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
        html, text = "", ""
        for part in _walk_parts(payload):
            body = part.get("body", {})
            data = body.get("data")
            if not data:
                continue
            mime = part.get("mimeType", "")
            if mime == "text/html" and not html:
                html = _decode(data)
            elif mime == "text/plain" and not text:
                text = _decode(data)
        results.append(
            {
                "id": meta["id"],
                "subject": headers.get("subject", ""),
                "html": html,
                "text": text,
            }
        )
    return results
