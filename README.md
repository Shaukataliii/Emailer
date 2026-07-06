# Gmail Outreach Tool

Automated coach outreach via Gmail web UI — Streak-compatible, Google Sheets CRM.

Sends personalized emails through your actual Gmail browser session so Streak's open tracking works. No SMTP, no API sending.

---

## How It Works

1. Reads your leads and email templates from Google Sheets
2. Checks who is due for an email today
3. Opens Chrome with your Gmail profile (Streak extension already active)
4. Composes and sends each email through the Gmail web UI
5. Updates the sheet with new stage and next send date

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set up Google Sheets API

You need a service account so the script can read/write your sheet.

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project (or use existing)
3. Enable **Google Sheets API**: APIs & Services → Enable APIs → search "Sheets"
4. Create a service account: APIs & Services → Credentials → Create Credentials → Service Account
5. Give it any name, click Done
6. Click the service account → Keys tab → Add Key → JSON
7. Download the JSON file → save it as `credentials/service_account.json`
8. Copy the service account email (looks like `name@project.iam.gserviceaccount.com`)
9. Open your Google Sheet → Share → paste that email → give **Editor** access

### 3. Configure the tool

Open `config.py` and fill in:

```python
SHEET_ID         = "your-sheet-id-here"   # from your sheet URL
CHROME_USER_DATA = r"C:\Users\YourName\AppData\Local\Google\Chrome\User Data"
CHROME_PROFILE_NAME = "Profile 5"         # from chrome://version
```

### 4. ChromeDriver

The tool uses `chromedriver-autoinstaller` which automatically downloads
the right ChromeDriver for your Chrome version. No manual setup needed.

---

### 5. Setup

Run the main.py file which will open up a new chrome window, and take you to gmail. Log in there using the profile you want to send the email. Install streak chrome extension and log into that. Then, enable streak email tracking by composing a new email. After this, let the script know and this will save your chrome profile and reuse for later runs.

---


## Usage

```bash
# Preview what would be sent today (no emails sent)
python main.py --dry-run

# Send today's emails
python main.py
```

---

## Google Sheet Structure

### Leads Tab

| A: Name | B: Email | C: Company | D: Stage | E: Last Sent | F: Next Send Date | G: Replied | H: Thread ID | I: Notes |
|---------|----------|------------|----------|--------------|-------------------|------------|--------------|----------|
| Adam Smith | adam@x.com | | E0 | | 2026-06-18 | NO | | Met on LinkedIn |

**Stage values:**
- `E0` — new lead, E1 will be sent on Next Send Date
- `E1`–`E5` — email sent, waiting for next
- `MANUAL` — replied, needs your personal response
- `DONE` — full sequence complete, no reply

**Replied column:** You update this manually to `YES` when someone replies. The tool will then mark them as `MANUAL` on the next run.

### Emails Tab

| A: Lead Email | B: Sequence # | C: Subject | D: Body |
|---------------|---------------|------------|---------|
| adam@x.com | 1 | A question about your approach | Hi Adam,\n\n... |
| adam@x.com | 2 | A question about your approach | Hi Adam,\n\n... |
| adam@x.com | R1 | A question about your approach | Hi Adam,\n\n... |

Sequence numbers: `1`, `2`, `3`, `4`, `5`, `R1`, `R2`

---

## Timing Config

In `config.py`:

```python
DELAY_DAYS = {
    1: 2,   # 2 days after E1 → send E2
    2: 3,   # 3 days after E2 → send E3
    3: 3,   # 3 days after E3 → send E4
    4: 5,   # 5 days after E4 → send E5
    5: 0,   # E5 is final
}
```

---

## Project Structure

```
gmail-outreach/
├── main.py              # Entry point
├── config.py            # All settings
├── requirements.txt
├── README.md
├── .gitignore
├── core/
│   ├── sheets.py        # Google Sheets read/write
│   ├── scheduler.py     # Stage logic, queue builder
│   └── sender.py        # Selenium Gmail sender
└── credentials/
    └── service_account.json   # Never commit this
```

---

## Notes

- Chrome must not be open when you run the tool — Selenium opens its own instance
- Streak tracking works automatically since emails go through the Gmail web UI
- The tool sends each follow-up as a **new email** (not threaded) so Streak can track each one independently
- If a send fails mid-run, the sheet is not updated for that lead — it will retry on the next run
