## Table row

| procurement | /procurement | The suppliers' part: the due diligence on one supplier for one tender, the debarment list (DEB-), suppliers' compliance documents, contracts with the authority (CON-), the supplier's papers as text (SDP-), the raw reads and the figures of a supplier check, and the due diligence rules SD-1 to SD-7 | 17 |

## Things to know

- `get_supplier_due_diligence` (with `tender_id`) gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. The supplier and its owners are read from the registry, each owner with the personal identifier's scheme and id.
- On a limit: an expired debarment entry is recorded and does not count; a certificate expiring on the day of the check is in date; cover equal to the tender's minimum meets SD-3; a debt due on the day is not past due; exactly 3 late milestones does not meet SD-6; the 36 months run from 30 Nov 2023, which is inside.
- SD-7 matches the scheme and the id together. A match on name alone is listed apart with the sentence "same name, different identifier: not a match" and names no conflict.
- The save is a draft kept per supplier and tender; nothing excludes or clears a supplier.
- A reader checks a supplier from the raw reads and the papers (`get_supplier_check_file`, `get_supplier_paper`), and asks `work_out_due_diligence_figures` for every date, sum, count and look-up. The figures mark no rule. The debarment search and the declaration search never say that an entry or a declaration is the supplier or its owner. The save refuses a quote that is not in the paper it names.
