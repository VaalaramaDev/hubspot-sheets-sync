# HubSpot → Google Sheets Sync

A FastAPI webhook service that listens to HubSpot contact events and mirrors them into a Google Sheet in real time. Supports full CRUD — contact creation, property updates, and deletion — with HMAC-SHA256 signature validation and a built-in simulation script for local testing.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-009688?logo=fastapi&logoColor=white)
![Google Sheets](https://img.shields.io/badge/Google%20Sheets-gspread-34A853?logo=googlesheets&logoColor=white)
![HubSpot](https://img.shields.io/badge/HubSpot-Webhook-ff7a59?logo=hubspot&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

---

## Features

- Accepts HubSpot contact webhooks via `POST /webhook/hubspot`
- HMAC-SHA256 signature validation (optional, enabled when `HUBSPOT_CLIENT_SECRET` is set)
- Fetches full contact data from HubSpot API before writing to Sheets
- **Create** — appends a new row on `contact.creation`
- **Update** — updates existing row on `contact.propertyChange` (upserts if not found)
- **Delete** — removes row on `contact.deletion`
- Header row auto-created on first Sheets operation
- Mock mode for local testing without a real HubSpot account (`test_*` tokens)
- Simulation script to fire all three event types with correct HMAC signatures
- `/health` endpoint for uptime monitoring
- Swagger UI at `/docs`
- Docker Compose deployment with read-only credentials volume mount

---

## Architecture

```
HubSpot (or simulate.py)
  └─ POST /webhook/hubspot
       └─ HMAC-SHA256 signature validation
            └─ Parse List[HubSpotEvent]
                 └─ Route by subscriptionType
                      ├─ contact.creation
                      │    └─ fetch_contact() → HubSpot API
                      │         └─ append_contact() → Google Sheets
                      ├─ contact.propertyChange
                      │    └─ fetch_contact() → HubSpot API
                      │         └─ update_contact() → Google Sheets (upsert)
                      └─ contact.deletion
                           └─ delete_contact() → Google Sheets
```

### Module structure

```
hubspot-sheets-sync/
├── app/
│   ├── main.py       # FastAPI app, /health endpoint
│   ├── webhook.py    # POST /webhook/hubspot handler
│   ├── hubspot.py    # HMAC validation, HubSpot API client
│   ├── sheets.py     # Google Sheets CRUD via gspread
│   ├── models.py     # Pydantic models: HubSpotEvent, ContactData
│   └── settings.py   # pydantic-settings, loads from .env
├── credentials/
│   └── service_account.json   # gitignored, mounted read-only
├── scripts/
│   └── simulate.py   # Local webhook simulator with HMAC signing
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Tech Stack

- **Python 3.11** — runtime
- **FastAPI 0.111** — async webhook receiver
- **gspread 6.1.2** — Google Sheets read/write via service account
- **google-auth 2.29** — service account authentication
- **httpx 0.27** — async HubSpot API client
- **pydantic-settings 2.2** — typed settings from environment
- **Docker + Compose** — containerized deployment

---

## Google Sheets Structure

| Column       | Description                    |
| ------------ | ------------------------------ |
| `contact_id` | HubSpot contact object ID      |
| `first_name` | First name                     |
| `last_name`  | Last name                      |
| `email`      | Email address                  |
| `phone`      | Phone number                   |
| `company`    | Company name                   |
| `status`     | `active` or custom status      |
| `updated_at` | UTC ISO timestamp of last sync |

Header row is created automatically if the sheet is empty.

---

## Webhook Events

| HubSpot Event            | Sheets Action                           |
| ------------------------ | --------------------------------------- |
| `contact.creation`       | Append new row                          |
| `contact.propertyChange` | Update existing row (upsert if missing) |
| `contact.deletion`       | Delete row by `contact_id`              |

---

## Quick Start (local)

```bash
git clone https://github.com/VaalaramaDev/hubspot-sheets-sync
cd hubspot-sheets-sync

cp .env.example .env
# Fill in all values (see Environment Variables)

# Place your service account JSON
cp /path/to/downloaded-key.json credentials/service_account.json

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Check health:

```bash
curl http://localhost:8000/health
```

Simulate events:

```bash
python scripts/simulate.py --event creation
python scripts/simulate.py --event update
python scripts/simulate.py --event deletion
```

---

## Deployment on VPS

```bash
ssh user@YOUR_VPS_IP

cd ~/projects
git clone https://github.com/VaalaramaDev/hubspot-sheets-sync
cd hubspot-sheets-sync

cp .env.example .env
nano .env   # fill in all values

# Upload service account credentials
# Run this locally:
scp credentials/service_account.json user@YOUR_VPS_IP:~/projects/hubspot-sheets-sync/credentials/

docker compose up -d --build
docker compose logs -f hubspot-sync
```

Point your HubSpot webhook subscription to:

```
http://YOUR_VPS_IP:8000/webhook/hubspot
```

Update after code changes:

```bash
git pull && docker compose up -d --build
```

---

## Google Service Account Setup

1. Open [Google Cloud Console](https://console.cloud.google.com) → create or select a project
2. **APIs & Services → Library** → enable **Google Sheets API**
3. **APIs & Services → Library** → enable **Google Drive API**
4. **APIs & Services → Credentials → Create Credentials → Service Account**
   - Name: `hubspot-sheets-sync`, Role: **Editor**
5. Click the service account → **Keys → Add Key → Create new key → JSON**
6. Save the downloaded file as `credentials/service_account.json`
7. Create a new Google Sheet at [sheets.google.com](https://sheets.google.com)
8. Share the sheet with the `client_email` from `service_account.json` → role **Editor**
9. Copy the Sheet ID from the URL and set it as `GOOGLE_SHEET_ID`

---

## HubSpot Webhook Setup

1. In HubSpot → **Settings → Integrations → Private Apps** → create a private app
2. Add CRM scope: `crm.objects.contacts.read`
3. Copy the **Access Token** → set as `HUBSPOT_ACCESS_TOKEN`
4. Go to **Settings → Integrations → Webhooks**
5. Set target URL: `https://your-domain/webhook/hubspot`
6. Subscribe to:
   - `contact.creation`
   - `contact.propertyChange`
   - `contact.deletion`
7. Copy the **Client Secret** → set as `HUBSPOT_CLIENT_SECRET`

---

## Simulating Events Locally

The `scripts/simulate.py` script sends properly signed webhook payloads to your API. It reads `HUBSPOT_CLIENT_SECRET` from `.env` and computes the correct HMAC-SHA256 signature automatically.

```bash
# Single event
python scripts/simulate.py --event creation
python scripts/simulate.py --event update
python scripts/simulate.py --event deletion

# All three events in sequence
python scripts/simulate.py

# Against VPS
python scripts/simulate.py --url http://178.104.202.207:8000 --event creation
```

**Mock mode:** when `HUBSPOT_ACCESS_TOKEN` starts with `test`, the service skips the HubSpot API call and uses synthetic contact data — useful for local development without a HubSpot account.

---

## Environment Variables

| Variable                  | Required | Description                               |
| ------------------------- | -------- | ----------------------------------------- |
| `HUBSPOT_ACCESS_TOKEN`    | Yes      | HubSpot private app access token          |
| `HUBSPOT_CLIENT_SECRET`   | No       | Webhook client secret for HMAC validation |
| `GOOGLE_SHEET_ID`         | Yes      | Target Google Sheet ID (from URL)         |
| `GOOGLE_CREDENTIALS_FILE` | Yes      | Path to service account JSON file         |

---

## API Endpoints

| Method | Path               | Description                              |
| ------ | ------------------ | ---------------------------------------- |
| `POST` | `/webhook/hubspot` | Receive HubSpot contact events           |
| `GET`  | `/health`          | Healthcheck — returns `{"status": "ok"}` |
| `GET`  | `/docs`            | Swagger UI                               |

---

## Useful Commands

```bash
# Start locally
uvicorn app.main:app --reload

# Start with Docker
docker compose up -d --build

# View logs
docker compose logs -f hubspot-sync

# Stop
docker compose down

# Update
git pull && docker compose up -d --build

# Upload credentials to VPS
scp credentials/service_account.json user@VPS_IP:~/projects/hubspot-sheets-sync/credentials/
```
