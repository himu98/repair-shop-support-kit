# Repair Shop Support Kit

Tools for the first line of support at a repair shop management platform, the kind of cloud software that phone, computer and appliance repair shops use for tickets, bookings, payments, used-device trade-ins and payroll.

A shop owner writing to support is usually in the middle of a working day with a customer at the counter. These tools help a support specialist answer fast and correctly: sort the message, send the right fix in plain words, and hand the engineers a clean note when it has to go further.

Standard library Python only. No API keys, no accounts.

```bash
git clone https://github.com/himu98/repair-shop-support-kit
cd repair-shop-support-kit
python -m repairsupport triage "IMEI check keeps failing for a Samsung A52 trade-in, I typed 35693803564380" --shop "FixIt Dhanmondi"
```

## The four tools

### 1. `triage`: sort a message and draft the first reply

Sorts a message into one of eight topics (login and staff roles, online booking page, IMEI checks, AI ticket drafts, plans and billing, payments and invoices, payroll, data import), sets a priority, picks the help article, drafts a plain reply and lists what to ask the shop for.

Priority follows the shop's day. A shop that can't take bookings or payments loses money every hour, so those are **urgent**. Sign-in and billing are **high**. Words like "shop is down" or "losing customers" raise anything by one level.

```
IMEI check for used devices  [normal]
Article: Why an IMEI check fails

Reply:
Most IMEI checks fail because of a typing problem. An IMEI has 15 digits; dial *#06# on the phone to see it
and compare it digit by digit. This has 14 digits; an IMEI has 15. If nothing was mistyped, the missing last
digit is 9, so the full IMEI would be 356938035643809.

Escalation: IMEI check for used devices (normal)
Shop: FixIt Dhanmondi
What the shop said:
  IMEI check keeps failing for a Samsung A52 trade-in, I typed 35693803564380
Help article sent: Why an IMEI check fails
IMEI check: This has 14 digits; an IMEI has 15. ...
Still needed from the shop: the result or error shown, time of the check.
```

It doesn't ask for facts the shop already gave, such as the phone model.

### 2. `imei`: explain a failed IMEI check

Most failed IMEI checks at a counter are typing problems. An IMEI has 15 digits and the last one is a Luhn check digit, so most typos can be caught before any lookup. The tool spots, in plain words:

- a mistyped digit (and the digit that would make it valid),
- 14 digits (and the likely full number),
- a 16-digit IMEISV,
- a serial number entered by mistake,
- an MEID from an older CDMA phone,
- an all-zero IMEI, which usually means a replaced board and needs escalating.

### 3. `check`: review an AI-drafted repair ticket before saving

Repair platforms now let a technician say "Rahim's iPhone 12 screen is cracked, he needs it Friday" and have AI fill the ticket. This catches the drafts a person should look at again: no phone or email, a bad phone number, a missing device, an unknown priority, and a due date in the past, which often means the AI read "Friday" as last Friday.

```bash
python -m repairsupport check data/ai_ticket_draft.json
```

### 4. `summary`: the monthly "what are shops asking about" report

Feed it a CSV of messages and it counts them by topic and priority, busiest first, and names the topic where a better help article would cut the most messages.

```bash
python -m repairsupport summary data/sample_messages.csv
```

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

16 tests cover IMEI rules, ticket checks, every topic, priority rules, escalation notes, the summary and the command line. CI runs them on Ubuntu and Windows.

## Limits

- Topic sorting is keyword based. It handles the common messages; anything it can't place goes to "needs a person to read it" instead of guessing.
- The IMEI tool checks the format only. Whether a device is blacklisted needs the platform's lookup service.
- The replies are first drafts for a person to send, written to be adjusted to the shop's actual setup.

MIT licence.
