### Alternate Component Substitution Check

Alternate component proposals ALT-8101 to ALT-8106; ALT-8199 is not held. The alternate items ITM-2471 to ITM-2473 are added to the item master, with the engineering and part approvals of each alternate; ALT-8106 names ITM-2499, which is not in the item master, on purpose. Where each original is used, its open orders and its stock are the ERP's own records. The arrival `alternate-component-proposed` adds one from ALT-8170 upward, from two templates in turn, each alternate approved. `get_substitution_check` gives the whole case in one call; `get_substitution_rules` gives AS-1 to AS-5 and `list_item_approvals` lists the approvals.

| Rule | What is worked out |
|---|---|
| AS-1 | The alternate approved by engineering and in part approval; anything else is not approved; not in the item master cannot be told. |
| AS-2 | Each released bill of materials that uses the original, with the quantity per assembly. |
| AS-3 | Each production order not completed on such a bill, and each open purchase order for the original. |
| AS-4 | On hand and allocated of the original and the alternate; no stock record is none held. |
| AS-5 | The proposal: approvals missing; otherwise cannot tell; otherwise ready to decide. |

Once an order that needs one of the two is released, the stock row also gives the quantity reserved for it, with the rule DR-12.

Table heading `Draft alternate component check. For the engineering change board. Nothing changed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `approved`, `not approved`, `touched`, `recorded`, `none`, `cannot tell`. Proposals, the first that applies: `for the engineering change board, approvals missing before substitution`; `for the engineering change board, cannot tell: records missing`; `for the engineering change board, ready to decide, with what the substitution touches`. Saved with `save_substitution_check` (draft); `list_substitution_checks` lists the drafts; `get_alternate_proposal` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| ALT-8101 | an approved alternate, with the assembly and open orders it touches | 9 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8102 | a part approval only submitted | 5 rows. part approval (AS-1) not approved: ITM-2215 Mechanical seal, 45 mm, silicon carbide: part approval submitted. | for the engineering change board, approvals missing before substitution |
| ALT-8103 | an alternate pending, used in two assemblies | 11 rows. engineering approval (AS-1) not approved: ITM-2471 Deep groove bearing, 6206, sealed: engineering pending.; part approval (AS-1) not approved: ITM-2471 Deep groove bearing, 6206, sealed: part approval none. | for the engineering change board, approvals missing before substitution |
| ALT-8104 | an approved alternate used in two assemblies | 10 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8105 | a valve handwheel with two planned orders | 6 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8106 | an alternate not in the item master | 6 rows. engineering approval (AS-1) cannot tell: The item master holds no item ITM-2499, so its engineering approval cannot be told.; part approval (AS-1) cannot tell: The item master holds no item ITM-2499, so its part approval cannot be told. | for the engineering change board, cannot tell: records missing |
| ALT-8199 | not held | `get_substitution_check` answers 404: "No alternate component proposal with id ALT-8199. The ERP holds no alternate component proposal with that id. Nothing else was looked up and nothing was saved." | nothing saved |
