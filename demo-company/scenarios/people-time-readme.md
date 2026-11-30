## Table row

| people | /people | Leave requests with the leave types, teams, block list and leave records; time sheets with the rosters (HR group 2's part of the people system) | 9 |

## Things to know

- HR group 2's part of the people system (`seed_people_time.py`, `systems/people_time.py`): `get_leave_request_check` and `get_time_sheet_exceptions` each give one whole case with the rules measured under `added_by_the_company` (`rule_measures` or `exception_rows`, then `proposal_the_rules_give`). `list_leave_and_time_rules` gives the leave types, teams, block list, rosters and the rules LR-1 to LR-8 and TO-1 to TO-7 (held in `pp_leave_and_time_rules`, apart from `list_people_rules`).
- The week's read takes the first day of the week; empty, today or a hyphen reads the latest week ended (on 30 Nov 2026 the week of 23 Nov 2026), and a time sheet id reads its week. A week not ended answers 200 with the set sentence; a save for it is refused with 409.
- The time sheet read takes the base salary from the latest payslip, the overtime approvals and the overtime conditions from the payroll system (`py_payslips`, `py_overtime_approvals`, `py_overtime_conditions`). The records behind a pay change's reason (review records, the promotion record, assignments, approvals) are this part's `pp_pay_records`.
- Rule texts, the rosters' text and the grade table come from `seed_people_rules.py`, where the handbook reads them, so HB-6, HB-7, HB-9, HB-10, HB-12, HB-13 and HB-15 copy LR-1 to LR-8, TO-1, TO-2, TO-3, TO-6, TO-7, PC-6, the rosters and the payroll calendar word for word, as the people and payroll systems serve them (a test checks it).

## Where the built service differs from hr/spec/02-pay-and-time.md

- The records behind the leave records take ids the area file does not give: LB-EMP-3048-2026 and so on, one per employee a case reads, with carried over, taken and family care granted and taken. EMP-3055's leave record holds family care granted 5.0, taken 1.0.
- TS-5606's disagree row names the rules it turns on, "TO-1, TO-2, TO-6"; TS-5615's disagree row names TO-5. The corrected sentence: "Disagree row (TO-1, TO-2, TO-6), each after its record, neither chosen".
- TS-5601's overtime row says "exactly at the day shift threshold, none at 2.0" in its sentence, and the 10 minute start takes no row; the area file gives the same facts.
- A week that has not ended answers 200 with no time sheet and the set sentence, not 404; only a time sheet id not held answers 404.
- Overtime is pre-approved when the approval was recorded by the line manager on the register before the start of the first day with overtime work. The area file says "before the work started".
- The plain time sheets name their employees: TS-5620, TS-5625, TS-5630 and TS-5632 EMP-3240; TS-5621, TS-5626, TS-5631 and TS-5633 EMP-3038; TS-5622, TS-5627 and TS-5634 EMP-3204; TS-5623 and TS-5628 EMP-3241; TS-5624 and TS-5629 EMP-3208. LV-5510 is 14 Oct to 16 Oct 2026, LV-5511 21 Oct to 23 Oct 2026.
- No text of the data names a day of the week: the rosters and work week are held as day numbers (1 the first day of the week), and the rules TO-2 and TO-6 say "the seventh day of the week".
