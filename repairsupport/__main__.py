"""python -m repairsupport triage "message" | imei 356938035643809 | check ticket.json | summary messages.csv"""
import argparse
import csv
import json
import os
import sys

from . import imei, ticketcheck, triage


def main(argv=None):
    p = argparse.ArgumentParser(prog="repairsupport", description="Support tools for a repair shop management platform.")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("triage", help="sort a support message and draft the reply")
    t.add_argument("message")
    t.add_argument("--shop", default="")
    i = sub.add_parser("imei", help="explain why an IMEI check fails")
    i.add_argument("number")
    c = sub.add_parser("check", help="check an AI-drafted repair ticket (JSON file)")
    c.add_argument("file")
    s = sub.add_parser("summary", help="summarise a CSV of support messages (column: message)")
    s.add_argument("file")
    a = p.parse_args(argv)

    if a.cmd == "triage":
        r = triage.triage(a.message)
        print(f"{r['label']}  [{r['priority']}]")
        print(f"Article: {r['article'] or '-'}\n")
        print("Reply:\n" + r["reply"] + "\n")
        print(triage.escalation_note(a.message, r, a.shop))
        return 0
    if a.cmd == "imei":
        ok, cleaned, msg = imei.check(a.number)
        print(("OK  " if ok else "FIX ") + msg)
        return 0 if ok else 1
    if a.cmd in ("check", "summary") and not os.path.isfile(a.file):
        print(f"File not found: {a.file}", file=sys.stderr)
        return 2
    if a.cmd == "check":
        with open(a.file) as f:
            issues = ticketcheck.check(json.load(f))
        print("Ready to save." if not issues else "Check before saving:\n- " + "\n- ".join(issues))
        return 0 if not issues else 1
    with open(a.file, newline="", encoding="utf-8-sig") as f:
        msgs = [row["message"] for row in csv.DictReader(f) if row.get("message", "").strip()]
    print(triage.summarize(msgs), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
