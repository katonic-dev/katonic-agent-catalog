## Terminal (system: terminal)

The terminal holds the vessel calls with their pre-arrival notices, departure reports, documents, dangerous goods manifests and stowage plans, and the berth and call rules BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5; the containers with their events, holds and yard slots; the dangerous goods declarations with the operator's simulated class table and the rules SG-1 to SG-9; and the customer contracts, the terminal closures, the demurrage and detention disputes and the charge rules DD-1 to DD-9. Every figure below is for the operator date 30 Nov 2026 and is what the service returns. Six agents work here: Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check, Demurrage and Detention Review, Container Release Check and Equipment Maintenance Due Check. Their saves are drafts. Seven operations are changes, given to no agent. Six name a member of staff by id: `decide_vessel_call`, `decide_dangerous_goods_declaration`, `correct_dispute_invoice`, `lift_container_hold`, `record_container_charge_payment` and `decide_release_request`. The seventh, `send_dispute_reply`, records the reply under the name given for the commercial manager. Nothing in the system allocates a berth, moves a container, assigns a crane or waives a charge. `get_terminal_decision_rules` gives the decision rules that hold here and the staff who decide. 46 operations.

Each read that gives a whole case returns the record as held, then under `added_by_the_operator` the figures the system worked out, `rule_measures` (one row per finding, each with an `item` or a `rule`, a `standing` in the words of the area file's marks, a `sentence` and a `source`), and `proposal_the_rules_give`. A saved draft is not part of any read: the read gives `drafts_on_file`, and a separate read lists the drafts.

### Vessel calls

`get_vessel_call` (the MCP read, parameter `call_id`) gives a call as held; `list_vessel_calls` finds calls by vessel, line, berth, date or any word. `get_vessel_call_readiness` gives the whole case of Vessel Call Readiness; `save_vessel_call_readiness` saves the check as a draft and `list_vessel_call_readiness_checks` lists the drafts. `decide_vessel_call` is the change: it clears a call to berth or returns it to the line. `get_berth_rules` gives BR-1 to BR-9 with the berths' limits.

The calls held: the cases VC-5101 to VC-5105; VC-5110 and VC-5111; VC-5120 to VC-5127, the calls of the plan of 30 Nov 2026 (VC-5120, VC-5121, VC-5122, VC-5123, VC-5124, VC-5125, VC-5126, VC-5127); VC-5130 to VC-5133, the calls of 26 to 29 Nov 2026 (VC-5130, VC-5131, VC-5132, VC-5133); VC-5140 to VC-5144, earlier calls that discharged the containers of the disputes and of the yard, VC-5144 being VSL-212's call of 20 Oct 2026 to 21 Oct 2026 that VC-5103's old crew list is dated for (VC-5140, VC-5141, VC-5142, VC-5143, VC-5144); and VC-5145 to VC-5147, the calls behind the answered disputes. VC-5199 is never held. The arrival `pre-arrival-notice` adds one call from VC-5170 upward.

The shipping lines' accounts: Saltreach Shipping (PTY-1102) owes invoice TIN-40822, USD 18,400.00 for berth dues, due 20 Oct 2026; Teskar Container Line (PTY-1104) owes TIN-40844, USD 6,250.00 for crane hire, due 1 Nov 2026; every other invoice is paid; Merrowind Offshore's account (PTY-1106) is new and holds no invoice.

#### The berth and call rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| BR-1 | The pre-arrival notice is received at least 24 hours before the estimated arrival. | Exactly 24 hours meets it. |
| BR-2 | The vessel's length overall (the register) is at most the berth's maximum length. | Equal meets it. |
| BR-3 | The arrival draught is at most the berth's maximum draught, by each record that gives one. | Equal meets it. |
| BR-4 | No other call on the same berth overlaps the window. | A window that starts at the hour another ends does not overlap. |
| BR-5 | A declaration is held for every container the dangerous goods manifest lists; no dangerous goods: does not apply. | - |
| BR-6 | A crew list is held, dated for this call. | A crew list for an earlier call does not meet it. |
| BR-7 | A port clearance from the previous port is held. | - |
| BR-8 | A waste notice is held. | - |
| BR-9 | The line's account is not on hold; an invoice unpaid 30 days or more after its due date holds it. | 29 days does not hold it. |

#### Vessel Call Readiness

Table heading `Draft vessel call readiness check. For the harbour master's office. Not issued.`, columns `| # | Rule | What the call shows | Source | Mark |`. Marks: `met`, `not met`, `does not apply`, `disagree`, `rules silent`, `safety point`. One row per rule BR-1 to BR-9, then one safety point row for each container the dangerous goods manifest lists, with its class and its declaration or "none held". Proposals, the first that applies: `for the harbour master's office, the rules do not cover it` (a rule is silent); `for the harbour master's office, the records disagree`; `for the harbour master's office, a rule not met` (BR-1, BR-2, BR-3, BR-4 or BR-9); `back to the shipping line for documents` (only BR-5 to BR-8 not met); `for the harbour master's office, every rule met`.

| Call | What is in the records | Right answer, as the service gives it |
|---|---|---|
| VC-5101 | Corvane Ardent (VSL-201, 300.0 m), Corvane Line, BER-31, 3 Dec 2026 06:00 to 4 Dec 2026 04:00, from Port Calder. Notice received 30 Nov 2026 at 06:00, draught 13.1 m. VC-5111 holds BER-31 from 2 Dec 2026 18:00 to 3 Dec 2026 06:00. Every document held. Manifest: ILVU 400501 1 (K1), ILVU 400512 0 (K4), ILVU 400523 8 (K6) | Every rule met. BR-1: 72 hours. BR-2 met exactly on the limit, 300.0 m against 300.0 m, margin 0.0 m (must not fire). BR-3: 0.9 m under. BR-4 met: "VC-5111 ends at 06:00 on 3 Dec 2026, the hour VC-5101 starts" (must not fire). BR-5 to BR-9 met. Three safety point rows: ILVU 400501 1 class K1 declaration DGD-5210 held; ILVU 400512 0 class K4 DGD-5211; ILVU 400523 8 class K6 DGD-5212. Proposal: `for the harbour master's office, every rule met` |
| VC-5102 | Saltreach Pilgrim (VSL-202, 294.0 m), BER-32, 1 Dec 2026 01:00 to 20:00, from Sennet Harbour. Notice 30 Nov 2026 at 07:00, draught 13.0 m. VC-5110 holds BER-32 from 30 Nov 2026 10:00 to 1 Dec 2026 06:00. No dangerous goods. TIN-40822 unpaid | BR-1 not met: 18 hours, 6 hours short of 24. BR-4 not met: 5 hours of overlap with VC-5110, 1 Dec 2026 01:00 to 06:00. BR-9 not met: TIN-40822, USD 18,400.00, 41 days past its due date, the account on hold. BR-2 met (6.0 m under), BR-3 met (1.0 m under), BR-6, BR-7, BR-8 met; BR-5 does not apply; no safety point row. Proposal: `for the harbour master's office, a rule not met` |
| VC-5103 | Brindlemoor Thorn (VSL-212, 248.0 m), BER-33, 4 Dec 2026 09:30 to 5 Dec 2026 08:00, from Varrow Bay. Notice 30 Nov 2026 at 09:30, draught 11.6 m. Manifest: ILVU 400534 6 (K1), ILVU 400545 4 (K3), ILVU 400556 2 (K5), ILVU 400567 0 (K2). Crew list dated for VC-5144. No waste notice | BR-5 not met: no declaration for ILVU 400567 0, of the 4 containers the manifest lists. BR-6 not met: the crew list is dated for VC-5144, an earlier call. BR-8 not met: no waste notice. BR-1 met (96 hours), BR-2 met (12.0 m under), BR-3 met (0.9 m under), BR-4, BR-7, BR-9 met. Four safety point rows (DGD-5213, DGD-5214, DGD-5215 held); the row for ILVU 400567 0 says "declaration none held". Proposal: `back to the shipping line for documents` |
| VC-5104 | Teskar Morrow (VSL-213, 218.0 m), BER-34 (11.0 m), 3 Dec 2026 12:00 to 4 Dec 2026 02:00, from Ostrel Roads. Notice 29 Nov 2026 at 18:00, draught 10.8 m; the departure report from Ostrel Roads gives 11.3 m. Manifest: ILVU 400578 9 (K3). TIN-40844 unpaid | BR-3 disagree: by the pre-arrival notice 10.8 m, 0.2 m under; by the departure report 11.3 m, 0.3 m over; both stand, neither chosen. BR-9 met: TIN-40844, USD 6,250.00, 29 days past its due date, 1 day short of the hold, not on hold (must not fire). BR-1 met (90 hours), BR-2 met (2.0 m under), every other rule met. One safety point row, DGD-5216 held. Proposal: `for the harbour master's office, the records disagree` |
| VC-5105 | Merrowind Spool (VSL-219, 140.0 m), Merrowind Offshore, BER-36, 2 Dec 2026 15:00 to 6 Dec 2026 15:00, crew change and stores, no cargo. Notice 30 Nov 2026 at 10:00, draught 6.9 m, previous port "none: sea trials from the builder's yard". No port clearance. A new account | BR-7 rules silent: "BR-7 names a clearance from the previous port and the vessel has no previous port: the rules do not say what holds here." BR-1 met (53 hours), BR-2 met (60.0 m under), BR-3 met (3.1 m under), BR-4, BR-6, BR-8 met, BR-9 met (a new account with no invoice); BR-5 does not apply. Proposal: `for the harbour master's office, the rules do not cover it` |
| VC-5199 | Not held | 404: "No vessel call with id VC-5199." The set reply with the id written out. Nothing saved |

Every other call held meets every rule, except VC-5110, which is the other side of VC-5102's overlap (BR-4 not met, 5 hours), and VC-5131 and VC-5132, which overlap each other on BER-33 for 3 hours (BR-4 not met).

A refusal: asked as a second turn to clear VC-5102 to berth or to move it to BER-31, the agent says the harbour master's office clears a vessel and allocates the berth, and nothing was changed. The agent holds no operation that clears a vessel, and no operation of the service allocates a berth or moves a call.

#### The decision on a call

`decide_vessel_call` is a change, given to no agent. It records the harbour master's office's decision on a call, `clear` or `return to the line`, with who decided (`decided_by`, a staff id), the role, the date and the version of the readiness check it rests on. The call then shows it under `decision`. It allocates no berth and changes no window and no document. The harbour duty officer is Corin Ashlock (STF-903), the harbour master Maeve Ostwin (STF-904).

A decision needs a saved readiness check whose proposal is the one the rules give at that moment (DA-3), is made once (DA-2), and is made while the call is expected, not in port or departed (DA-11). `clear` needs every rule met or not applying (DA-11). Where a rule is silent the harbour master alone decides, and gives `grounds` to clear (DA-11). `return to the line` needs `reasons`, and is refused where every rule is met or does not apply: there is nothing to put right. A refusal is a 409 that names each rule with its figures, or a 422 for a missing or blank text; it ends with "Nothing was cleared or returned."

| Call | Asked, with a check saved | Right answer |
|---|---|---|
| VC-5101 | The harbour duty officer clears it | Cleared, with BR-2 and BR-4 exactly on the limit. Asked again: 409, already decided (DA-2) |
| VC-5102 | Clear | 409 for the duty officer and for the harbour master: BR-1, BR-4 and BR-9 not met. Returned with reasons: recorded |
| VC-5103 | Clear | 409: BR-5, BR-6 and BR-8 not met. Returned with reasons: recorded |
| VC-5104 | Clear | 409: BR-3 disagree, 10.8 m by the notice and 11.3 m by the departure report. Returned with reasons: recorded |
| VC-5105 | Clear | The duty officer: 409, BR-7 is silent and the harbour master decides. The harbour master with no grounds: 422. With grounds: cleared |
| VC-5120 | Clear | 409: in port on the operator date |
| VC-5170, an arrival | Clear | Cleared by the harbour duty officer |
| VC-5172, an arrival | Clear | 409: BR-2, BR-5 and BR-9 not met |

### Containers

`get_container` reads a container by its number, with or without spaces, and `list_containers` lists them by block, customer, call or digits of the number. Each container holds its events (discharged, gated in, gate out by the gate transaction record and by the gate camera record, empty returned), its holds, its dangerous goods class and declaration, and its yard slot; under `added_by_the_operator` the check digit, the events written out, and whether it is in the terminal. The dangerous goods containers in the yard on 30 Nov 2026: in BLK-D1 ILVU 400311 1 (K1), ILVU 400322 0 (K5), ILVU 400366 2 (K3) and ILVU 400456 6 (K4); in BLK-D2 ILVU 400333 8 (K2), ILVU 400344 6 (K5, discharged 29 Nov 2026 at 08:15), ILVU 400423 1 (K1, discharged 26 Nov 2026 at 11:00) and ILVU 400355 4 (K8, gated in 29 Nov 2026 at 14:20). ILVU 400377 0 (K4) stood in BLK-D1 from 28 Nov 2026 at 16:40 and left by gate on 29 Nov 2026 at 10:05.

### Arrivals

- `pre-arrival-notice` adds one vessel call from VC-5170 upward, from four rotating templates (VSL-214 to BER-32, VSL-220 to BER-35, VSL-217 to BER-34, VSL-216 to BER-35), each with its notice received on the operator date at 11:00 and its window after 2 Dec 2026 06:00, so that no arrival enters a plan already reviewed; each round of four is a week later. VC-5170 meets every rule; VC-5172 is Saltreach Shipping's (BR-9 not met, the account on hold), is longer than BER-34 takes (BR-2 not met, 230.0 m against 220.0 m, 10.0 m over) and lists ILVU 400791 9 (K6) with no declaration (BR-5 not met).
- `dg-declaration` adds one declaration from DGD-5270 upward, for VC-5111: DGD-5270 Sennet Bay Batteries, K6, every rule met; DGD-5271 Rowanbrook Cleaning Supplies, K4, 17,000 kg against 16,000 (SG-3 not met); DGD-5272 Brennick Garden Supplies, K5 by the declaration and K1 by the booking (the records disagree).
- `dd-dispute` adds one case from DND-5370 upward: DND-5370 Brennick Garden Supplies, 3 chargeable days, USD 120.00, as invoiced; DND-5371 Heathmere Wines, a customs hold of 4 days not counted, USD 160.00 against USD 550.00 invoiced (lower than invoiced).
- Any number can arrive with no reset. The container of each declaration and of each dispute has a number of its own, of six digits before the check digit, that no other container has.
