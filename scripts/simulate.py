import argparse
import hashlib
import hmac
import json
import os
import time

import httpx
from dotenv import load_dotenv


def build_payload(kind: str) -> list[dict]:
    timestamp = int(time.time() * 1000)
    base_event = {
        "eventId": timestamp,
        "subscriptionId": 123456,
        "portalId": 654321,
        "occurredAt": timestamp,
        "objectId": 1001,
    }

    scenarios = {
        "creation": {
            **base_event,
            "subscriptionType": "contact.creation",
            "propertyName": None,
            "propertyValue": None,
        },
        "update": {
            **base_event,
            "subscriptionType": "contact.propertyChange",
            "propertyName": "email",
            "propertyValue": "john.doe@example.com",
        },
        "deletion": {
            **base_event,
            "subscriptionType": "contact.deletion",
            "propertyName": None,
            "propertyValue": None,
        },
    }
    return [scenarios[kind]]


def send_event(base_url: str, event_type: str) -> None:
    url = f"{base_url.rstrip('/')}/webhook/hubspot"
    payload = build_payload(event_type)
    load_dotenv()
    secret = os.getenv("HUBSPOT_CLIENT_SECRET", "")
    body_bytes = json.dumps(payload, separators=(",", ":")).encode()

    if secret:
        sig = hmac.new(secret.encode(), body_bytes, hashlib.sha256).hexdigest()
        headers = {"X-HubSpot-Signature": sig, "Content-Type": "application/json"}
    else:
        headers = {"Content-Type": "application/json"}

    response = httpx.post(url, content=body_bytes, headers=headers, timeout=15.0)
    print(f"[{event_type}] status={response.status_code}")
    try:
        print(json.dumps(response.json(), indent=2))
    except json.JSONDecodeError:
        print(response.text)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate HubSpot webhook events.")
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="Base URL of the running API.",
    )
    parser.add_argument(
        "--event",
        choices=["creation", "update", "deletion"],
        help="Run only one event scenario.",
    )
    args = parser.parse_args()

    events = [args.event] if args.event else ["creation", "update", "deletion"]
    for event_type in events:
        send_event(args.url, event_type)


if __name__ == "__main__":
    main()
