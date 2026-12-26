import json
import os
import tempfile
import unittest
from datetime import date

from repairsupport import imei, ticketcheck, triage
from repairsupport.__main__ import main

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "data")


class Imei(unittest.TestCase):
    def test_valid_imei(self):
        ok, cleaned, _ = imei.check("35-693803-564380-9")
        self.assertTrue(ok)
        self.assertEqual(cleaned, "356938035643809")

    def test_typo_fails_luhn_and_suggests_digit(self):
        ok, _, msg = imei.check("356938035643808")
        self.assertFalse(ok)
        self.assertIn("would be 9", msg)

    def test_fourteen_digits_gets_full_number(self):
        ok, _, msg = imei.check("35693803564380")
        self.assertFalse(ok)
        self.assertIn("356938035643809", msg)

    def test_serial_number_with_letters(self):
        ok, _, msg = imei.check("R58N12ABCDE")
        self.assertFalse(ok)
        self.assertIn("serial number", msg)

    def test_meid_and_imeisv(self):
        self.assertIn("MEID", imei.check("A0000012345678")[2])
        self.assertIn("IMEISV", imei.check("3569380356438012")[2])

    def test_all_zeros_escalates(self):
        self.assertIn("Escalate", imei.check("000000000000000")[2])


class TicketCheck(unittest.TestCase):
    GOOD = {"customer": {"name": "Rahim", "phone": "+880 1711-000000"}, "device": "iPhone 12",
            "problem": "Cracked screen", "priority": "high", "due_date": "2027-01-05"}

    def test_good_ticket_passes(self):
        self.assertEqual(ticketcheck.check(self.GOOD, today=date(2026, 12, 27)), [])

    def test_past_due_date_flagged(self):
        t = dict(self.GOOD, due_date="2026-12-25")
        self.assertTrue(any("in the past" in i for i in ticketcheck.check(t, today=date(2026, 12, 27))))

    def test_missing_contact_and_bad_priority(self):
        t = dict(self.GOOD, customer={"name": "Rahim"}, priority="asap")
        issues = ticketcheck.check(t, today=date(2026, 12, 27))
        self.assertEqual(len(issues), 2)

    def test_bad_phone_and_date(self):
        t = dict(self.GOOD, customer={"name": "R", "phone": "call me"}, due_date="next week")
        issues = ticketcheck.check(t, today=date(2026, 12, 27))
        self.assertTrue(any("Phone" in i for i in issues))
        self.assertTrue(any("not a valid date" in i for i in issues))


class Triage(unittest.TestCase):
    def cat(self, text):
        return triage.triage(text)["category"]

    def test_categories(self):
        self.assertEqual(self.cat("Customers can't book on the booking page"), "booking_page")
        self.assertEqual(self.cat("Forgot my password, locked out"), "login_access")
        self.assertEqual(self.cat("IMEI check failing on a trade-in"), "imei_check")
        self.assertEqual(self.cat("The AI put the wrong date on my voice ticket"), "ai_ticket")
        self.assertEqual(self.cat("I was charged twice, need a refund"), "billing_plan")
        self.assertEqual(self.cat("Can't take payment at checkout"), "payments_pos")
        self.assertEqual(self.cat("Payroll overtime is wrong"), "payroll_hr")
        self.assertEqual(self.cat("How do I import a CSV of customers"), "data_import")
        self.assertEqual(self.cat("Can I change the colour of my logo"), "other")

    def test_shop_down_raises_priority(self):
        self.assertEqual(triage.triage("Payroll overtime is wrong")["priority"], "normal")
        self.assertEqual(triage.triage("Payroll overtime is wrong and nothing works, urgent")["priority"], "high")

    def test_imei_in_message_is_checked(self):
        r = triage.triage("IMEI check fails, I typed 35693803564380 for a Samsung A52")
        self.assertIn("356938035643809", r["reply"])
        self.assertNotIn("device model", r["ask_for"])

    def test_escalation_lists_missing_facts(self):
        text = "Customers can't book"
        note = triage.escalation_note(text, triage.triage(text), "FixIt")
        self.assertIn("Still needed from the shop", note)
        self.assertIn("booking page link", note)

    def test_summary_counts(self):
        out = triage.summarize(["Forgot my password", "Locked out of login", "IMEI check fails"])
        self.assertIn("3 messages", out)
        self.assertIn("| Login or staff access | 2 | 67% |", out)


class Cli(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(main(["imei", "356938035643809"]), 0)
        self.assertEqual(main(["imei", "35693803564380"]), 1)
        self.assertEqual(main(["summary", os.path.join(DATA, "sample_messages.csv")]), 0)
        self.assertEqual(main(["check", "missing.json"]), 2)
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(TicketCheck.GOOD | {"due_date": "2099-01-01"}, f)
        f.close()
        self.assertEqual(main(["check", f.name]), 0)


if __name__ == "__main__":
    unittest.main()
