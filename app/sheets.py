import logging
from datetime import datetime, timezone

import gspread
from gspread.exceptions import WorksheetNotFound
from gspread.utils import rowcol_to_a1

from app.models import ContactData
from app.settings import get_settings

logger = logging.getLogger(__name__)

HEADER_ROW = [
    "contact_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "company",
    "status",
    "updated_at",
]


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _contact_row(contact: ContactData) -> list[str]:
    return [
        str(contact.contact_id),
        contact.first_name,
        contact.last_name,
        contact.email,
        contact.phone,
        contact.company,
        contact.status,
        _timestamp(),
    ]


def get_sheet() -> gspread.Worksheet:
    settings = get_settings()
    client = gspread.service_account(filename=settings.google_credentials_file)
    spreadsheet = client.open_by_key(settings.google_sheet_id)

    try:
        sheet = spreadsheet.get_worksheet(0)
    except WorksheetNotFound as exc:
        raise RuntimeError("No worksheet found in the target Google Sheet") from exc

    values = sheet.row_values(1)
    if values != HEADER_ROW:
        sheet.update("A1:H1", [HEADER_ROW])

    return sheet


def find_row(sheet: gspread.Worksheet, contact_id: int) -> int | None:
    matches = sheet.findall(str(contact_id), in_column=1)
    for cell in matches:
        if cell.value == str(contact_id):
            return cell.row
    return None


def append_contact(contact: ContactData) -> None:
    sheet = get_sheet()
    sheet.append_row(_contact_row(contact), value_input_option="USER_ENTERED")


def update_contact(contact: ContactData) -> None:
    sheet = get_sheet()
    row_num = find_row(sheet, contact.contact_id)

    if row_num is None:
        append_contact(contact)
        return

    start = rowcol_to_a1(row_num, 1)
    end = rowcol_to_a1(row_num, len(HEADER_ROW))
    sheet.update(f"{start}:{end}", [_contact_row(contact)])


def delete_contact(contact_id: int) -> None:
    sheet = get_sheet()
    row_num = find_row(sheet, contact_id)

    if row_num is None:
        logger.warning("Contact %s not found in sheet during delete", contact_id)
        return

    sheet.delete_rows(row_num)
