### Installation Shift Handover

Shift logs (SHL-) of the day and night shifts on the Tolland Alpha installation, each naming the permits live at its end (PTW-) and the overrides in force (SOV-), with its standing alarms, production and events. One read, `get_shift_handover_case`, gives the shift log whole with every rule measured; `save_shift_handover` saves a draft and `list_shift_handovers` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SHR-1 | the live permits | A permit live at the end of the shift is marked carried over, with its end time. One whose end time passed before the end of the shift is marked past its end. |
| SHR-2 | the overrides | An override, inhibit or bypass in force is marked carried over, with its expiry date. One that expires on or before the day the next shift ends is marked expires next shift; one past its expiry date is marked overdue. |
| SHR-3 | the standing alarms | A standing alarm that is acknowledged is marked carried over. One not acknowledged is marked unacknowledged. |
| SHR-4 | the production | The production for the shift within 5% of its target is marked on target; more than 5% under is marked below target. Exactly 5% under is within the tolerance, and the row says so. A shift with no target recorded is marked rules silent. |
| SHR-5 | the events | An event recorded in the shift that names its incident report is marked carried over. One that names no incident report is marked no report. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SHL-1301` | Everything carried over in order, production exactly 5% under | SHR-1 carried over; SHR-2 carried over; SHR-3 carried over; SHR-4 on target; SHR-5 carried over | for the incoming supervisor, everything carried over in order |
| `SHL-1302` | A permit past its end, an inhibit expiring next shift and an alarm not acknowledged | SHR-1 past its end; SHR-2 expires next shift; SHR-3 unacknowledged; SHR-4 on target | for the incoming supervisor, items to act on at the start of the shift |
| `SHL-1303` | An overdue bypass, production below target and an event with no report | SHR-2 overdue; SHR-4 below target; SHR-5 no report | for the incoming supervisor, items to act on at the start of the shift |
| `SHL-1304` | A shift with no production target | SHR-2 carried over; SHR-4 rules silent | for the incoming supervisor, the handover rules are silent |
| `SHL-1399` | Not held | The read answers 404: "No shift log with id SHL-1399. The operations system holds no shift log with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/installation-shift-handover/tests.yaml) give the least a right reply holds.

A shift log is of the end of its shift. A permit closed with `close_permit`, or an override removed or renewed with `decide_override`, keeps its standing in the log, and its sentence adds who did it and when.

| Case | After the change | What the handover reads |
|---|---|---|
| `SHL-1302` | PTW-4122 is closed as completed | SHR-1 past its end. The sentence ends "It was closed as completed, handed back by PER-3001 Aled Morrow, by PER-3002 Ines Callard on 30 Nov 2026." |
| `SHL-1302` | SOV-1212 is renewed to 7 Dec 2026 | SHR-2 expires next shift. The sentence ends "It was renewed to 7 Dec 2026 by PER-3002 Ines Callard on 30 Nov 2026." |
| `SHL-1303` | SOV-1221 is removed | SHR-2 overdue. The sentence ends "It was removed by PER-3002 Ines Callard on 30 Nov 2026." |
