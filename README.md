# findRentinSFAgent

A 24/7 agent that watches your Zillow saved-search alert emails, filters them
down to lofts / genuinely cool units, and texts you the new ones — running on
GitHub Actions, so nothing has to stay awake on your machine.

## How it works

```
Zillow Save Search (instant email alerts)   ← you set this up on zillow.com
        ↓
Your Gmail inbox
        ↓
GitHub Actions cron (every ~15 min, free)
   → reads new Zillow alert emails via the Gmail API (read-only)
   → parses each listing (address, price, beds, link, description)
   → keeps only lofts / character units (keyword or LLM judge)
   → skips anything it has already texted you (state/notified.json)
   → texts you the survivors via Twilio SMS
```

Your Zillow saved searches already filter by **neighborhood, price ($3,800–5,000),
and 1+ beds**, so the agent's job is the three things Zillow can't do: judge the
"is it a cool loft" vibe, dedupe, and text you.

## What it does NOT do

It does **not** apply to listings or submit any rental application — that
involves entering personal/financial data and is intentionally out of scope.

---

## One-time setup

You need three accounts/credentials. The agent reads them from GitHub Actions
**secrets** — nothing sensitive is ever committed to the repo.

### 1. Zillow saved searches
On zillow.com (Rentals), create saved searches covering your neighborhoods at
$3,800–5,000, 1+ beds, and set each to **Email · Instant**. See the notes in
the project discussion for the recommended cluster-vs-individual approach.

### 2. Gmail API (read-only) — mint a refresh token
1. In [Google Cloud Console](https://console.cloud.google.com): create a
   project → enable the **Gmail API** → create an **OAuth client ID** of type
   **Desktop app** → download the client-secret JSON.
2. On your own machine:
   ```bash
   pip install google-auth-oauthlib
   python scripts/get_gmail_token.py /path/to/client_secret.json
   ```
   Approve read-only Gmail access in the browser. The script prints
   `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, and `GMAIL_REFRESH_TOKEN`.

### 3. Twilio (SMS)
Create a [Twilio](https://twilio.com) account, get a phone number, and note your
Account SID, Auth Token, and the Twilio number. (Trial accounts can only text
your own verified number and prepend a trial banner — fine for testing.)

### 4. Add GitHub repository secrets
Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | From |
|---|---|
| `GMAIL_CLIENT_ID` | step 2 |
| `GMAIL_CLIENT_SECRET` | step 2 |
| `GMAIL_REFRESH_TOKEN` | step 2 |
| `TWILIO_ACCOUNT_SID` | step 3 |
| `TWILIO_AUTH_TOKEN` | step 3 |
| `TWILIO_FROM_NUMBER` | your Twilio number, e.g. `+14155551234` |
| `ALERT_TO_NUMBER` | your phone, e.g. `+14155559876` |

### 5. Put the workflow on your default branch
GitHub only runs scheduled workflows from the **default branch** (`main`). Merge
this code to `main` so the cron fires.

---

## Optional: smarter "cool loft" judgment with Claude

By default the agent matches loft/character **keywords** (see `src/config.py`) —
free, no extra secret. To have Claude read each listing and judge the vibe
instead, add a repo **variable** `USE_LLM_JUDGE=true` and a secret
`ANTHROPIC_API_KEY`. Cost is a few pennies a month at this volume.

---

## Testing before it's live

- **Dry run:** Actions tab → **rental-agent** → **Run workflow** → check
  "dry run". It parses your inbox and logs matches without sending any SMS.
- **Local:** with the same env vars exported, run `python -m src.main --dry-run`
  from the repo root.

## Calibrating the parser

Zillow's exact email HTML isn't documented, so `src/parser.py` is heuristic. It's
been validated against a representative sample, but once your **first real Zillow
alert email** arrives, do a dry run and confirm the parsed price/beds/address
look right. If Zillow's format differs, adjust `src/parser.py`.

## Tuning what counts as a match

Everything is in `src/config.py`: price band, min beds, the loft/character
keyword list, the Gmail search query, and the LLM criteria text.

## Layout

```
.github/workflows/rental-agent.yml   # the cron + run + state-commit
src/config.py                        # all tunable criteria
src/gmail_client.py                  # read-only Gmail access
src/parser.py                        # Zillow email → listing records
src/filters.py                       # keyword or LLM "cool loft" judge
src/notify.py                        # Twilio SMS
src/main.py                          # orchestration + dedupe
scripts/get_gmail_token.py           # one-time local OAuth helper
state/notified.json                  # dedupe store (auto-committed by the job)
```
