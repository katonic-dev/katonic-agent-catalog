| outage | /outage | Outages with their calls, the control system's device events, the crews sent, the estimates, the notices and phone calls, the restoration steps and the crew's recorded cause; the notice rules NR-1 to NR-6 and templates TPL-U1 to TPL-U4; the post-outage review format; switching plans and the switching rules | 21 (16, and the 5 of the switching plans) |

Things to know:

- `get_outage_triage`, `get_outage_notice_case` and `get_outage_timeline` each give one whole case in one call; the figures sit under `added_by_the_utility`.
- The triage groups calls by feeder and names the lowest device each group is fed through; device events are read on that device and its path from 60 minutes before the group's first call (exactly 60 included); earlier outages on the same device within 90 days (exactly 90 included).
- `get_device_history` is a plain read for an agent that plans its own look-ups: the events of the control system on one device and its path from 60 minutes before an outage's first call, and the earlier outages on the device within 90 days, each with its crew's report. It groups no calls and counts no customers.
- A meter with no event is "cannot be told", never no supply.
- NR-1's last day to send is the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the holidays of Meridia passed over. A notice on the last day is inside the term.
- NR-2: a call exactly 30 minutes after the start is within. NR-3: a move of exactly 60 minutes needs no update.
- Customer minutes interrupted are the sum over the restoration steps of customers back times minutes from the start.
- `send_outage_notices` is a change for a named duty manager, refused with 409 when no draft is saved; it sends nothing real.
- The network model holds only normal states; a device opened or closed in an outage is an outage record.
