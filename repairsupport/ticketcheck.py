"""Check an AI-drafted repair ticket before it is saved.

The platform's AI turns a description like "Rahim's iPhone 12 screen cracked,
needs it Friday" into fields. This catches the drafts a person should look at
again: missing contact details, a due date in the past, an unknown priority.
"""
import re
from datetime import date

PRIORITIES = {"low", "normal", "high", "urgent"}
PHONE = re.compile(r"^\+?[0-9][0-9\s\-()]{6,18}$")


def check(ticket, today=None):
    today = today or date.today()
    issues = []
    customer = ticket.get("customer") or {}
    if not str(customer.get("name", "")).strip():
        issues.append("Customer name is missing.")
    phone = str(customer.get("phone", "")).strip()
    email = str(customer.get("email", "")).strip()
    if not phone and not email:
        issues.append("No phone or email, so the shop can't tell the customer when the repair is ready.")
    elif phone and not PHONE.match(phone):
        issues.append(f"Phone number {phone!r} doesn't look valid.")
    if not str(ticket.get("device", "")).strip():
        issues.append("Device is missing (for example, iPhone 12 or Dell Latitude 5420).")
    if len(str(ticket.get("problem", "")).strip()) < 5:
        issues.append("Problem description is empty or too short.")
    pr = str(ticket.get("priority", "")).lower()
    if pr not in PRIORITIES:
        issues.append(f"Priority {ticket.get('priority')!r} is not one of: low, normal, high, urgent.")
    due = ticket.get("due_date")
    if due:
        try:
            d = date.fromisoformat(str(due)[:10])
            if d < today:
                issues.append(f"Due date {d} is in the past. The AI may have read 'Friday' as last Friday.")
        except ValueError:
            issues.append(f"Due date {due!r} is not a valid date.")
    return issues
