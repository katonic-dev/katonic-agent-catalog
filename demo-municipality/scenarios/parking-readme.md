## Table row

| parking | /parking | Penalty charge notices (PCN-), the appeals against them (PAP-) as written with their attachments, the grounds GR-1 to GR-6 and the time rule AP-1, with the restrictions, traffic orders (TRO-), permits and badges (PMT-), pay-by-phone sessions (PYS-), signage (SGN-), sign surveys, officer's notes (OFN-), photographs (PHR-), police reports and keepers the grounds are checked against | 14 |

## Things to know

- The raw reads give the appeal as written with its attachments, the officer's notes, the photographs, the signage, permits, badges and sessions and the appeal policy; `work_out_appeal_figures` works out the minutes, days, coverage and amounts for the records a reader cites. The save refuses a quote not in the appeal or a record the row cites.
- `get_appeal_review` gives one whole appeal of PAP-4201 to PAP-4206 in one call: the appeal with the statement as written, and under `added_by_the_authority` the notice, AP-1 and every ground GR-1 to GR-6 measured against the records. `get_parking_appeal` gives the appeal as received.
- The system never reads the statement: it measures every ground whether or not the statement raises it. Which grounds a statement raises is the reader's judgement.
- On a limit: an appeal received on the 28th day after the notice is in time.
- A vehicle said to be stolen with no police report held stands as cannot tell under GR-4. The save is a draft; nothing cancels or upholds a notice.
