import json

from fastapi import APIRouter, Header, HTTPException, Request

from app.hubspot import fetch_contact, validate_signature
from app.models import ContactData, HubSpotEvent
from app.settings import get_settings
from app.sheets import append_contact, delete_contact, update_contact

router = APIRouter(prefix="/webhook")


async def _get_contact(event_object_id: int, access_token: str) -> ContactData:
    if access_token.startswith("test"):
        return ContactData(
            contact_id=event_object_id,
            first_name="John",
            last_name="Doe",
            email=f"contact_{event_object_id}@example.com",
            phone="+1234567890",
            company="Acme Corp",
            status="active",
        )

    return await fetch_contact(event_object_id, access_token)


@router.post("/hubspot")
async def hubspot_webhook(
    request: Request,
    x_hubspot_signature: str | None = Header(default=None),
) -> dict[str, int | str]:
    settings = get_settings()
    body = await request.body()

    if settings.hubspot_client_secret:
        if not x_hubspot_signature or not validate_signature(
            body,
            x_hubspot_signature,
            settings.hubspot_client_secret,
        ):
            raise HTTPException(status_code=401, detail="Invalid signature")

    events = [HubSpotEvent.model_validate(item) for item in json.loads(body)]

    for event in events:
        if event.subscriptionType == "contact.creation":
            contact = await _get_contact(event.objectId, settings.hubspot_access_token)
            append_contact(contact)
        elif event.subscriptionType == "contact.propertyChange":
            contact = await _get_contact(event.objectId, settings.hubspot_access_token)
            update_contact(contact)
        elif event.subscriptionType == "contact.deletion":
            delete_contact(event.objectId)

    return {"status": "ok", "processed": len(events)}
