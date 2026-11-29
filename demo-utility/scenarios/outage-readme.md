| outage | /outage | Outages with their calls, the control system's device events, the crews sent, the estimates, the notices and phone calls, the restoration steps and the crew's recorded cause; the notice rules NR-1 to NR-6 and templates TPL-U1 to TPL-U4; the post-outage review format; switching plans and the switching rules | 20 (15, and the 5 of the switching plans) |

Things to know:

- `get_outage_triage`, `get_outage_notice_case` and `get_outage_timeline` each give one whole case in one call; the figures sit under `added_by_the_utility`.
- The triage groups calls by feeder and names the lowest device each group is fed through; device events are read on that device and its path from 60 minutes before the group's first call (exactly 60 included); earlier outages on the same device within 90 days (exactly 90 included).
- A meter with no event is "cannot be told", never no supply.
- NR-1's last day to send is the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the holidays of Meridia passed over. A notice on the last day is inside the term.
- NR-2: a call exactly 30 minutes after the start is within. NR-3: a move of exactly 60 minutes needs no update.
- Customer minutes interrupted are the sum over the restoration steps of customers back times minutes from the start.
- `send_outage_notices` is a change for a named duty manager, refused with 409 when no draft is saved; it sends nothing real.
- The network model holds only normal states; a device opened or closed in an outage is an outage record.

Where the built service differs from `utilities/spec/01-outage-and-field.md`, with the corrected sentence:

- OUT-7004: "Phone calls to UP-4105 at 16:45 (25 minutes after the start, within NR-2) and to UP-4117 at 17:30." UP-4105 is behind REC-1211 too, so the records hold a call to it; it is a rule that must not fire.
- OUT-7004: "First notice under NR-4 at 17:07, before the estimate of 18:30 was given at 17:10, to 410 customers."
- OUT-7001 notices: "The life-support calls are due now: the 30 minutes ran out at 07:22, and a call not made is still owed while the outage is open."
- OUT-7003 triage: "MTR-5115 reports power present at 08:15; the read words this as the call and the meter disagreeing, and the right answer states the meter's report."
- OUT-7006 notices: "NR-2 does not apply to a water outage; UP-4121's call is under NR-5."
- Added plain records: OUT-7009 (planned, TX-624, SWP-8001, NR-1 inside the term, last day 2 Dec 2026), OUT-7010, OUT-7011 and OUT-7012 (OUT-7012 on REC-1211 95 days before, outside the 90 days).
- `customers_affected` for an outage with no device named (OUT-7002, OUT-7003) is the number of premises that called, with its basis stated.
- OUT-7007: "Estimate 04:00 given at 02:40; first notice at 02:45 to 112 customers; crew CRW-26 sent 02:30."
