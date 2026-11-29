## Table row

| procurement | /procurement | The suppliers' part: the due diligence on one supplier for one tender, the debarment list (DEB-), suppliers' compliance documents, contracts with the authority (CON-) and the due diligence rules SD-1 to SD-7 | 7 |

## Things to know

- `get_supplier_due_diligence` (with `tender_id`) gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. The supplier and its owners are read from the registry, each owner with the personal identifier's scheme and id.
- On a limit: an expired debarment entry is recorded and does not count; a certificate expiring on the day of the check is in date; cover equal to the tender's minimum meets SD-3; a debt due on the day is not past due; exactly 3 late milestones does not meet SD-6; the 36 months run from 30 Nov 2023, which is inside.
- SD-7 matches the scheme and the id together. A match on name alone is listed apart with the sentence "same name, different identifier: not a match" and names no conflict.
- The save is a draft kept per supplier and tender; nothing excludes or clears a supplier.

## Where the built service differs from government/spec/03-grants-and-procurement.md

- The reads have more operations around them. Corrected sentence: "**Reads.** `get_supplier_due_diligence` (and `get_due_diligence_rules`, `list_debarments`, `list_contracts`, `get_contract`)." The save has a list of its drafts, `list_due_diligence_checks`. `save_due_diligence` takes the tender's id in its body.
- The compliance documents have ids of their own: CMP-<the business number>-1 for the tax document and -2 for the insurance, for example CMP-2108-1.
- A supplier the registry does not hold answers 404 "No supplier with id BUS-2199. ...".
- SD-7 with no declaration matched by identifier or name stands as `met`; with a name-only match and no identifier match, as `not a match`.
- Added plain records: DEB-95's dates (1 Sep 2026 to 1 Sep 2027, reason "unsafe scaffolding left standing on a city site"); CON-9320 is BUS-2161's and CON-9321 is BUS-2163's; every bidder of the five tenders holds a tax clearance certificate and insurance in date.
