# ══════════════════════════════════════════════════════════════
# config.py — All settings in one place
# Edit this file only. No other file needs to change for config.
# ══════════════════════════════════════════════════════════════

# ── Google Sheet ──────────────────────────────────────────────
SHEET_ID            = "1g1c3CqlPCvrwuv8ZgzZLorr4BcfA_UInQmYHWRQYqDI"
LEADS_TAB           = "Leads"
EMAILS_TAB          = "Emails"

# ── Google API Credentials ────────────────────────────────────
CREDENTIALS_FILE    = "credentials/service_account.json"

# ── Chrome Profile ────────────────────────────────────────────
CHROME_USER_DATA    = r"C:\Users\Shaukat Ali\AppData\Local\Google\Chrome\User Data"
CHROME_PROFILE_NAME = "Profile 5"

# ── Outreach Timing ───────────────────────────────────────────
DELAY_DAYS = {
    1: 2,   # Wait 2 days after E1 before sending E2
    2: 3,   # Wait 3 days after E2 before sending E3
    3: 3,   # Wait 3 days after E3 before sending E4
    4: 5,   # Wait 5 days after E4 before sending E5
    5: 0,   # E5 is the last — no follow-up after this
}

# ── Sending Behaviour ─────────────────────────────────────────
SEND_DELAY_SECONDS  = 5
GMAIL_LOAD_TIMEOUT  = 15

# ── Leads Tab Column Positions (0-based) ──────────────────────
# Current sheet structure:
# A=Name, B=Email, C=Company, D=Stage, E=Next Send Date,
# F=Subject used, G=Reply sentiment,
# H=E1 Sent At, I=E1 Opened, J=E1 Replied,
# K=E2 Sent At, L=E2 Opened, M=E2 Replied,
# N=E3 Sent At, O=E3 Opened, P=E3 Replied,
# Q=E4 Sent At, R=E4 Opened, S=E4 Replied,
# T=E5 Sent At, U=E5 Opened, V=E5 Replied

COL_NAME            = 0   # A
COL_EMAIL           = 1   # B
COL_COMPANY         = 2   # C
COL_STAGE           = 3   # D
COL_NEXT_SEND       = 4   # E
COL_SUBJECT_USED    = 5   # F
COL_REPLY_SENTIMENT = 6   # G

# Per-phase columns: 3 columns per phase starting at H (index 7)
# E1=7,8,9 | E2=10,11,12 | E3=13,14,15 | E4=16,17,18 | E5=19,20,21
def phase_col(seq_num, offset):
    """
    Get column index for a phase column.
    seq_num: 1–5
    offset: 0=Sent At, 1=Opened, 2=Replied
    """
    return 7 + (seq_num - 1) * 3 + offset

# ── Emails Tab Column Positions (0-based) ─────────────────────
ECOL_LEAD_EMAIL     = 0   # A
ECOL_SEQ            = 1   # B
ECOL_SUBJECT        = 2   # C
ECOL_BODY           = 3   # D

# ── Stage Labels ──────────────────────────────────────────────
STAGE_DONE          = "DONE"
STAGE_MANUAL        = "MANUAL"
