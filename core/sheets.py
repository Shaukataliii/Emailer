# ══════════════════════════════════════════════════════════════
# core/sheets.py — Google Sheets read/write
# ══════════════════════════════════════════════════════════════

import datetime
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

import config

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Total columns in the Leads tab (used for row padding)
LEADS_ROW_WIDTH = 22  # A through V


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
    row_index and col_index are 0-based.
    """
    col_letter = chr(ord("A") + col_index)
    row_number = row_index + 1
    cell_range = f"{tab_name}!{col_letter}{row_number}"
    service.spreadsheets().values().update(
        spreadsheetId=config.SHEET_ID,
        range=cell_range,
        valueInputOption="RAW",
        body={"values": [[value]]},
    ).execute()


def update_row_after_send(service, row_index, seq_sent, next_stage, next_send_date, subject):
    """
    After a successful send, update:
    - Stage
    - Next Send Date
    - Subject used (on first send only)
    - E{seq} Sent At (timestamp)
    """
    tab  = config.LEADS_TAB
    now  = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    update_cell(service, tab, row_index, config.COL_STAGE,     next_stage)
    update_cell(service, tab, row_index, config.COL_NEXT_SEND, next_send_date if next_send_date else "—")

    # Write subject used on E1 send only
    if seq_sent == 1:
        update_cell(service, tab, row_index, config.COL_SUBJECT_USED, subject)

    # Write Sent At for this phase
    sent_at_col = config.phase_col(seq_sent, 0)
    update_cell(service, tab, row_index, sent_at_col, now)


# ── Lead Parsing ──────────────────────────────────────────────

def parse_leads(rows):
    """
    Convert raw sheet rows into a list of lead dicts.
    Skips the header row (index 0).
    """
    leads = []
    for i, row in enumerate(rows):
        if i == 0:
            continue

        # Pad row so indexing is always safe
        row = row + [""] * (LEADS_ROW_WIDTH - len(row))

        stage = row[config.COL_STAGE].strip().upper()

        # Build per-phase tracking from sheet
        phases = {}
        for seq in range(1, 6):
            phases[seq] = {
                "sent_at": row[config.phase_col(seq, 0)].strip(),
                "opened":  row[config.phase_col(seq, 1)].strip().upper(),
                "replied": row[config.phase_col(seq, 2)].strip().upper(),
            }

        # Determine replied from any phase having replied=Y
        any_replied = any(p["replied"] == "Y" for p in phases.values())

        lead = {
            "row_index":       i,
            "name":            row[config.COL_NAME].strip(),
            "email":           row[config.COL_EMAIL].strip(),
            "company":         row[config.COL_COMPANY].strip(),
            "stage":           stage,
            "next_send":       row[config.COL_NEXT_SEND].strip(),
            "subject_used":    row[config.COL_SUBJECT_USED].strip(),
            "reply_sentiment": row[config.COL_REPLY_SENTIMENT].strip(),
            "replied":         "YES" if any_replied else "NO",
            "phases":          phases,
        }

        if not lead["email"]:
            continue

        leads.append(lead)

    return leads


def parse_emails_tab(rows):
    """
    Convert raw Emails tab rows into a dict keyed by (email, seq).
    Skips header row.
    """
    email_map = {}
    for i, row in enumerate(rows):
        if i == 0:
            continue
        if len(row) < 4:
            continue

        lead_email = row[config.ECOL_LEAD_EMAIL].strip().lower()
        seq        = row[config.ECOL_SEQ].strip().upper()
        subject    = row[config.ECOL_SUBJECT].strip()
        body       = row[config.ECOL_BODY].strip()

        if seq.isdigit():
            seq = str(int(seq))

        if lead_email and seq and body:
            email_map[(lead_email, seq)] = {"subject": subject, "body": body}

    return email_map


def get_email_template(email_map, lead_email, seq):
    """
    Look up an email template for a lead and sequence number.
    Returns dict with 'subject' and 'body', or None if not found.
    """
    key_email = lead_email.strip().lower()
    key_seq   = str(seq).upper() if str(seq).startswith("R") else str(seq)
    return email_map.get((key_email, key_seq))
