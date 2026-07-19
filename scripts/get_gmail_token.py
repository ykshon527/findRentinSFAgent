"""Run ONCE on your own computer to mint a Gmail refresh token.

Prereqs:
  1. In Google Cloud Console, create a project, enable the Gmail API, and
     create an OAuth 2.0 Client ID of type "Desktop app". Download the JSON.
  2. pip install google-auth-oauthlib
  3. python scripts/get_gmail_token.py /path/to/downloaded_client_secret.json

It opens a browser, asks you to grant read-only Gmail access, then prints the
three values you paste into GitHub repo secrets:
  GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN

The token is a secret — treat it like a password. It is NOT saved to disk here.
"""

import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/get_gmail_token.py <client_secret.json>")
        return 1

    with open(sys.argv[1]) as f:
        client_config = json.load(f)
    section = client_config.get("installed") or client_config.get("web")
    if not section:
        print("That JSON doesn't look like an OAuth client secret file.")
        return 1

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    # access_type=offline + prompt=consent guarantees a refresh_token is returned.
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    print("\n=== Add these as GitHub repo secrets ===")
    print(f"GMAIL_CLIENT_ID={section['client_id']}")
    print(f"GMAIL_CLIENT_SECRET={section['client_secret']}")
    print(f"GMAIL_REFRESH_TOKEN={creds.refresh_token}")
    print("========================================")
    if not creds.refresh_token:
        print("\nWARNING: no refresh_token returned. Revoke the app's access at")
        print("https://myaccount.google.com/permissions and run this again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
