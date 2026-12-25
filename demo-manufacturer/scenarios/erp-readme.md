| erp | /erp | Master data: plants, lines, work centres, people with their skills, items, suppliers, customers; and the planning records | 0 |

Things to know

- The master data is fixed. `list_lines`, `list_people` (by role, plant or skill), `get_person`, `list_items`, `get_item` (the MCP read), `list_suppliers` and `get_supplier` read it.
- Planning groups PLG-6101 to PLG-6105 each plan made items at one plant; `get_shortage_outlook` sets out the components their open orders need in the next ten working days against stock and open purchase orders (`list_purchase_orders`).
- `get_late_order_list` lists each planning group's released orders that have started and are not complete, late, likely late or on time against the due day, at 8 hours a working day; exactly enough working days is on time (PJ-1 to PJ-5).
- `get_exception_review` sets out one planner's exception messages of the night's planning run, MPR-7701 to MPR-7706, grouped by item: each still standing or settled by the records, with on hand, allocated and the other open orders; an order due on the company date is not past due (SY-1 to SY-5).
- `get_completion_variance` holds a completed order, PRO-7231 to PRO-7236, to its standards: materials within 5 per cent and labour within 10 per cent either way (exactly on the tolerance is within), scrap up to 2 per cent, and nothing recorded is missing (FV-1 to FV-5).
- Arrival: `production-order-completed` (PRO-7270 onwards), from two rotating templates.
- An alternate component proposal ALT-8101 to ALT-8106 is read by `get_substitution_check`: the alternate's engineering and part approvals, each released bill of materials that uses the original, each open production and purchase order that needs it, and the stock of both (AS-1 to AS-5).
- Arrival: `alternate-component-proposed` (ALT-8170 onwards), from two rotating templates.
- `get_erp_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-12, DR-13, DR-16).
- `release_production_order` releases a planned order in the name of its planner and reserves its components (`list_reservations`); the checks of every other order count the reservation. `act_on_exception_message` moves or cancels the purchase order a planning message names, and `decide_engineering_change` records the change board's decision on an engineering change.
