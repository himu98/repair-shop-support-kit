"""Explain why an IMEI check fails, in words a shop owner understands.

Most failed IMEI checks at a repair counter are typing problems: a digit
missed, a serial number entered by mistake, or spaces and dashes copied from
a box label. An IMEI has 15 digits and the last one is a Luhn check digit, so
most typos can be caught before any lookup is made.
"""
import re


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def check_digit(first14):
    for d in "0123456789":
        if luhn_ok(first14 + d):
            return d
    return None


def check(raw):
    """Return (ok, cleaned, message)."""
    text = (raw or "").strip()
    cleaned = re.sub(r"[\s\-./]", "", text)
    if not cleaned:
        return False, "", "No IMEI was entered."
    if re.fullmatch(r"[0-9A-Fa-f]{14}", cleaned) and re.search(r"[A-Fa-f]", cleaned):
        return False, cleaned.upper(), ("This looks like an MEID (14 characters with letters), used by some older CDMA phones. "
                                         "It is not an IMEI. Look for the 15-digit IMEI by dialling *#06# on the phone.")
    if not cleaned.isdigit():
        return False, cleaned, ("An IMEI contains only numbers. This one has letters, so it is probably the serial number. "
                                "Dial *#06# on the phone, or check Settings > About phone, for the 15-digit IMEI.")
    if len(cleaned) == 14:
        return False, cleaned, (f"This has 14 digits; an IMEI has 15. If nothing was mistyped, the missing last digit is "
                                f"{check_digit(cleaned)}, so the full IMEI would be {cleaned}{check_digit(cleaned)}.")
    if len(cleaned) == 16:
        return False, cleaned, ("This has 16 digits, which is an IMEISV (IMEI plus software version). "
                                f"Use the first 14 digits plus check digit: {cleaned[:14]}{check_digit(cleaned[:14])}.")
    if len(cleaned) != 15:
        return False, cleaned, f"An IMEI has 15 digits; this has {len(cleaned)}. Check that the whole number was copied."
    if not luhn_ok(cleaned):
        return False, cleaned, ("This IMEI fails its built-in check, so at least one digit is mistyped. "
                                f"Compare it with *#06# on the phone. (With these first 14 digits the last digit would be {check_digit(cleaned[:14])}.)")
    if cleaned == "0" * 15:
        return False, cleaned, "This IMEI is all zeros, which usually means the phone's IMEI was erased or the board was replaced. Escalate."
    return True, cleaned, "The IMEI format is valid. If the check still fails, the lookup service may be down, so escalate with the IMEI and the time."
