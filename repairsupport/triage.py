"""Sort a support message from a repair shop and draft the first reply.

Each category has the words shop owners actually use, a priority, the help
article to send, a plain reply, and the facts an engineer needs if it has to
be escalated. Priority is about the shop's day: a shop that can't take
bookings or payments loses money every hour, so that comes first.
"""
import re

from . import imei as imei_mod

CATEGORIES = [
    {
        "id": "login_access",
        "label": "Login or staff access",
        "words": ["login", "log in", "password", "locked out", "can't sign in", "cannot sign in", "otp", "2fa",
                  "permission", "role", "staff can't see", "access denied", "technician can't"],
        "priority": "high",
        "article": "Sign-in problems and staff roles",
        "reply": ("Sorry you're locked out. First, use 'Forgot password' on the sign-in page and check spam for the email. "
                  "If a staff member can sign in but can't see a page, the owner can check their role under staff settings; "
                  "each role only sees the pages it is allowed."),
        "need": ["account email", "which user is affected", "the exact error message", "screenshot"],
    },
    {
        "id": "booking_page",
        "label": "Online booking page",
        "words": ["booking page", "online booking", "book online", "appointment", "customers can't book",
                  "booking link", "slots", "calendar"],
        "priority": "urgent",
        "article": "When customers can't book online",
        "reply": ("Thanks for flagging this, we know bookings are money. Please check that opening hours and at least one "
                  "bookable service are set, and that the booking page is switched on. Then open the link in a private "
                  "window. If customers still can't book, send us the link and what they see, and we'll look right away."),
        "need": ["booking page link", "what the customer sees", "since when", "browser or phone used"],
    },
    {
        "id": "imei_check",
        "label": "IMEI check for used devices",
        "words": ["imei", "blacklist", "blacklisted", "device check", "buy used", "trade in", "trade-in", "stolen"],
        "priority": "normal",
        "article": "Why an IMEI check fails",
        "reply": ("Most IMEI checks fail because of a typing problem. An IMEI has 15 digits; dial *#06# on the phone to see it "
                  "and compare it digit by digit."),
        "need": ["the IMEI as entered", "device model", "the result or error shown", "time of the check"],
    },
    {
        "id": "ai_ticket",
        "label": "AI ticket draft filled something wrong",
        "words": ["ai ticket", "ai filled", "voice ticket", "wrong customer", "wrong device", "wrong date",
                  "ai put", "ai got", "auto fill", "autofill", "draft ticket"],
        "priority": "normal",
        "article": "Checking an AI-drafted ticket before saving",
        "reply": ("The AI fills the ticket as a draft so you can check it before saving. Any field can be corrected before "
                  "you press save. Saying the day as a date, like 'the 12th', helps it get due dates right."),
        "need": ["the words or recording used", "what the AI filled", "what it should have been"],
    },
    {
        "id": "billing_plan",
        "label": "Plan, trial or billing",
        "words": ["billing", "invoice for my plan", "subscription", "charged", "charge", "refund", "trial", "upgrade",
                  "downgrade", "free plan", "payment failed", "card declined", "cancel my"],
        "priority": "high",
        "article": "Plans, trials and billing",
        "reply": ("Happy to help with your plan. Please tell us the account email and what you expected to happen. Billing "
                  "questions go to our billing team, and we'll confirm the outcome with you in writing."),
        "need": ["account email", "plan name", "date and amount of the charge"],
    },
    {
        "id": "payments_pos",
        "label": "Taking payments or printing invoices",
        "words": ["can't take payment", "cannot take payment", "checkout", "receipt", "print invoice", "printer",
                  "pos", "point of sale", "invoice not", "payment not recorded"],
        "priority": "urgent",
        "article": "Payment, invoice and receipt problems",
        "reply": ("Sorry, that blocks your counter, so we're treating it as urgent. While we look, you can still record the "
                  "payment manually and print the invoice later. Please send a screenshot of the error."),
        "need": ["ticket or invoice number", "payment method", "screenshot of the error", "printer model if printing"],
    },
    {
        "id": "payroll_hr",
        "label": "HR and payroll",
        "words": ["payroll", "salary", "payslip", "attendance", "leave", "commission", "overtime"],
        "priority": "normal",
        "article": "Payroll and attendance",
        "reply": ("Thanks, payroll needs care, so we'll go through it with you. Please tell us which pay period and staff "
                  "member, and what the figure should be."),
        "need": ["pay period", "staff member", "expected figure", "figure shown"],
    },
    {
        "id": "data_import",
        "label": "Importing data or exports",
        "words": ["import", "export", "csv", "excel", "migrate", "moving from", "spreadsheet", "upload customers"],
        "priority": "normal",
        "article": "Importing customers, devices and inventory",
        "reply": ("We can help you move your data across. Please send a sample of the file (a few rows are enough, with any "
                  "personal details removed) and tell us which system it came from."),
        "need": ["sample rows", "source system", "the error shown", "number of rows"],
    },
]
OTHER = {
    "id": "other", "label": "Needs a person to read it", "priority": "normal", "article": None,
    "reply": "Thanks for getting in touch. Could you tell us a little more about what you were trying to do and what happened instead?",
    "need": ["what they were trying to do", "what happened instead", "screenshot"],
}
URGENT_WORDS = ["can't work", "cannot work", "shop is down", "all day", "losing customers", "nothing works", "urgent", "asap"]
BRANDS = ["iphone", "samsung", "galaxy", "pixel", "xiaomi", "redmi", "oppo", "vivo", "realme", "huawei", "oneplus",
          "nokia", "motorola", "dell", "hp ", "lenovo", "asus", "acer", "macbook", "epson", "brother", "zebra"]
ORDER = {"urgent": 0, "high": 1, "normal": 2, "low": 3}
IMEI_LIKE = re.compile(r"\b[0-9A-Fa-f][0-9A-Fa-f\s\-]{12,20}[0-9A-Fa-f]\b")


def classify(text):
    t = text.lower()
    best, best_score = OTHER, 0
    for cat in CATEGORIES:
        score = sum(len(w) for w in cat["words"] if w in t)
        if score > best_score:
            best, best_score = cat, score
    return best


def triage(text):
    cat = classify(text)
    priority = cat["priority"]
    t = text.lower()
    if any(w in t for w in URGENT_WORDS) and ORDER[priority] > ORDER["urgent"]:
        priority = "high" if priority == "normal" else "urgent"
    reply = cat["reply"]
    imei_note = None
    if cat["id"] == "imei_check":
        m = IMEI_LIKE.search(text)
        if m:
            ok, cleaned, msg = imei_mod.check(m.group(0))
            imei_note = msg
            reply = reply + " " + msg
    given = [n for n in cat["need"] if _mentioned(n, t)]
    missing = [n for n in cat["need"] if n not in given]
    return {
        "category": cat["id"],
        "label": cat["label"],
        "priority": priority,
        "article": cat["article"],
        "reply": reply,
        "ask_for": missing,
        "imei_note": imei_note,
    }


def _mentioned(need, t):
    keys = {"screenshot": "screenshot", "account email": "@", "booking page link": "http",
            "ticket or invoice number": "#", "the IMEI as entered": "imei"}
    if need in ("device model", "printer model if printing"):
        return any(b in t for b in BRANDS)
    k = keys.get(need)
    return bool(k and k in t)


def escalation_note(text, result, shop=""):
    lines = [
        f"Escalation: {result['label']} ({result['priority']})",
        f"Shop: {shop or 'not given'}",
        "What the shop said:",
        "  " + text.strip().replace("\n", "\n  "),
        f"Help article sent: {result['article'] or 'none'}",
    ]
    if result["imei_note"]:
        lines.append(f"IMEI check: {result['imei_note']}")
    if result["ask_for"]:
        lines.append("Still needed from the shop: " + ", ".join(result["ask_for"]) + ".")
    return "\n".join(lines)


def summarize(messages):
    """Monthly summary: how many messages per category and priority, busiest first."""
    counts, prio = {}, {}
    for m in messages:
        r = triage(m)
        counts[r["label"]] = counts.get(r["label"], 0) + 1
        prio[r["priority"]] = prio.get(r["priority"], 0) + 1
    total = len(messages)
    lines = [f"# Support summary: {total} messages", "", "| Topic | Messages | Share |", "|---|---|---|"]
    for label, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        lines.append(f"| {label} | {n} | {round(100 * n / total)}% |")
    lines += ["", "| Priority | Messages |", "|---|---|"]
    for p in sorted(prio, key=lambda p: ORDER[p]):
        lines.append(f"| {p} | {prio[p]} |")
    top = max(counts, key=counts.get) if counts else None
    if top:
        lines += ["", f"Most common topic: **{top}**. A clearer help article or an in-app hint here would cut the most messages."]
    return "\n".join(lines) + "\n"
