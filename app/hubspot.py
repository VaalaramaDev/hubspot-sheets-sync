import hashlib
import hmac

import httpx
from fastapi import HTTPException

from app.models import ContactData


def validate_signature(request_body: bytes, signature: str, client_secret: str) -> bool:
    digest = hmac.new(
        client_secret.encode("utf-8"),
        request_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(digest, signature)


async def fetch_contact(contact_id: int, access_token: str) -> ContactData:
    url = f"https://api.hubapi.com/crm/v3/objects/contacts/{contact_id}"
    params = {"properties": "firstname,lastname,email,phone,company"}
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(url, params=params, headers=headers)

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Contact not found")

    response.raise_for_status()
    payload = response.json()
    properties = payload.get("properties", {})

    return ContactData(
        contact_id=contact_id,
        first_name=properties.get("firstname") or "",
        last_name=properties.get("lastname") or "",
        email=properties.get("email") or "",
        phone=properties.get("phone") or "",
        company=properties.get("company") or "",
    )
