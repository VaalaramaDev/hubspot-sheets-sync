from pydantic import BaseModel


class HubSpotEvent(BaseModel):
    eventId: int
    subscriptionId: int
    portalId: int
    occurredAt: int
    subscriptionType: str
    objectId: int
    propertyName: str | None = None
    propertyValue: str | None = None


class ContactData(BaseModel):
    contact_id: int
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    phone: str = ""
    company: str = ""
    status: str = "active"
