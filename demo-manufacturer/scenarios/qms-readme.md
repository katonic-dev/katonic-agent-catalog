| qms | /qms | Quality management: specifications, gauges, rework instructions, non-conformance reports with their measurements, and the other quality records the agents read | 0 |

Things to know

- One read gives each whole check, for example `get_non_conformance_review`; `get_non_conformance` (the MCP read) gives the report as held.
- A value exactly on a specification limit is within it; a value taken with a gauge due for calibration before the day of the measurement cannot be told either way.
- A warranty runs two years from shipping, to and including the same day two years later; a claim exactly 30 days after the failure is in time.
- Arrival: `non-conformance-raised` (NCR-8170 onwards), from two rotating templates.
- Arrival: `warranty-claim-received` (WCL-9170 onwards), from two rotating templates.
