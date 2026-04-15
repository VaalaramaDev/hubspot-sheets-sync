# HubSpot Sheets Sync

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)
![Google%20Sheets](https://img.shields.io/badge/Google%20Sheets-gspread-34A853)
![HubSpot](https://img.shields.io/badge/HubSpot-Webhook%20Sync-ff7a59)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED)

Portfolio-ready webhook service that listens to HubSpot contact events and mirrors them into a Google Sheet using a Google service account.

## Features

- Receives HubSpot contact webhooks through FastAPI.
- Validates webhook signatures with HMAC-SHA256 when a client secret is configured.
- Fetches the latest contact data from HubSpot before writing to Google Sheets.
- Supports create, update, and delete flows for contacts.
- Runs locally with Python or in containers with Docker Compose.
- Includes a webhook simulation script for local testing.

## Architecture

```text
HubSpot Webhook
      |
      v
/webhook/hubspot  ->  signature validation
      |
      v
HubSpot API lookup  ->  normalize to ContactData
      |
      v
Google Sheets (append / update / delete)
```

## Tech Stack

- Python 3.11
- FastAPI
- gspread
- google-auth
- httpx
- Docker / Docker Compose

## Google Sheets Structure

| Column | Description |
| --- | --- |
| `contact_id` | HubSpot contact ID |
| `first_name` | Contact first name |
| `last_name` | Contact last name |
| `email` | Email address |
| `phone` | Phone number |
| `company` | Company name |
| `status` | Active or deleted state marker |
| `updated_at` | UTC timestamp of last sync |

The app ensures the header row exists automatically on startup of any Sheets operation.

## Webhook Events

| Event | Behavior |
| --- | --- |
| `contact.creation` | Fetches contact from HubSpot and appends a new row |
| `contact.propertyChange` | Fetches contact from HubSpot and updates the row, or appends if missing |
| `contact.deletion` | Deletes the matching row from the sheet if present |

## Quick Start

1. Create and activate a Python 3.11 virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy the environment template:

```bash
cp .env.example .env
```

4. Put your Google service account JSON file in `credentials/service_account.json`.
5. Fill `.env` with your HubSpot token, optional webhook secret, Google Sheet ID, and credentials path.
6. Run the API:

```bash
uvicorn app.main:app --reload
```

7. Check health:

```bash
curl http://localhost:8000/health
```

## Deployment on VPS

1. Install Docker and Docker Compose on the server.
2. Clone or copy this project to the VPS.
3. Create `.env` from `.env.example`.
4. Upload your service account JSON into `credentials/`.
5. Start the container:

```bash
docker compose up -d --build
```

6. Expose port `8000` directly or place Nginx/Caddy in front of it with HTTPS.
7. Point the HubSpot webhook subscription URL to `https://your-domain/webhook/hubspot`.

## Google Service Account Setup

1. Open Google Cloud Console and create a new project, or reuse an existing one.
2. Enable the Google Sheets API and Google Drive API for that project.
3. Create a service account under `IAM & Admin`.
4. Generate a JSON key for the service account.
5. Save the JSON file as `credentials/service_account.json`.
6. Open your target Google Sheet in the browser.
7. Share the sheet with the service account email from the JSON file.
8. Copy the spreadsheet ID from the sheet URL and place it in `GOOGLE_SHEET_ID`.

## HubSpot Webhook Setup

1. In HubSpot, create or use a private app with CRM scopes that allow reading contacts.
2. Copy the private app access token into `HUBSPOT_ACCESS_TOKEN`.
3. In HubSpot developer settings, create a webhook subscription.
4. Set the target URL to your public endpoint:

```text
https://your-domain/webhook/hubspot
```

5. Subscribe to:
   - `contact.creation`
   - `contact.propertyChange`
   - `contact.deletion`
6. If you use signature verification, set `HUBSPOT_CLIENT_SECRET` to the same secret used by HubSpot.
7. Trigger a test contact change in HubSpot and verify the row appears in Google Sheets.

## Simulating Events Locally

Use the helper script to send webhook payloads to your local API.

Run all scenarios:

```bash
python scripts/simulate.py
```

Run a single scenario:

```bash
python scripts/simulate.py --event creation
python scripts/simulate.py --event update
python scripts/simulate.py --event deletion
```

Run against a custom base URL:

```bash
python scripts/simulate.py --url http://127.0.0.1:8000 --event creation
```

## Environment Variables

| Variable | Required | Description |
| --- | --- | --- |
| `HUBSPOT_CLIENT_SECRET` | No | Shared secret for webhook signature validation |
| `HUBSPOT_ACCESS_TOKEN` | Yes | HubSpot private app access token |
| `GOOGLE_SHEET_ID` | Yes | Target Google Sheet ID |
| `GOOGLE_CREDENTIALS_FILE` | Yes | Path to Google service account JSON file |

## Useful Commands

```bash
uvicorn app.main:app --reload
python scripts/simulate.py
python scripts/simulate.py --event update
docker compose up --build
docker compose logs -f
```
