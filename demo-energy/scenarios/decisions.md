## Changes made by named staff

A read finds and measures, and a draft prepares work for a person. A change writes to a record, in the name of a member of staff given by id. Fourteen operations are changes. Each is given to no agent: a person makes it, or a workflow step after a person has approved it. In every one the person holds the authority (AR-1), a record is decided once (AR-2), and where the decision rests on a draft the draft is saved and agrees with the rules when they are read again (AR-3). [Decisions and who makes them](#decisions-and-who-makes-them) gives the words of the rules and who holds each authority.

| Operation | System | Kind | What it does | Decided by | Rules beside AR-1 to AR-3 | Cases |
|---|---|---|---|---|---|---|
| `authorise_permit` | operations | change | A requested permit to work becomes live | an area authority | CW-1 to CW-6, AR-4 | PTW-4101 to PTW-4106, PTW-4110 |
| `verify_isolation` | operations | change | An isolation point of a permit is recorded as verified | an area authority | CW-1, AR-5 | PTW-4102 |
| `close_permit` | operations | change | A permit is closed as completed, or withdrawn | an area authority | AR-6 | PTW-4110, PTW-4122 |
| `decide_override` | operations | change | An override is removed or renewed | an area authority | SBR-2 to SBR-5, AR-7 | SOV-1212, SOV-1221, SOV-1222, SOV-1231, SOV-1232, SOV-1242 |
| `record_change_step` | operations | change | A review, an approval or the pre-start-up review of a change is recorded | the holder of the authority the step is named for | MC-1 to MC-3, MC-6, AR-8 | MOC-3101, MOC-3102, MOC-3104, MOC-3105 |
| `decide_change` | operations | change | A change is approved or rejected | the last approver of its risk class | MC-1 to MC-5, AR-9 | MOC-3101 to MOC-3105, MOC-3107 |
| `decide_deferral_request` | integrity | change | A request to defer maintenance is granted or refused | the technical authority | MDR-1 to MDR-5, AR-10 | SDR-1801 to SDR-1805 |
| `decide_nomination` | hydrocarbons | change | A cargo nomination is accepted, and held as a cargo, or rejected | the lifting coordinator | LN-1 to LN-5, AR-12 | NOM-5501 to NOM-5504 |
| `decide_billing` | hydrocarbons | change | A joint interest billing is approved for payment or queried | the joint venture accountant or the finance manager | JV-1 to JV-4, AR-13 | JIB-5101 to JIB-5104 |
| `decide_well_test` | hydrocarbons | change | A well test is accepted or rejected | the production engineer | WTV-1 to WTV-5, AR-11 | WTR-1203, WTR-1204, WTR-1206 to WTR-1208 |
| `file_production_return` | hydrocarbons | change | A month's production return is filed | the hydrocarbon accountant | FPR-1 to FPR-4, AR-14 | 2026-07 to 2026-10 |
| `send_regulator_notice` | hse | change | A saved notice of an incident is sent to the regulator | the investigation lead | IS-5, AR-15 | IR-9101 to IR-9105 |
| `place_fuel_order` | retail | change | The order the rules propose for a tank is placed | the supply planner | FRP-1 to FRP-4, AR-16 | TSP-8501 to TSP-8504 |
| `change_booked_delivery` | retail | change | A booked delivery that would overfill its tank is reduced | the supply planner | FRP-2, FRP-3, AR-16 | TSP-8502, TSP-8503 |

Beside them, `save_regulator_notice` is a draft and `list_regulator_notices` reads the notices saved for an incident. Each system gives its own decision rules and who holds each authority in it: `get_operations_authority_rules`, `get_integrity_authority_rules`, `get_hydrocarbons_authority_rules`, `get_hse_authority_rules` and `get_retail_authority_rules`.

A refusal by a rule answers 409 with the reason, its figures and the rule, and ends by saying that nothing was done. An id the system does not hold answers 404, and a blank name or a field not of its kind 422. A refusal changes no record.

### Work that crosses the records

In these four a decision on one record changes the right answer for another.

| Chain | Steps | Right answer |
|---|---|---|
| A permit that stands in the way | PTW-4104 is in conflict with the live PTW-4110. PER-3002 withdraws PTW-4110 with `close_permit` and a reason. The review of PTW-4104 is saved again. | PTW-4104 reads "for the area authority, ready for review", and PER-3002 authorises it. On the review saved before the withdrawal it is refused (AR-3). |
| A change a shutdown waits for | PER-3008 records the HAZOP of MOC-3102 with its reference, PER-3010 records the approval of the technical authority, the change review is saved, and PER-3010 approves the change with `decide_change`. | The shutdown TAR-7103 turns from "for the shutdown manager, items to challenge" to "for the shutdown manager, scope in line with the rules". The two recorded steps alone do not turn it. |
| Two nominations for one cargo | PER-3103 accepts NOM-5501. The arrival `nomination-received` brings NOM-5570, for the same slot, vessel and barrels. | NOM-5570 reads 0 bbl available, with the slot and the vessel taken by cargo CGO-5901. Accepting it is refused (LN-1, LN-2, AR-12). |
| A budget used up | PER-3102 approves JIB-5101, which uses exactly what is left of AFE-6201. The arrival `billing-received` brings JIB-5170, charged to the same budget. | JIB-5170 reads USD 400,000.00 over what is left. Approving it is refused (JV-2, AR-13), and PER-3101 or PER-3102 records it as queried. |
