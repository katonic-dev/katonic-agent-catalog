## Table row

| parking | /parking | Penalty charge notices (PCN-), the appeals against them (PAP-), the grounds GR-1 to GR-6 and the time rule AP-1, with the restrictions, permits (PMT-), sign surveys, police reports and keepers the grounds are checked against | 7 |

## Things to know

- `get_appeal_review` gives one whole appeal in one call: the appeal with the statement as written, and under `added_by_the_authority` the notice, AP-1 and every ground GR-1 to GR-6 measured against the records. `get_parking_appeal` gives the appeal as received.
- The system never reads the statement: it measures every ground whether or not the statement raises it. Which grounds a statement raises is the reader's judgement.
- On a limit: an appeal received on the 28th day after the notice is in time.
- A vehicle said to be stolen with no police report held stands as cannot tell under GR-4. The save is a draft; nothing cancels or upholds a notice.
