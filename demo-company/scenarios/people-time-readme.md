## Table row

| people | /people | Leave requests with the leave types, teams, block list and leave records; time sheets with the rosters (HR group 2's part of the people system) | 9 |

## Things to know

- HR group 2's part of the people system (`seed_people_time.py`, `systems/people_time.py`): `get_leave_request_check` and `get_time_sheet_exceptions` each give one whole case with the rules measured under `added_by_the_company` (`rule_measures` or `exception_rows`, then `proposal_the_rules_give`). `list_leave_and_time_rules` gives the leave types, teams, block list, rosters and the rules LR-1 to LR-8 and TO-1 to TO-7 (held in `pp_leave_and_time_rules`, apart from `list_people_rules`).
- The week's read takes the first day of the week; empty, today or a hyphen reads the latest week ended (on 30 Nov 2026 the week of 23 Nov 2026), and a time sheet id reads its week. A week not ended answers 200 with the set sentence; a save for it is refused with 409.
- The time sheet read takes the base salary from the latest payslip, the overtime approvals and the overtime conditions from the payroll system (`py_payslips`, `py_overtime_approvals`, `py_overtime_conditions`). The records behind a pay change's reason (review records, the promotion record, assignments, approvals) are this part's `pp_pay_records`.
- Rule texts, the rosters' text and the grade table come from `seed_people_rules.py`, where the handbook reads them, so HB-6, HB-7, HB-9, HB-10, HB-12, HB-13 and HB-15 copy LR-1 to LR-8, TO-1, TO-2, TO-3, TO-6, TO-7, PC-6, the rosters and the payroll calendar word for word, as the people and payroll systems serve them (a test checks it).
