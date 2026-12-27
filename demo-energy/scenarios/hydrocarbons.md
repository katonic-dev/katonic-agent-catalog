## Hydrocarbons (system: hydrocarbons)

Hydrocarbon accounting for the Tolland Deep field and the company's joint ventures. The Tolland Deep joint venture is operated by Varrowby Energy (PTN-501, 50%) with Corrow Petroleum (PTN-502, 30%) and Linmouth Resources (PTN-503, 20%); its three producing wells are TA-03 (AST-2201), TA-05 (AST-2208) and TA-07 (AST-2202), the same assets as in the integrity system. Varrowby Energy also holds 25% of the Harl North joint venture, operated by Corrow Petroleum. The rules are read with `get_hydrocarbon_rules`: allocation (HA-1 to HA-4), billing (JV-1 to JV-4), return (ER-1 to ER-5), lifting (LN-1 to LN-5), variance (DPV-1 to DPV-4), deferment (PDR-1 to PDR-4), validation (WTV-1 to WTV-5), candidate (WIR-1 to WIR-4), licence (FPR-1 to FPR-4) and meter (FMV-1 to FMV-5). Well TA-09 (AST-2209) produces too but is not in the closed allocations. A month's actual oil in the production deferment records is the fiscal export meter's total of its closed allocation. The well tests (WTR-) of the four wells, each with its method and the production engineer's decision, are listed with `list_well_tests`, and the cause codes of the production loss records, each planned or unplanned, with `list_cause_codes`; the past well interventions (WIN-) with their cost are listed with `list_interventions`. The field licence TDL-0412, granted from 1 Aug 2026, is listed with `list_licences`; the monthly production returns are drafted from the closed allocations and the flare meter readings. The fiscal meter reviews (FMR-) give each meter's provings (MPV-) with their meter factors and the calibrations of its secondary instruments.

A month is written `YYYY-MM`. On 30 Nov 2026 the last closed month is October 2026 (`2026-10`); November 2026 (`2026-11`) is not closed and is held by none of the monthly records.

### Decisions in the hydrocarbons system

Four operations are changes, each a decision made in the name of a member of the shore staff. None is given to an agent: an agent saves the draft the decision rests on. The rules, and who holds each authority, are read with `get_hydrocarbons_authority_rules`: AR-1 to AR-3 and AR-11 to AR-14.

| Change | Who decides | Rests on | What it writes |
|---|---|---|---|
| `decide_nomination` | the lifting coordinator, PER-3103 | a saved nomination check | The decision; an accepted nomination is held as a cargo, CGO-5901 onward |
| `decide_billing` | the joint venture accountant, PER-3101, up to USD 150,000, exactly that included; the finance manager, PER-3102, with no limit | a saved billing check | The decision, with the amount approved or the rows queried |
| `decide_well_test` | the production engineer, PER-3105 | a saved test validation | The decision, with the answer to a query or the reason |
| `file_production_return` | the hydrocarbon accountant, PER-3104 | a saved production return | The filing, with the figures as filed |

Each is refused with 409, and nothing is changed, when a decision is already recorded, the person is not held or does not hold the authority, no draft is saved with that version, or the saved draft proposes something else than the rules give when they are read again. A blank name answers 422 and an id the system does not hold 404. Every refusal by a rule names the rule and ends by saying that nothing was done.
