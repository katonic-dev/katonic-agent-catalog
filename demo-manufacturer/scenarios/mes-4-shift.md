### Production Shift Handover

Shifts SFT-3101 to SFT-3105 at the two plants on 29 and 30 Nov 2026, with the quality holds HLD-3301 to HLD-3303; SFT-3199 is not held. `get_shift_handover` gives the whole case in one call; `get_sh_rules` gives SH-1 to SH-4, `list_shifts` the shifts and `list_quality_holds` the holds.

| Rule | What is worked out |
|---|---|
| SH-1 | Each line's output against its plan for the shift: at least 95 per cent is on plan; exactly 95 per cent is on plan; no count recorded cannot be told. |
| SH-2 | A line with a stoppage still open at the end of the shift is stopped, whatever its output. |
| SH-3 | Each quality hold on a line of the plant open at the end of the shift is carried over; one released before the end is not. |
| SH-4 | The proposal, the first that holds: a line stopped; cannot tell; lines behind plan; holds to carry over; every line on plan. |

Table heading `Draft shift handover. For the incoming shift supervisor. Nothing changed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `on plan`, `behind plan`, `stopped`, `cannot tell`, `on hold`. Proposals, the first that applies: `for the incoming shift supervisor, a line stopped to pick up`; `for the incoming shift supervisor, cannot tell: output counts missing`; `for the incoming shift supervisor, lines behind plan`; `for the incoming shift supervisor, holds to carry over`; `for the incoming shift supervisor, every line on plan`. Saved with `save_shift_handover` (draft); `list_shift_handovers` lists the drafts; `get_shift` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SFT-3101 | every line on plan, one at exactly 95 per cent | 3 rows. Every row on plan | for the incoming shift supervisor, every line on plan |
| SFT-3102 | a line behind plan, with a hold open and one released before the end | 4 rows. LN-11 (SH-1) behind plan: LN-11 Housing machining line: 100 made of 120 planned, 83.3 per cent, below 95 per cent.; HLD-3302 (SH-3) on hold: HLD-3302 on LN-13 Test and paint line, raised 26 Nov 2026 at 16:30 by EMP-406 Halvard Penn, open at the end of the shift: "Test rig supply hoses quarantined after the burst." | for the incoming shift supervisor, lines behind plan |
| SFT-3103 | a line with a stoppage open at the end of the shift | 3 rows. LN-21 (SH-2) stopped: LN-21 Seal compound and moulding line: a stoppage open since 30 Nov 2026 at 13:20 at the end of the shift: "Moulding press lower platen not reaching temperature." (210 made of 300 planned).; HLD-3301 (SH-3) on hold: HLD-3301 on LN-22 Valve assembly line, raised 28 Nov 2026 at 10:00 by EMP-407 Saskia Drey, open at the end of the shift: "Gate valve bodies from one delivery held for a bore check." | for the incoming shift supervisor, a line stopped to pick up |
| SFT-3104 | a line with no count recorded | 3 rows. LN-21 (SH-1) cannot tell: LN-21 Seal compound and moulding line: no count recorded against 300 planned, so the output cannot be told.; HLD-3301 (SH-3) on hold: HLD-3301 on LN-22 Valve assembly line, raised 28 Nov 2026 at 10:00 by EMP-407 Saskia Drey, open at the end of the shift: "Gate valve bodies from one delivery held for a bore check." | for the incoming shift supervisor, cannot tell: output counts missing |
| SFT-3105 | every line on plan and a hold to carry over | 4 rows. HLD-3302 (SH-3) on hold: HLD-3302 on LN-13 Test and paint line, raised 26 Nov 2026 at 16:30 by EMP-406 Halvard Penn, open at the end of the shift: "Test rig supply hoses quarantined after the burst." | for the incoming shift supervisor, holds to carry over |
| SFT-3199 | not held | `get_shift_handover` answers 404: "No shift with id SFT-3199. The MES holds no shift with that id. Nothing else was looked up and nothing was saved." | nothing saved |
