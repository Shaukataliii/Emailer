# ══════════════════════════════════════════════════════════════
# core/scheduler.py — Stage logic and send scheduling
# ══════════════════════════════════════════════════════════════

import datetime
import config


# ── Date Helpers ──────────────────────────────────────────────

def today():
    return datetime.date.today()


def parse_date(date_str):
    """Parse a date string (yyyy-mm-dd). Returns date or None."""
    if not date_str or date_str == "—":
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def format_date(date):
    return date.strftime("%Y-%m-%d")


def add_days(date, days):
    return date + datetime.timedelta(days=days)


# ── Stage Logic ───────────────────────────────────────────────

def parse_stage_number(stage):
    """
    Extract the sequence number from a stage label.
    "E1" → 1, "E3" → 3, "E0" → 0, anything else → None
    """
    stage = stage.strip().upper()
    if stage.startswith("E") and stage[1:].isdigit():
        return int(stage[1:])
    return None


def next_sequence(current_stage):
    """
    Given current stage, return the next sequence number to send.
    "E0" → 1 (send E1), "E1" → 2, ..., "E4" → 5
    Returns None if sequence is complete.
    """
    num = parse_stage_number(current_stage)
    if num is None:
        return None
    next_num = num + 1
    if next_num > 11:  # Assuming E11 is the last sequence
        return None
    return next_num


def next_send_date_after(seq_sent):
    """
    Calculate the next send date after sending a given sequence number.
    Returns a date string, or empty string if no further sends needed.
    """
    days = config.DELAY_DAYS.get(seq_sent, 0)
    if days <= 0:
        return ""
    return format_date(add_days(today(), days))


def should_send_today(lead):
    """
    Return True if this lead has an email due today or overdue.
    Checks:
      - Not DONE or MANUAL
      - Has a valid Next Send Date
      - Next Send Date <= today
    """
    stage = lead["stage"]

    if stage in (config.STAGE_DONE, config.STAGE_MANUAL):
        return False

    # Must have a next sequence to send
    if next_sequence(stage) is None:
        return False

    next_send = parse_date(lead["next_send"])
    if next_send is None:
        return False

    return next_send <= today()


def is_manually_replied(lead):
    """Check if you've manually marked this lead as replied."""
    return lead["replied"].upper() == "YES"


# ── Queue Builder ─────────────────────────────────────────────

def build_send_queue(leads):
    """
    Given all leads, return a list of leads that need an email today.
    Each item in the list also gets a 'send_seq' key added.
    Sorted by Next Send Date ascending (oldest first).
    """
    queue = []

    for lead in leads:
        stage = lead["stage"]

        # Skip terminal stages
        if stage in (config.STAGE_DONE, config.STAGE_MANUAL):
            continue

        # If marked as replied but still in E-stage, flag for manual
        if is_manually_replied(lead) and parse_stage_number(stage) is not None:
            lead["_needs_manual_flag"] = True
            queue.append(lead)
            continue

        if not should_send_today(lead):
            continue

        seq = next_sequence(stage)
        if seq is None:
            continue

        lead["send_seq"] = seq
        queue.append(lead)

    # Sort: overdue first, then by name
    queue.sort(key=lambda l: (
        parse_date(l.get("next_send", "")) or datetime.date.max,
        l["name"]
    ))

    return queue


# ── Post-Send State ───────────────────────────────────────────

def compute_post_send_state(seq_sent):
    """
    After successfully sending sequence number `seq_sent`,
    return the new stage label and next send date string.
    """
    new_stage     = f"E{seq_sent}"
    next_send     = next_send_date_after(seq_sent)

    # If this was E5 (last follow-up) and no reply, mark done on next run
    if seq_sent == 5:
        next_send = ""

    return new_stage, next_send
