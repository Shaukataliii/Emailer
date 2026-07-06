#!/usr/bin/env python3
# ══════════════════════════════════════════════════════════════
# main.py — Gmail Outreach Tool
# ══════════════════════════════════════════════════════════════
#
# Usage:
#   python main.py              → send today's emails
#   python main.py --dry-run    → preview without sending
#
# ══════════════════════════════════════════════════════════════

import sys
import datetime

import config
from core.sheets    import (get_service, get_sheet_values, parse_leads,
                             parse_emails_tab, get_email_template,
                             update_row_after_send, update_cell)
from core.scheduler import (build_send_queue, compute_post_send_state,
                             format_date, today)
from core.sender    import GmailSession


# ── Helpers ───────────────────────────────────────────────────

def print_banner():
    print("""
╔══════════════════════════════════════════════════════╗
║         Gmail Outreach Tool                          ║
║         Streak-compatible · Sheets CRM               ║
╚══════════════════════════════════════════════════════╝
""")


def print_lead_summary(lead, seq, template, dry_run):
    tag = "  [DRY RUN]" if dry_run else ""
    print(f"{'─' * 58}")
    print(f"  {tag} {lead['name']} <{lead['email']}>")
    print(f"  Stage: {lead['stage']} → E{seq}")
    print(f"  Subject: {template['subject']}")
    print(f"  Body preview: {template['body'][:80].strip()}…")
    print()


def print_queue_preview(queue, email_map):
    """Print a full dry-run preview of what would be sent."""
    print(f"  {'─'*54}")
    print(f"  {'NAME':<25} {'EMAIL':<30} {'SEQ'}")
    print(f"  {'─'*54}")

    for lead in queue:
        if lead.get("_needs_manual_flag"):
            print(f"  {'⚠ MANUAL':<25} {lead['email']:<30} replied — needs your attention")
            continue
        seq      = lead.get("send_seq")
        template = get_email_template(email_map, lead["email"], seq)
        status   = f"E{seq}" if template else f"E{seq} ← NO TEMPLATE FOUND"
        print(f"  {lead['name']:<25} {lead['email']:<30} {status}")

    print(f"  {'─'*54}\n")


# ── Manual Flag Handler ───────────────────────────────────────

def handle_manual_flags(service, queue):
    """
    For leads marked as replied but still in E-stage,
    update their stage to MANUAL in the sheet.
    """
    for lead in queue:
        if not lead.get("_needs_manual_flag"):
            continue
        print(f"  🔔 {lead['name']} replied — marking as MANUAL")
        update_cell(
            service,
            config.LEADS_TAB,
            lead["row_index"],
            config.COL_STAGE,
            config.STAGE_MANUAL
        )


# ── Done Handler ──────────────────────────────────────────────

def handle_sequence_complete(service, lead):
    """Mark a lead as DONE when E5 has been sent and no more follow-ups."""
    update_cell(
        service,
        config.LEADS_TAB,
        lead["row_index"],
        config.COL_STAGE,
        config.STAGE_DONE
    )
    update_cell(
        service,
        config.LEADS_TAB,
        lead["row_index"],
        config.COL_NEXT_SEND,
        "—"
    )


# ── Main Run ──────────────────────────────────────────────────

def run(dry_run=False):
    print_banner()

    mode = "DRY RUN — no emails will be sent" if dry_run else "LIVE — emails will be sent"
    print(f"  Mode   : {mode}")
    print(f"  Date   : {today().strftime('%A, %d %B %Y')}")
    print(f"  Sheet  : {config.SHEET_ID}\n")

    # ── Load sheet data ───────────────────────────────────────
    print("  Loading sheet data…")
    try:
        service    = get_service()
        leads_rows = get_sheet_values(service, config.LEADS_TAB)
        emails_rows = get_sheet_values(service, config.EMAILS_TAB)
    except Exception as e:
        print(f"\n  ✖  Could not connect to Google Sheets: {e}")
        print("     Check your SHEET_ID and credentials file.")
        sys.exit(1)

    leads     = parse_leads(leads_rows)
    email_map = parse_emails_tab(emails_rows)

    print(f"  Leads loaded  : {len(leads)}")
    print(f"  Templates     : {len(email_map)}")

    # ── Build send queue ──────────────────────────────────────
    queue = build_send_queue(leads)

    sendable = [l for l in queue if not l.get("_needs_manual_flag")]
    manual   = [l for l in queue if l.get("_needs_manual_flag")]

    print(f"  Due today     : {len(sendable)}")
    print(f"  Manual alerts : {len(manual)}\n")

    if not queue:
        print("  ✅ Nothing to send today. Check back tomorrow.\n")
        return

    # ── Handle manual flags ───────────────────────────────────
    if manual:
        print("  ── Manual Attention Needed ──────────────────────────")
        if not dry_run:
            handle_manual_flags(service, queue)
        for lead in manual:
            print(f"  🔔 {lead['name']} <{lead['email']}> — replied, needs your response")
        print()

    if not sendable:
        print("  ✅ No emails to send today.\n")
        return

    # ── Dry run preview ───────────────────────────────────────
    if dry_run:
        print("  ── Emails that WOULD be sent ────────────────────────")
        print_queue_preview(sendable, email_map)

        print("  ── Full preview ─────────────────────────────────────")
        for lead in sendable:
            seq      = lead.get("send_seq")
            template = get_email_template(email_map, lead["email"], seq)
            if not template:
                print(f"  ⚠  No template for {lead['name']} E{seq} — skipping")
                continue
            print_lead_summary(lead, seq, template, dry_run=True)
            print(f"  BODY:\n")
            for line in template["body"].split("\n"):
                print(f"    {line}")
            print()
        return

    # ── Live send ─────────────────────────────────────────────
    print("  ── Sending ──────────────────────────────────────────")

    sent_count   = 0
    failed_count = 0
    skipped      = []

    with GmailSession() as session:
        for lead in sendable:
            seq      = lead.get("send_seq")
            template = get_email_template(email_map, lead["email"], seq)

            if not template:
                print(f"  ⚠  No template found for {lead['name']} E{seq} — skipping")
                skipped.append(lead["name"])
                continue

            print_lead_summary(lead, seq, template, dry_run=False)

            result = session.send(
                to_email = lead["email"],
                subject  = template["subject"],
                body     = template["body"],
            )

            if result.success:
                # Compute new state
                new_stage, next_send = compute_post_send_state(seq)
                last_sent = format_date(today())

                # Update sheet
                update_row_after_send(
                    service,
                    lead["row_index"],
                    new_stage,
                    last_sent,
                    next_send if next_send else "—"
                )

                # If E5 was just sent, mark DONE
                if seq == 5:
                    handle_sequence_complete(service, lead)
                    print(f"  ✔  {lead['name']} — E{seq} sent. Sequence complete → DONE")
                else:
                    print(f"  ✔  {lead['name']} — E{seq} sent. Next: {next_send}")

                sent_count += 1

            else:
                print(f"  ✖  {lead['name']} — send failed: {result.error}")
                failed_count += 1

    # ── Summary ───────────────────────────────────────────────
    print(f"\n{'═' * 58}")
    print(f"  Run complete")
    print(f"  Sent    : {sent_count}")
    if failed_count:
        print(f"  Failed  : {failed_count}")
    if skipped:
        print(f"  Skipped : {', '.join(skipped)} (no template found)")
    print(f"{'═' * 58}\n")


# ── Entry Point ───────────────────────────────────────────────

if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    run(dry_run=dry_run)
