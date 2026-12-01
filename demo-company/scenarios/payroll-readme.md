## Table row

| payroll | /payroll | The pay elements, the payroll calendar (cut-off and pay day of each month), payroll changes PCH-6101 to PCH-6105 and PCH-6110 to PCH-6115 with the payroll rules PC-1 to PC-7, payslips for October 2026, the overtime conditions and the overtime approvals, and the sales incentive plans 2025 and 2026 with their results VPR-6201 to VPR-6243 and the plan rules VP-1 to VP-8 | 10 |

## Things to know

- One read gives one whole case with every rule measured under `added_by_the_company`: `get_payroll_change_review` (`rule_measures`, then `proposal_the_rules_give`) and `get_variable_pay_check` (`check_rows`, the summary, then `proposal_the_rules_give`). `get_payroll_change` (parameter `change_id`) is the MCP read.
- The quarter's read takes 2026-Q3, Q3 2026 or the third quarter of 2026; empty, today or a hyphen reads the last quarter closed (on 30 Nov 2026 the third quarter of 2026), and a result id reads its quarter. A quarter not closed answers 200 with the set sentence; a save for it is refused with 409.
- Each save is a draft: the review on the change, the check kept for its quarter. Nothing here approves, applies or changes pay, approves a discretionary change or corrects a result.
- A month is counted from the company's month and a quarter from the last quarter closed, so every date moves with the company date. The payroll calendar holds the months from 14 before the company's month to 3 after it; the offboarding read of the people system reads its cut-offs.
- The people system reads `py_payslips` (field `base_salary_yearly`), `py_overtime_approvals` and `py_overtime_conditions` for the time sheet read; the payroll system reads the people system's `pp_pay_records` (the records behind a pay change's reason) and `pp_employee_facts` (leaving dates, positions held, a leave category).
- PC-6's text is the one `seed_people_rules.py` holds and HB-15 copies; PC-1 to PC-5, PC-7 and VP-1 to VP-8 are held in `seed_payroll.py`.
