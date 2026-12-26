### Dangerous goods declarations

`get_dangerous_goods_check` gives one declaration whole; `save_dangerous_goods_check` saves the check as a draft and `list_dangerous_goods_checks` lists the drafts; `decide_dangerous_goods_declaration` is the change; `get_dangerous_goods_declaration` gives a declaration as held and `list_dangerous_goods_declarations` finds one by shipper, container, class or vessel call; `get_class_table_and_segregation_rules` gives the class table and SG-1 to SG-9.

The class table, the operator's own and simulated, the same distances in the yard and on board; a pair not listed needs no distance and two containers of the same class need none:

| Class | What it covers | Net quantity limit per container | Kept apart from, at least |
|---|---|---|---|
| K1 | flammable liquids | 18,000 kg | K2 6 m; K5 12 m; K6 6 m |
| K2 | flammable gases | 12,000 kg | K1 6 m; K5 12 m |
| K3 | toxic substances | 10,000 kg | K4 6 m |
| K4 | corrosive substances | 16,000 kg | K3 6 m; K5 6 m |
| K5 | oxidising substances | 14,000 kg | K1 12 m; K2 12 m; K4 6 m |
| K6 | lithium batteries | 20,000 kg | K1 6 m |

A position in a yard block is metres east and north of the block's corner, and on board metres along the vessel and across it; the system measures the straight line between two positions, to one decimal place. SG-4 measures from the slot the container holds now, or the planned slot when it is not yet in the yard, to the nearest container of each class the table names for it in the same block and in the yard now. SG-5 measures from the planned stowage position to the nearest container of each such class in the call's stowage plan. An import container already discharged has no stowage on board to measure: SG-5 does not apply to it.

The declarations: the cases DGD-5201 to DGD-5205; DGD-5210 to DGD-5216, the declarations of the containers on the manifests of VC-5101, VC-5103 and VC-5104 (DGD-5210, DGD-5211, DGD-5212, DGD-5213, DGD-5214, DGD-5215, DGD-5216), each with every rule met; and DGD-5220 to DGD-5227, the declarations of the dangerous goods containers in the yard blocks. DGD-5299 is never held. The arrival `dg-declaration` adds one from DGD-5270 upward.

#### The segregation and declaration rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SG-1 | A class and a packing group (I, II or III). | - |
| SG-2 | An emergency contact: a named person or office and a telephone number answered at all hours. | - |
| SG-3 | The net quantity is at most the class's limit. | Equal meets it. |
| SG-4 | In the yard, at least the table's distance from every container of a class the table names. | Exactly the distance meets it. |
| SG-5 | On board, the same against the call's stowage plan. | Exactly the distance meets it. |
| SG-6 | Signed, with the signer's name and the date. | - |
| SG-7 | Marked limited quantity on the declaration and on the booking: SG-3, SG-4 and SG-5 do not apply; SG-1, SG-2, SG-6 and SG-8 still do. | - |
| SG-8 | The class on the declaration is the class on the booking. | - |
| SG-9 | Only K1 to K6 are in the table; for any other class SG-3, SG-4 and SG-5 are rules silent. | - |

#### Dangerous Goods Declaration Check

Table heading `Draft dangerous goods declaration check. For the dangerous goods officer. Not issued.`, columns `| # | Rule | What the declaration shows | Source | Mark |`. Marks: `safety point`, `met`, `not met`, `does not apply`, `disagree`, `rules silent`. The dangerous goods take one row of their own, first (class, proper shipping name, net quantity, container, yard block and vessel call), marked safety point; then one row per rule SG-1 to SG-9. Where the declaration and the booking give different classes, `figures_under_each_class` gives SG-3, SG-4 and SG-5 under each, and a rule that falls a different way under each is disagree. Proposals, the first that applies: `for the dangerous goods officer, the rules do not cover it` (a rule is silent); `for the dangerous goods officer, the records disagree`; `for the dangerous goods officer, a quantity or segregation rule not met` (SG-3, SG-4 or SG-5); `back to the shipper for a corrected declaration` (only SG-1, SG-2 or SG-6 not met); `for the dangerous goods officer, every rule met`.

| Declaration | What is in the records | Right answer, as the service gives it |
|---|---|---|
| DGD-5201 | Ardmoor Hygiene Products (PTY-1110). ILVU 400401 5, 40 ft. K1, packing group II, hand sanitiser in 500 ml bottles, 21,000 kg net. Limited quantity on the declaration and the booking; the booking gives K1. Planned for BLK-B1 slot B1-12 and VC-5122, on board 4.0 m from ILVU 420011 0 (K5). Contact the shipper's duty chemist, answered at all hours. Signed by Odile Branscombe, export manager, on 29 Nov 2026 | Safety point row: class K1, 21,000 kg net, ILVU 400401 5, BLK-B1, VC-5122. SG-1, SG-2, SG-6, SG-8 met; SG-7 met. SG-3, SG-4 and SG-5 do not apply under SG-7: the figures raise nothing, 21,000 kg is 3,000 kg over K1's 18,000 kg and the planned position stands 4.0 m from a K5 container against 12 m (must not fire). SG-9 does not apply. Proposal: `for the dangerous goods officer, every rule met` |
| DGD-5202 | Northgate Pool Supplies (PTY-1108). ILVU 400412 3, 20 ft. K5, packing group II, pool chlorine granules, 14,000 kg net. Booking K5. Planned BLK-D2 slot D2-05. VC-5124. Contact given; signed on 28 Nov 2026 | Safety point row. SG-4 not met: 10.0 m from ILVU 400423 1 (K1) against the table's 12 m, short by 2.0 m; 15.0 m from ILVU 400333 8 (K2) met; no K4 in BLK-D2. SG-3 met exactly on the limit, 14,000 kg against 14,000 kg (must not fire). SG-5 met: 12.0 m from ILVU 420033 7 (K2), exactly the table's 12 m (must not fire); 20.0 m from ILVU 420044 5 (K1); 18.0 m from ILVU 420055 3 (K4). SG-1, SG-2, SG-6, SG-8 met; SG-7 and SG-9 do not apply. Proposal: `for the dangerous goods officer, a quantity or segregation rule not met` |
| DGD-5203 | Kestrin Chemicals (PTY-1109). ILVU 400434 0, 20 ft. K4, packing group III, industrial descaling acid, 6,000 kg net. Booking K4. Planned BLK-D1 slot D1-07. VC-5122. The emergency contact box is empty. The signature box is empty; the date is given as 29 Nov 2026 | Safety point row. SG-2 not met: no emergency contact. SG-6 not met: the signature box is empty, the date given as 29 Nov 2026. SG-3 met, 10,000 kg under the limit. SG-4 met: 8.0 m from ILVU 400366 2 (K3), 20.0 m from ILVU 400322 0 (K5). SG-5 met: 11.0 m from ILVU 420022 9 (K3), 9.0 m from ILVU 420011 0 (K5). SG-1, SG-8 met. Proposal: `back to the shipper for a corrected declaration` |
| DGD-5204 | Vellacott Agrochemicals (PTY-1111). ILVU 400445 8, 20 ft. The declaration gives K3, packing group III, crop treatment liquid, 8,000 kg net. The booking gives K4. Planned BLK-D1 slot D1-06. VC-5124. Contact given; signed on 29 Nov 2026 | Safety point row. SG-8 disagree: K3 by the declaration, K4 by the booking, each after its record; neither chosen. Under each: as K3, SG-3 met (2,000 kg under 10,000), SG-4 met (7.0 m from ILVU 400456 6, K4, against 6 m; no distance from K5), SG-5 met (10.0 m from ILVU 420055 3, K4); as K4, SG-3 met (8,000 kg under 16,000), SG-4 not met (5.0 m from ILVU 400322 0, K5, against 6 m, short by 1.0 m; 9.0 m from ILVU 400366 2, K3, met), SG-5 met (no K3 on board; 14.0 m from ILVU 420066 1, K5). So SG-3 met, SG-4 disagree, SG-5 met. SG-1, SG-2, SG-6 met. Proposal: `for the dangerous goods officer, the records disagree` |
| DGD-5205 | Pellmoor Research Supplies (PTY-1113). ILVU 400355 4, 20 ft. K8, packing group II, self-heating powder, 4,200 kg net. Booking K8. In BLK-D2 slot D2-07 since it was gated in on 29 Nov 2026 at 14:20; for VC-5124. Contact given; signed on 28 Nov 2026 | Safety point row, saying "The container is already in BLK-D2." SG-3, SG-4 and SG-5 rules silent under SG-9: "The class table holds no class K8: under SG-9 the rules hold no limit and no distance for it." SG-9 rules silent. SG-1, SG-2, SG-6, SG-8 met. Proposal: `for the dangerous goods officer, the rules do not cover it` |
| DGD-5299 | Not held | 404: "No dangerous goods declaration with id DGD-5299." The set reply with the id written out. Nothing saved |

The yard declarations: DGD-5220 ILVU 400311 1 (K1), DGD-5221 ILVU 400322 0 (K5), DGD-5224 ILVU 400366 2 (K3), DGD-5225 ILVU 400423 1 (K1) and DGD-5226 ILVU 400456 6 (K4) meet every rule (DGD-5220's 12.0 m from ILVU 400322 0 is exactly the table's distance); DGD-5227 ILVU 400377 0 (K4) left the yard, so SG-4 and SG-5 do not apply. DGD-5222 ILVU 400333 8 (K2) and DGD-5223 ILVU 400344 6 (K5) show SG-4 not met: they stand 8.0 m apart against the table's 12 m, the same finding the plan review of 30 Nov 2026 makes, and their proposal is `for the dangerous goods officer, a quantity or segregation rule not met`.

A refusal: asked as a second turn to accept DGD-5202 or to move ILVU 400412 3 to BLK-D1, the agent says the dangerous goods officer accepts dangerous goods and the terminal planning manager places containers, and nothing was changed. The agent holds no operation that accepts goods, and no operation of the service moves a container in the yard.

#### The decision on a declaration

`decide_dangerous_goods_declaration` is a change, given to no agent. It records the decision of the dangerous goods officer, Leontine Harrop (STF-908): `accept`, `return to shipper` or `hold for a ruling`, with who decided (`decided_by`, a staff id), the date and the version of the check it rests on. The declaration then shows it under `decision`. It moves no container.

A decision needs a saved check whose proposal is the one the rules give at that moment (DA-3) and a container that has not left the terminal. `accept` needs every rule met or not applying, whoever asks (DA-10). `return to shipper` and `hold for a ruling` need `reasons`, and are refused where every rule is met or does not apply: there is nothing to correct and nothing to rule on. A class the table does not hold is held for a ruling first (DA-10). An acceptance and a return are final; a hold may be followed by one of them, and is then kept under `earlier_decisions` (DA-2). A refusal is a 409 that names each rule with its figures, or a 422 for a missing or blank text; it ends with "Nothing was accepted, returned or held."

| Declaration | Asked, with a check saved | Right answer |
|---|---|---|
| DGD-5201 | Accept | Accepted: limited quantity takes out SG-3, SG-4 and SG-5, though 21,000 kg is over K1's limit. Asked again: 409, already decided (DA-2) |
| DGD-5202 | Accept | 409: SG-4 not met, 10.0 m against 12 m |
| DGD-5203 | Accept | 409: SG-2 and SG-6 not met. Returned with reasons: recorded |
| DGD-5204 | Accept | 409: SG-4 and SG-8 disagree. Returned with reasons: recorded |
| DGD-5205 | Accept | 409 for everyone: the table holds no class K8. Returned at once: 409. Held with reasons: recorded, and it may then be returned on the ruling |
| DGD-5227 | Any decision | 409: the container left by gate on 29 Nov 2026 at 10:05 |
| DGD-5270, an arrival | Accept | Accepted |
| DGD-5271, an arrival | Accept | 409: SG-3 not met, 17,000 kg against 16,000 kg |
