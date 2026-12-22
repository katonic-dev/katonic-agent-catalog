## Table row

| grants | /grants | The Port Ilvane Community and Environment Fund (PICEF) and its rounds GRD-81 to GRD-85, grant applications (GAP-) with their budgets and planned dates, the fund criteria GC-1 to GC-9, the grant reports owed by earlier recipients (GRP-), the progress reports of running grants (GPR-) with their agreements (GAG-), and the claims for the next payment of a grant (GCL-) with their papers and the claims paid before (GCE-) | 9 |

## Things to know

- `get_grant_application_screening` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_grant_application` gives the application as received.
- Each document of an application is held as text (`get_grant_application_file`, `get_grant_application_document`), with raw reads of the applicant, its earlier grants, the money owed and the declarations. `work_out_grant_figures` adds up, compares and counts days from the facts read off the documents, and saves nothing.
- On a limit: an amount equal to the cap meets GC-3; match funding exactly on the minimum meets GC-4 (the percentage to one decimal, from exact figures); a budget difference of USD 0.00 meets GC-5; a date on the window's first or last day is inside; a report received late is not overdue; a report or debt due on the day of the screening is not past due.
- The amount applied for is kept apart from the amount awarded, which stays empty until the grants panel decides. The save is a draft; nothing awards a grant.
- GC-9 never counts against the applicant: a declared staff member on the round's panel stands as `keep off the panel`, one not on it as `recorded`.
- The clock run calls `list_grant_applications` with `closed_on` "working day before": it lists the submitted applications of the rounds that closed that day, never a withdrawn one.
- No arrival for a screening: it starts on the clock.
- A progress report (GPR-) is read whole against its agreement by `get_progress_report_review`, from its fields. Its words are held as parts (GPP-) and its agreement's words section by section (GAS-), read raw with `get_progress_report_file`, `get_progress_report_part`, `get_grant_agreement`, `list_grant_agreement_payments` and `list_earlier_progress_reports`. `work_out_progress_report_figures` works out dates, days and sums from what a reader found and saves nothing. A review row's quotes must stand in their part or section.
- A grant claim (GCL-) is read raw with its papers (GCP-) as text, its agreement section by section with its sections on costs, and the claims paid before (GCE-), through `get_grant_claim_file`, `get_grant_claim_paper`, `get_grant_agreement_sections` and `list_earlier_grant_claims`. `work_out_claim_figures` works out sums, tax, dates, papers used before or on two lines, timesheet hours, the budget, the schedule and the form's total from what a reader found, and saves nothing. A check row's quotes must stand in their paper or section, and an id in its source must be held for the claim.
- Arrival: `grant-claim` (GCL-8570 onwards, three rotating templates).
