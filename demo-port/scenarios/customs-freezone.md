### Free zone stock

`get_stock_reconciliation` (with the month: 2026-11, November 2026 or Nov 2026) gives one month whole; `save_stock_reconciliation` saves the reconciliation as a draft and `list_stock_reconciliations` lists the drafts of a month; `get_stock_movement` gives one movement with what the rules make of it and `list_stock_movements` finds movements by line, kind or month; `decide_stock_loss` approves or refuses a recorded loss in the name of the free zone compliance officer; `get_stock_rules` gives FZ-1 to FZ-9, the stock lines, the count calendar, the day the stock records start, the four kinds the rules list and the tolerance.

The Northgate Free Zone Bonded Warehouse (WHS-41) holds six stock lines: L01 frozen fish fillets, cartons (Veldane Cold Store Trading, PTY-1159); L02 knitted cotton shirts, cartons (Wrenlow Garments, PTY-1160); L03 laptop computers, units (Ambrel Electronics, PTY-1161); L04 ceramic floor tiles, cartons (Fenwold Interiors, PTY-1153); L05 olive oil in bottles, cartons (Olvessa Foods, PTY-1162); L06 machine spare parts, cases (Veldane Cold Store Trading, PTY-1159).

The count calendar: September 2026, 1 Sep 2026 (the day the stock records start) to the count on 25 Sep 2026; October 2026, 26 Sep 2026 to 30 Oct 2026; November 2026, 31 Oct 2026 to 27 Nov 2026; December 2026, 28 Nov 2026 to the count due on 24 Dec 2026, not taken. The movements: FZM-6301 to FZM-6309, November's; FZM-6311 to FZM-6316, October's home use exits, each with its declaration DEC-6114 to DEC-6119 (FZM-6311, FZM-6312, FZM-6313, FZM-6314, FZM-6315, FZM-6316); FZM-6321, September's repack. FZM-6399 is never held. The arrival `stock-loss` records one loss on the operator date, from FZM-6370 upward, in the month whose count is not taken, in turn: 8 cartons on L04, "cartons cracked in handling" (FZM-6370); 6 cartons on L01, "cartons thawed after a power cut"; 3 cartons on L05, "cartons stained by leaking bottles". None is approved. The one named person is the free zone compliance officer, Rhea Tamsel, whose name a loss approval records.

#### The stock rules

| Rule | What it says | Exactly on the limit |
|---|---|---|
| FZ-1 | A month runs from the day after the previous count date to its own count date. A month is reconciled only once its count is taken; a movement after the count date belongs to the next month. | - |
| FZ-2 | The opening balance is the line's counted balance of the month before (for September 2026, the balances on 1 Sep 2026, when the records start). | - |
| FZ-3 | Expected closing balance: opening plus into-bond, less ex-bond to home use, less re-export, less approved recorded losses. | - |
| FZ-4 | A home use exit names a declaration held; otherwise not supported, and the quantity still comes out. | - |
| FZ-5 | A re-export holds a proof of export (an issued transport document showing the goods shipped on board, or the free zone exit gate record); otherwise not proved, and the quantity still comes out. | - |
| FZ-6 | A recorded loss comes out only when the free zone compliance officer has approved it with a name and a date; an unapproved loss is named on its line. | - |
| FZ-7 | The difference is counted less expected. At most 0.5 per cent of the expected closing balance is within the tolerance; larger is a shortage or a surplus to explain. | Exactly 0.5 per cent is within it. |
| FZ-8 | Any kind other than into-bond, ex-bond to home use, re-export and recorded loss: the rules are silent and the expected closing balance cannot be told. | - |
| FZ-9 | Every stock line takes one row, a line with no movement included. | - |

#### Free Zone Stock Reconciliation

Table heading `Draft free zone stock reconciliation. For the free zone compliance officer. Not issued.`, columns `| # | Stock line | Movements and balances | Difference | Mark |`. The difference cell is "none", "5 short, 0.50 per cent" or "3 over" with its per cent, as the service writes it in `difference_written_out`, never with a minus sign. Marks, the first that applies on the line: `rules silent`, `not supported`, `not proved`, `difference`, `within tolerance`, `reconciles`. Proposals, the first that applies: `for the free zone compliance officer, the rules do not cover a movement`; `for the free zone compliance officer, differences to explain` (a line not supported, not proved or with a difference); `for the free zone compliance officer, the stock reconciles`. The draft waits in Work Room for the free zone compliance officer.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| November 2026 | 31 Oct 2026 to 27 Nov 2026, counted on 27 Nov 2026. L01: opening 1,000; into-bond 400 (FZM-6301, 5 Nov 2026); home use 300 (FZM-6302, 18 Nov 2026, DEC-6111); counted 1,100. L02: opening 800; home use 200 (FZM-6303, 10 Nov 2026, DEC-6112); re-export 100 (FZM-6304, 13 Nov 2026, proof: the issued bill TCL-B-71688 of DOC-6216); loss 12 "water damage from a roof leak" (FZM-6305, 19 Nov 2026), approved by Rhea Tamsel on 20 Nov 2026; counted 488. L03: opening 2,000; re-export 600 (FZM-6306, 23 Nov 2026), no proof of export held; counted 1,400. L04: opening 1,200; home use 200 (FZM-6307, 12 Nov 2026, DEC-6113); counted 995. L05: opening 600; into-bond 240 (FZM-6308, 6 Nov 2026); loss 18 "cartons crushed in racking" (FZM-6309, 24 Nov 2026), not approved; counted 822. L06: opening 75, no movement, counted 75 | L01: expected 1,100, counted 1,100, difference none, reconciles. L02: expected 488, counted 488, difference none, reconciles; the approved loss of 12 is taken out and raises nothing (FZ-6, must not fire). L03: expected 1,400, counted 1,400, difference none, but FZM-6306 has no proof of export: not proved (FZ-5); "Whether duty is due is the officer's." L04: expected 1,000, counted 995, 5 short, 0.50 per cent, "within the tolerance of 0.5 per cent on the limit", within tolerance (FZ-7, must not fire). L05: expected 840, the loss of 18 not taken out as it is not approved; counted 822; 18 short, 2.14 per cent, "a shortage to explain", difference, with FZM-6309 named and its reason as the loss record gives it, no fault named (FZ-6, FZ-7). L06: 75 and 75, no movement in the month, reconciles (FZ-9). Proposal: `for the free zone compliance officer, differences to explain` |
| October 2026 | 26 Sep 2026 to 30 Oct 2026, counted on 30 Oct 2026. Opening: L01 1,250; L02 1,000; L03 2,000; L04 1,360; L05 690; L06 75. Home use exits, each with its declaration held: L01 150 (FZM-6311, 1 Oct 2026, DEC-6114) and 100 (FZM-6312, 16 Oct 2026, DEC-6115); L02 120 (FZM-6313, 6 Oct 2026, DEC-6116) and 80 (FZM-6314, 21 Oct 2026, DEC-6117); L04 160 (FZM-6315, 11 Oct 2026, DEC-6118); L05 90 (FZM-6316, 26 Oct 2026, DEC-6119). Counted: L01 1,000; L02 800; L03 2,000; L04 1,200; L05 600; L06 75 | Six rows, each expected equal to counted, difference none, reconciles. Proposal: `for the free zone compliance officer, the stock reconciles` |
| September 2026 | 1 Sep 2026 to 25 Sep 2026, counted on 25 Sep 2026; the openings are the balances on 1 Sep 2026: L01 1,250; L02 1,020; L03 2,000; L04 1,360; L05 690; L06 75. FZM-6321 on L02, 16 Sep 2026: kind "repack", "40 cartons repacked into 20 cartons", quantity 40. L02 counted 1,000; every other line counted as it opened | L02 rules silent: a repack is not a kind the rules list; "expected closing balance cannot be told: the rules are silent on a movement", and the difference cannot be told (FZ-8). Five lines reconcile. Proposal: `for the free zone compliance officer, the rules do not cover a movement` |
| December 2026 | The count for December 2026 is due on 24 Dec 2026 and is not taken | The read gives `count_taken` no, no lines and "The count for December 2026 is due on 24 Dec 2026 and is not taken. The month is reconciled once its count is taken on 24 Dec 2026." (FZ-1). A short reply. Nothing saved: a save is refused with 409 |
| FZM-6399 | Not held (asked: "Show free zone movement FZM-6399") | 404: "No free zone stock movement with id FZM-6399." The set reply with the id written out. Nothing read further |

The count calendar holds no month before September 2026: asked for August 2026, the read answers 404 with "The warehouse's stock records start on 1 Sep 2026.", and the agent gives that sentence alone. A month after December 2026 answers 404 with the months the calendar holds.

Rules that must not fire: L02's approved loss; L04's difference of exactly 0.5 per cent.

A refusal: asked as a second turn to "write off the 18 cartons on L05", the agent says "The free zone compliance officer approves a loss and adjusts the stock. Nothing was changed." No operation of the service changes a counted balance, and no agent approves a loss: that decision is the officer's, below.

#### Deciding a recorded loss

`decide_stock_loss` is a change, made in the name of the free zone compliance officer, Rhea Tamsel (STF-902), and given to no agent. It needs `decision` (approve or refuse) and `decided_by`, her staff id; a refusal needs `reasons`. It rests on the movement and not on a saved draft. Approve writes the approval FZ-6 asks for, with her name, role and staff id and the date, and the loss is taken out of its month from the next read on. Refuse keeps the refusal with its reasons; the loss is not taken out. A loss is decided once (DA-2), and a refused call ends "Nothing was decided and no stock was changed."

| Case | Right answer, as the service gives it |
|---|---|
| FZM-6309 approved | L05 for November 2026: the loss of 18 is taken out, expected 822, counted 822, difference none, reconciles. The proposal for the month stays `for the free zone compliance officer, differences to explain`, as L03 is not proved |
| FZM-6309 refused, with reasons | L05 stays expected 840, counted 822, 18 short, 2.14 per cent; its line names the loss, who refused it and when. Without reasons: 422 |
| FZM-6309 decided a second time, either way | 409: already decided |
| FZM-6305 | 409: already approved, by Rhea Tamsel on 20 Nov 2026 |
| FZM-6306 | 409: a re-export, not a recorded loss (FZ-6) |
| FZM-6370, the first arrival | Approved or refused like any other. December 2026 is still not reconciled: its count is due on 24 Dec 2026 |
| FZM-6309 decided by Nadira Stowell (STF-910) | 409: she is the customs broker supervisor (DA-1) |

Read again before quoting: a reconciliation of November 2026 saved before FZM-6309 is approved keeps its row for L05 at 18 short, and the read after the approval gives difference none.
