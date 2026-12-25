| outage | /outage | Outages with their calls, the control system's device events, the crews sent, the estimates, the notices and phone calls, the restoration steps and the crew's recorded cause; the notice rules NR-1 to NR-6 and templates TPL-U1 to TPL-U4; the post-outage review format; the rules for deciding and the staff who hold each role; switching plans and the switching rules | 26 (19, and the 7 of the switching plans) |

Things to know:

- `get_outage_triage`, `get_outage_notice_case` and `get_outage_timeline` each give one whole case in one call; the figures sit under `added_by_the_utility`.
- The triage groups calls by feeder and names the lowest device each group is fed through; device events are read on that device and its path from 60 minutes before the group's first call (exactly 60 included); earlier outages on the same device within 90 days (exactly 90 included).
- A meter with no event is "cannot be told", never no supply.
- NR-1's last day to send is the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the holidays of Meridia passed over. A notice on the last day is inside the term.
- NR-2: a call exactly 30 minutes after the start is within. NR-3: a move of exactly 60 minutes needs no update.
- Customer minutes interrupted are the sum over the restoration steps of customers back times minutes from the start.
- `send_outage_notices` is a change for a named duty manager, refused with 409 when the outage is restored, no draft is saved, the draft holds no notice or its written notices are all recorded already, and with 422 when no name is given; it sends nothing real. Its written notices are recorded on the outage, so the notice case asks for them no more. Each is for one party: one usage point id, alone or with its premises, or the group as the notice case words it. `save_outage_notices` refuses any other wording with 422.
- `record_restoration_step`, `record_notice_call` and `set_outage_estimate` are changes for a control room engineer named by staff id (AU-12). The step that brings the last customers back restores the outage. A call nobody answered does not meet NR-2 or NR-5.
- NR-3 measures an update from the estimate the last notice gave customers to the estimate held.
- The network model holds only normal states; a device opened or closed in an outage is an outage record.
