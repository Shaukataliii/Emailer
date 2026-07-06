# ══════════════════════════════════════════════════════════════
# core/sheets.py — Google Sheets read/write
# ══════════════════════════════════════════════════════════════

import datetime
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

import config

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


# ── Connection ────────────────────────────────────────────────

def get_service():
    """Authenticate and return the Sheets API service."""
    creds = Credentials.from_service_account_file(config.CREDENTIALS_FILE, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds)


def get_sheet_values(service, tab_name):
    """Read all values from a tab. Returns list of rows (list of lists)."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=config.SHEET_ID, range=tab_name)
        .execute()
    )
    return result.get("values", [])


def update_cell(service, tab_name, row_index, col_index, value):
    """
    Update a single cell.
    row_index and col_index are 0-based (matching Python list indexing).
    Converts internally to A1 notation.
    """
    col_letter = chr(ord("A") + col_index)
    row_number = row_index + 1  # Sheets rows are 1-based
    cell_range = f"{tab_name}!{col_letter}{row_number}"
    body = {"values": [[value]]}
    service.spreadsheets().values().update(
        spreadsheetId=config.SHEET_ID,
        range=cell_range,
        valueInputOption="RAW",
        body=body,
    ).execute()


def update_row_after_send(service, row_index, next_stage, last_sent, next_send_date):
    """
    After a successful send, update Stage, Last Sent, and Next Send Date
    for a lead row. next_send_date can be a string date or empty string.
    """
    tab = config.LEADS_TAB
    update_cell(service, tab, row_index, config.COL_STAGE,     next_stage)
    update_cell(service, tab, row_index, config.COL_LAST_SENT, last_sent)
    update_cell(service, tab, row_index, config.COL_NEXT_SEND, next_send_date)


# ── Lead Parsing ──────────────────────────────────────────────

def parse_leads(rows):
    """
    Convert raw sheet rows into a list of lead dicts.
    Skips the header row (index 0).
    """
    leads = []
    for i, row in enumerate(rows):
        if i == 0:
            continue  # skip header

        # Pad short rows so indexing is always safe
        row = row + [""] * (config.COL_NOTES + 1 - len(row))

        lead = {
            "row_index": i,          # 0-based, used for API updates
            "name":      row[config.COL_NAME].strip(),
            "email":     row[config.COL_EMAIL].strip(),
            "company":   row[config.COL_COMPANY].strip(),
            "stage":     row[config.COL_STAGE].strip().upper(),
            "last_sent": row[config.COL_LAST_SENT].strip(),
            "next_send": row[config.COL_NEXT_SEND].strip(),
            "replied":   row[config.COL_REPLIED].strip().upper(),
            "thread_id": row[config.COL_THREAD_ID].strip(),
            "notes":     row[config.COL_NOTES].strip(),
        }

        # Skip rows with no email
        if not lead["email"]:
            continue

        leads.append(lead)

    return leads


def parse_emails_tab(rows):
    """
    Convert raw Emails tab rows into a dict keyed by (email, seq).
    Skips header row.
    Returns: { (lead_email_lower, seq_upper): {"subject": ..., "body": ...} }
    """
    email_map = {}
    for i, row in enumerate(rows):
        if i == 0:
            continue  # skip header
        if len(row) < 4:
            continue

        lead_email = row[config.ECOL_LEAD_EMAIL].strip().lower()
        seq        = row[config.ECOL_SEQ].strip().upper()
        subject    = row[config.ECOL_SUBJECT].strip()
        body       = row[config.ECOL_BODY].strip()

        # Normalize numeric seq: "1" stays "1", "R1" stays "R1"
        if seq.isdigit():
            seq = str(int(seq))

        if lead_email and seq and body:
            email_map[(lead_email, seq)] = {"subject": subject, "body": body}

    return email_map


def get_email_template(email_map, lead_email, seq):
    """
    Look up an email template for a lead and sequence number.
    seq can be int (1–5) or string ("R1", "R2").
    Returns dict with 'subject' and 'body', or None if not found.
    """
    key_email = lead_email.strip().lower()
    key_seq   = str(seq).upper() if str(seq).startswith("R") else str(seq)
    return email_map.get((key_email, key_seq))
