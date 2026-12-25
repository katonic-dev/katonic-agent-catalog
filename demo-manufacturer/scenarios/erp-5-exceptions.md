### Material Planning Exception Review

Planning runs MPR-7701 to MPR-7706; MPR-7799 is not held. The exception messages PEX-7711 to PEX-7752, the bought items ITM-2461 to ITM-2466 with their stock (ITM-2466 has none, on purpose) and the purchase orders POR-6311 to POR-6319 are added; PEX-7741 names POR-6399, which is not held, on purpose. `get_exception_review` gives the whole case in one call; `get_exception_rules` gives SY-1 to SY-5 and `list_exception_messages` lists the messages.

| Rule | What is worked out |
|---|---|
| SY-1 | One planner's exception messages of the night's run, grouped by item. |
| SY-2 | A message stands when its order is open and, for a reschedule, still due on the day it moves it from; otherwise settled; order or stock record not held, cannot tell. |
| SY-3 | Past due when the order is due before the company date; due on it is not past due. |
| SY-4 | Each standing message with on hand, allocated and the other open orders of the item. |
| SY-5 | The proposal: actions to confirm; otherwise cannot tell, records missing; otherwise nothing left to act on. |

Table heading `Draft planning exception review. For the production planner. No order moved.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `pull in`, `push out`, `cancel`, `past due`, `settled`, `cannot tell`, `none`. Proposals, the first that applies: `for the production planner, actions to confirm`; `for the production planner, cannot tell: records missing`; `for the production planner, nothing left to act on`. Saved with `save_exception_review` (draft); `list_exception_reviews` lists the drafts; `get_planning_run` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MPR-7701 | a reschedule in and a reschedule out that both still stand | 2 rows. message PEX-7711 (SY-2) pull in: PEX-7711 reschedule in POR-6311, 30 of ITM-2461 Motor coupling, CP-40, from 10 Dec 2026 to 4 Dec 2026: stands, due 10 Dec 2026; 6 on hand, 2 allocated; other open orders: POR-6315 20 due 7 Dec 2026.; message PEX-7712 (SY-2) push out: PEX-7712 reschedule out POR-6312, 100 of ITM-2462 Terminal box gasket, from 3 Dec 2026 to 15 Dec 2026: stands, due 3 Dec 2026; 140 on hand, 20 allocated; no other open order. | for the production planner, actions to confirm |
| MPR-7702 | a cancel message and an order past due | 2 rows. message PEX-7721 (SY-2) cancel: PEX-7721 cancel POR-6313, 50 of ITM-2463 Impeller nut, M16: stands, due 9 Dec 2026; 90 on hand, 10 allocated; no other open order.; message PEX-7722 (SY-3) past due: PEX-7722 past due POR-6314, 40 of ITM-2464 Drain plug, half inch: stands, due 26 Nov 2026, before the company date; 4 on hand, 4 allocated; no other open order. | for the production planner, actions to confirm |
| MPR-7703 | messages the records already settle | 2 rows. Every row settled | for the production planner, nothing left to act on |
| MPR-7704 | an order not held and an item with no stock record | 2 rows. message PEX-7741 (SY-2) cannot tell: PEX-7741 reschedule out POR-6399, 40 of ITM-2463 Impeller nut, M16, from 4 Dec 2026 to 11 Dec 2026: the ERP holds no order POR-6399, so the message cannot be told.; message PEX-7742 (SY-2) cannot tell: PEX-7742 reschedule in POR-6317, 25 of ITM-2466 Lifting eye bolt, M12, from 8 Dec 2026 to 3 Dec 2026: the ERP holds no stock record for ITM-2466, so the figures cannot be told. | for the production planner, cannot tell: records missing |
| MPR-7705 | an order due on the company date is not past due; two messages on one item | 2 rows. message PEX-7752 (SY-2) pull in: PEX-7752 reschedule in POR-6319, 20 of ITM-2465 Name plate, CP-65, from 8 Dec 2026 to 2 Dec 2026: stands, due 8 Dec 2026; 12 on hand, 8 allocated; other open orders: POR-6318 15 due 30 Nov 2026. | for the production planner, actions to confirm |
| MPR-7706 | a run with no exception message | 1 rows. Every row none | for the production planner, nothing left to act on |
| MPR-7799 | not held | `get_exception_review` answers 404: "No planning run with id MPR-7799. The ERP holds no planning run with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The action on a message

One change, given to no agent of the pack. `act_on_exception_message` does what a message asks in the name of the planner of the run: `action` (pull in, push out, cancel, new due day), `acted_by`, and `new_due` for a past due order only. The purchase order is moved or cancelled, the action is kept on the message as `action_taken`, and the review of the run then reads the message as settled.

| Case | Change | Right answer |
|---|---|---|
| PEX-7711 | pull in, by EMP-401 | POR-6311 is moved from 10 Dec 2026 to 4 Dec 2026 |
| PEX-7711 | pull in, by EMP-402 | refused (DR-1): the run is of EMP-401 at the other plant |
| PEX-7711 | push out; pull in with a day in `new_due` | refused (DR-13): the message asks for pull in; it gives its own day |
| PEX-7712 | push out, by EMP-401 | POR-6312 is moved from 3 Dec 2026 to 15 Dec 2026 |
| PEX-7721 | cancel, by EMP-402 | POR-6313 is cancelled |
| PEX-7722 | the due day 4 Dec 2026, by EMP-402 | POR-6314 is moved from 26 Nov 2026; the company date 30 Nov 2026 is accepted too |
| PEX-7722 | the due day 29 Nov 2026, or none | refused (DR-13): before the company date; no day given |
| PEX-7731, PEX-7732, PEX-7751 | the action of their kind, by EMP-401 | refused (DR-13): moved already, cancelled already, and due on the company date |
| PEX-7741, PEX-7742 | the action of their kind, by EMP-402 | refused (DR-13): no order POR-6399 and no stock record for ITM-2466, so the message cannot be told |
| PEX-7752 | pull in, by EMP-401 | POR-6319 is moved from 8 Dec 2026 to 2 Dec 2026 |
| any of them | a second action | refused (DR-2) |
