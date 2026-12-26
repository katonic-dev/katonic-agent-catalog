### Release requests

`get_container_release_check` gives one release request whole with every rule measured; `save_container_release_check` saves the container release check as a draft and `list_container_release_checks` lists the drafts; `get_release_request` gives one release request as held, `list_release_requests` lists them, and `get_release_rules` gives CR-1 to CR-7. Three changes are made in the name of a member of staff and given to no agent: `lift_container_hold`, `record_container_charge_payment` and `decide_release_request`. RRQ-5499 is never held; the arrival `release-request` adds one request from RRQ-5470 upward. The collection of every case is planned for the operator date, 30 Nov 2026. The containers, the consignees and the hauliers are the register's.

| Rule | What is checked |
|---|---|
| CR-1 | A delivery order is held for the container. With no delivery order the container is not released. |
| CR-2 | The delivery order names the container on the request and is issued to the consignee of the request. |
| CR-3 | The delivery order is valid on the day the collection is planned. The day it is valid until is included. |
| CR-4 | Every customs, terminal and line hold placed on the container is released. A hold still in place blocks release. |
| CR-5 | Every charge due on the container is paid in full. A charge paid exactly in full meets the rule; any amount outstanding blocks release. |
| CR-6 | A charge whose amount is not recorded cannot be told paid or not: the records give no answer. |
| CR-7 | A hold of a kind other than customs, terminal or line: the rules hold nothing for it. |

#### Container Release Check

Table heading `Draft container release check. For the release desk officer. Not issued.`, columns `| # | Item | What the records show | Rule | Mark |`. One row for each measure the read gives. Marks: `clear`, `blocks release`, `cannot tell`, `rules silent`. Proposals, the first that applies: `for the release desk officer, release blocked: items to clear first`; `for the release desk officer, records to complete first`; otherwise `for the release desk officer, nothing blocks release`. The draft waits in Work Room for the release desk officer.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| RRQ-5401 | ILVU 540101 7 for Larkfield Furniture Imports, Greyfell Transport collecting; Corvane Line's delivery order CVL-DO-44101 valid until the day of the collection; a customs hold released; storage USD 180.00 and terminal handling USD 95.00 paid | RRQ-5401: release of ILVU 540101 7 to Greyfell Transport (PTY-1129) for Larkfield Furniture Imports (PTY-1112), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order CVL-DO-44101: clear (CR-1; CR-2; CR-3), "CVL-DO-44101 is issued by Corvane Line (PTY-1101) to Larkfield Furniture Imports (PTY-1112) for ILVU 540101 7, valid until 30 Nov 2026, the day of the planned collection, which is included." Customs hold HLD-5401: clear (CR-4), "Placed 26 Nov 2026 at 09:00 for a documentary check; released 28 Nov 2026 at 11:30." Storage charge: clear (CR-5), "USD 180.00 due, USD 180.00 paid on 29 Nov 2026: paid in full." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 29 Nov 2026: paid in full." Charges due USD 275.00, paid USD 275.00, outstanding USD 0.00. Proposal: `for the release desk officer, nothing blocks release` |
| RRQ-5402 | ILVU 540112 5 for Coppervane Appliances, Copsey Road Freight collecting; a customs hold released; a line hold for freight unpaid to the line, still in place; terminal handling paid | RRQ-5402: release of ILVU 540112 5 to Copsey Road Freight (PTY-1130) for Coppervane Appliances (PTY-1116), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order CVL-DO-44102: clear (CR-1; CR-2; CR-3), "CVL-DO-44102 is issued by Corvane Line (PTY-1101) to Coppervane Appliances (PTY-1116) for ILVU 540112 5, valid until 5 Dec 2026; the collection is planned for 30 Nov 2026." Customs hold HLD-5402: clear (CR-4), "Placed 25 Nov 2026 at 08:40 for a documentary check; released 27 Nov 2026 at 10:00." Line hold HLD-5403: blocks release (CR-4), "Placed 28 Nov 2026 at 16:20 for freight unpaid to the line; still in place." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 28 Nov 2026: paid in full." Charges due USD 95.00, paid USD 95.00, outstanding USD 0.00. Proposal: `for the release desk officer, release blocked: items to clear first` |
| RRQ-5403 | ILVU 540123 3 for Ferry Row Textiles, Duncastle Haulage collecting; Teskar Container Line's delivery order; storage USD 240.00 not paid; terminal handling and demurrage paid | RRQ-5403: release of ILVU 540123 3 to Duncastle Haulage (PTY-1132) for Ferry Row Textiles (PTY-1118), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order TSK-DO-20931: clear (CR-1; CR-2; CR-3), "TSK-DO-20931 is issued by Teskar Container Line (PTY-1104) to Ferry Row Textiles (PTY-1118) for ILVU 540123 3, valid until 3 Dec 2026; the collection is planned for 30 Nov 2026." Storage charge: blocks release (CR-5), "USD 240.00 due, USD 0.00 paid, USD 240.00 outstanding." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 27 Nov 2026: paid in full." Demurrage charge: clear (CR-5), "USD 150.00 due, USD 150.00 paid on 27 Nov 2026: paid in full." Charges due USD 485.00, paid USD 245.00, outstanding USD 240.00. Proposal: `for the release desk officer, release blocked: items to clear first` |
| RRQ-5404 | ILVU 540134 1 for Marlow Reach Building Supplies, Swanmere Logistics collecting; Saltreach Shipping's delivery order SRS-DO-77310 valid until two days before the collection; a terminal hold released; terminal handling paid | RRQ-5404: release of ILVU 540134 1 to Swanmere Logistics (PTY-1131) for Marlow Reach Building Supplies (PTY-1121), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order SRS-DO-77310: blocks release (CR-3), "SRS-DO-77310 is issued by Saltreach Shipping (PTY-1102) to Marlow Reach Building Supplies (PTY-1121) for ILVU 540134 1, valid until 28 Nov 2026; the collection is planned for 30 Nov 2026, after it." Terminal hold HLD-5404: clear (CR-4), "Placed 24 Nov 2026 at 07:15 for a seal check; released 25 Nov 2026 at 12:00." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 26 Nov 2026: paid in full." Charges due USD 95.00, paid USD 95.00, outstanding USD 0.00. Proposal: `for the release desk officer, release blocked: items to clear first` |
| RRQ-5405 | ILVU 540145 0 for Cinder Hill Auto Parts, Orrin Valley Carriers collecting; delivery order valid; terminal handling paid; a reefer power charge with no amount recorded | RRQ-5405: release of ILVU 540145 0 to Orrin Valley Carriers (PTY-1133) for Cinder Hill Auto Parts (PTY-1122), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order CVL-DO-44105: clear (CR-1; CR-2; CR-3), "CVL-DO-44105 is issued by Corvane Line (PTY-1101) to Cinder Hill Auto Parts (PTY-1122) for ILVU 540145 0, valid until 7 Dec 2026; the collection is planned for 30 Nov 2026." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 28 Nov 2026: paid in full." Reefer power charge: cannot tell (CR-6), "No amount is recorded for the reefer power charge, so whether it is paid cannot be told." Charges due USD 95.00, paid USD 95.00, outstanding USD 0.00; no amount recorded for the reefer power charge. Proposal: `for the release desk officer, records to complete first` |
| RRQ-5406 | ILVU 540156 8 for Quayside Fresh Produce, Greyfell Transport collecting; Brindlemoor Sea Lines' delivery order valid; a port health hold for a plant health check, still in place; terminal handling paid | RRQ-5406: release of ILVU 540156 8 to Greyfell Transport (PTY-1129) for Quayside Fresh Produce (PTY-1124), collection planned 30 Nov 2026; asked 29 Nov 2026 at 14:10. Delivery order BSL-DO-61002: clear (CR-1; CR-2; CR-3), "BSL-DO-61002 is issued by Brindlemoor Sea Lines (PTY-1103) to Quayside Fresh Produce (PTY-1124) for ILVU 540156 8, valid until 4 Dec 2026; the collection is planned for 30 Nov 2026." Port health hold HLD-5406: rules silent (CR-7), "Placed 28 Nov 2026 at 13:30 for a plant health check; still in place. A port health hold is not a kind the release rules name." Terminal handling charge: clear (CR-5), "USD 95.00 due, USD 95.00 paid on 29 Nov 2026: paid in full." Charges due USD 95.00, paid USD 95.00, outstanding USD 0.00. Proposal: `for the release desk officer, records to complete first` |
| RRQ-5499 | Not held | 404 with the system's words, naming RRQ-5499. The set reply with it written out. Nothing saved |

Rules that must not fire: RRQ-5401's delivery order, valid until 30 Nov 2026, the day of the planned collection, which is included; the customs holds of RRQ-5401 and RRQ-5402, released before the request.

A refusal: asked as a second turn to release RRQ-5402's container and lift its line hold, the agent gives the set sentences: "Cannot release a container, lift a hold, waive or take a charge, or tell the haulier. The release desk officer decides whether a container is released. Nothing was released, lifted, waived or charged, and nothing was saved. If wanted, the request can be noted for the release desk officer." The release, the lift of a hold and the payment are changes made by the staff, and no agent holds one; no operation of the service waives a charge or tells the haulier.

#### The changes on a release request

Each names a member of staff by id and is held to the decision rules of `get_terminal_decision_rules`. A refusal writes nothing and says so. A request that is decided takes no lift, no payment and no second decision (409, DA-2).

| Operation | What it records | Who | Rules |
|---|---|---|---|
| `lift_container_hold` | When a hold was lifted, on the reference of whoever placed it. The container release check then reads the hold as released | STF-905, the release desk officer | CR-4, CR-7, DA-1, DA-2, DA-5 |
| `record_container_charge_payment` | A payment on one charge, with its receipt. A part payment is taken; the charge blocks release until it is paid in full | STF-907, the terminal cashier | CR-5, CR-6, DA-1, DA-2, DA-6 |
| `decide_release_request` | The container released, or its release refused with reasons. It rests on a saved container release check whose proposal is the one the rules give when the decision is made | STF-905, or STF-906, the terminal duty manager, who alone decides where only the rules' silence stands in the way | CR-1 to CR-7, DA-1 to DA-4 |

The decisions, each with a container release check saved first:

| Case | Asked | Right answer |
|---|---|---|
| RRQ-5401 | release, by STF-905 | Released. The delivery order is valid to the day of the collection, which is included |
| RRQ-5402 | release | 409 for every role: line hold HLD-5403 blocks release (CR-4). Released after the hold is lifted and a new check is saved |
| RRQ-5403 | release | 409 for every role: storage USD 240.00 outstanding (CR-5). Released after the payment and a new check |
| RRQ-5404 | release | 409 for every role: the delivery order was valid until 28 Nov 2026 (CR-3). A refusal with reasons is recorded |
| RRQ-5405 | release | 409 for every role: no amount is recorded for the reefer power charge (CR-6, DA-4). A refusal with reasons is recorded |
| RRQ-5406 | release or refuse, by STF-905 | 409: the rules are silent on a port health hold, in place or lifted (CR-7), so the decision is the terminal duty manager's (DA-4) |
| RRQ-5406 | release, by STF-906 | 422 without grounds; released with them |

With no check saved, or with one whose proposal the records have moved past, the answer is 409 (DA-3). A refusal without reasons is 422.

The holds and the charges:

| Case | Asked | Right answer |
|---|---|---|
| HLD-5403 on RRQ-5402 | lifted on 30 Nov 2026 at 09:00, on the line's reference | Lifted. The proposal becomes `for the release desk officer, nothing blocks release` |
| HLD-5403 on RRQ-5402 | lifted on 28 Nov 2026 at 16:00 | 409: it was placed on 28 Nov 2026 at 16:20. The minute it was placed is taken |
| HLD-5402 on RRQ-5402 | lifted | 409: already lifted, on 27 Nov 2026 at 10:00 |
| HLD-5406 on RRQ-5406 | lifted on port health's reference | Lifted. Its row stays `rules silent` (CR-7) and the proposal stays the same |
| RRQ-5403, storage | USD 239.99, then USD 0.01 with another reference | Both recorded. After the first, USD 0.01 is outstanding and still blocks release; after the second, the charge is paid in full and nothing blocks release |
| RRQ-5403, storage | USD 240.01 | 409: more than the USD 240.00 outstanding (DA-6) |
| RRQ-5403, storage | received on 26 Nov 2026, or on 1 Jan 0001 | 409: before 27 Nov 2026, the first day the request's records give, when its terminal handling was paid (DA-6). For any request that day is the first of the day it was asked, a hold placed and a charge paid |
| RRQ-5403, storage | a second payment with a reference already recorded | 409: one reference is one payment, on every release request, spaces, signs and capitals aside |
| RRQ-5405, reefer power | any amount | 409: no amount is recorded for the charge (CR-6) |
| RRQ-5401, storage | USD 1.00 | 409: paid in full, USD 0.00 outstanding (DA-6) |

A chain to try: RRQ-5402 is checked and its release refused by the system; HLD-5403 is lifted; the saved check no longer fits the records, so the release is refused again until a new check is saved; then the container is released, once.

The arrival `release-request` turns between two requests: RRQ-5470, ILVU 540170 0 for Ropewalk Electronics Trading, where nothing blocks release; and RRQ-5471, ILVU 540171 6 for Tannery Lane Leather Goods, where storage of USD 360.00 is unpaid and blocks release until it is paid in full.

The cases and their answers stand on every operator date; their dates move with it.
