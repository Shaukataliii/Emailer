# ══════════════════════════════════════════════════════════════
# config.py — All settings in one place
# Edit this file only. No other file needs to change for config.
# ══════════════════════════════════════════════════════════════

# ── Google Sheet ──────────────────────────────────────────────
# The ID is in your sheet URL:
# https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit
SHEET_ID            = ""
LEADS_TAB           = "Leads"
EMAILS_TAB          = "Emails"

# ── Google API Credentials ────────────────────────────────────
CREDENTIALS_FILE    = "credentials/service_account.json"

# ── Chrome Profile ────────────────────────────────────────────
# Found via chrome://version → Profile Path
CHROME_USER_DATA    = r"C:\Users\Shaukat Ali\AppData\Local\Google\Chrome\User Data"
CHROME_PROFILE_NAME = "Profile 5"

# ── Outreach Timing ───────────────────────────────────────────
# Days to wait before sending the next follow-up
# Key = sequence number just sent, Value = days until next
DELAY_DAYS = {
    1: 2,   # Wait 2 days after E1 before sending E2
    2: 3,   # Wait 3 days after E2 before sending E3
    3: 3,   # Wait 3 days after E3 before sending E4
    4: 5,   # Wait 5 days after E4 before sending E5
    5: 0,   # E5 
}

# ── Sending Behaviour ─────────────────────────────────────────
# Seconds to wait between sending each email (stay natural)
SEND_DELAY_SECONDS  = 5

# Seconds to wait for Gmail UI elements to load
GMAIL_LOAD_TIMEOUT  = 15

# ── Leads Tab Column Positions (0-based) ──────────────────────
# If you add/remove columns in the sheet, update these numbers.
COL_NAME            = 0   # A
COL_EMAIL           = 1   # B
COL_COMPANY         = 2   # C
COL_STAGE           = 3   # D
COL_LAST_SENT       = 4   # E
COL_NEXT_SEND       = 5   # F
COL_REPLIED         = 6   # G
COL_THREAD_ID       = 7   # H
COL_NOTES           = 8   # I

# ── Emails Tab Column Positions (0-based) ─────────────────────
ECOL_LEAD_EMAIL     = 0   # A
ECOL_SEQ            = 1   # B
ECOL_SUBJECT        = 2   # C
ECOL_BODY           = 3   # D

# ── Stage Labels ──────────────────────────────────────────────
STAGE_DONE          = "DONE"
STAGE_MANUAL        = "MANUAL"
