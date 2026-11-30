## Table row

| payroll | /payroll | The pay elements, the payroll calendar (cut-off and pay day of each month), payroll changes PCH-6101 to PCH-6105 and PCH-6110 to PCH-6115 with the payroll rules PC-1 to PC-7, payslips for October 2026, the overtime conditions and the overtime approvals, and the sales incentive plans 2025 and 2026 with their results VPR-6201 to VPR-6243 and the plan rules VP-1 to VP-8 | 10 |

## Things to know

- One read gives one whole case with every rule measured under `added_by_the_company`: `get_payroll_change_review` (`rule_measures`, then `proposal_the_rules_give`) and `get_variable_pay_check` (`check_rows`, the summary, then `proposal_the_rules_give`). `get_payroll_change` (parameter `change_id`) is the MCP read.
- The quarter's read takes 2026-Q3, Q3 2026 or the third quarter of 2026; empty, today or a hyphen reads the last quarter closed (on 30 Nov 2026 the third quarter of 2026), and a result id reads its quarter. A quarter not closed answers 200 with the set sentence; a save for it is refused with 409.
- Each save is a draft: the review on the change, the check kept for its quarter. Nothing here approves, applies or changes pay, approves a discretionary change or corrects a result.
- A month is counted from the company's month and a quarter from the last quarter closed, so every date moves with the company date. The payroll calendar holds the months from 14 before the company's month to 3 after it; the offboarding read of the people system reads its cut-offs.
- The people system reads `py_payslips` (field `base_salary_yearly`), `py_overtime_approvals` and `py_overtime_conditions` for the time sheet read; the payroll system reads the people system's `pp_pay_records` (the records behind a pay change's reason) and `pp_employee_facts` (leaving dates, positions held, a leave category).
- PC-6's text is the one `seed_people_rules.py` holds and HB-15 copies; PC-1 to PC-5, PC-7 and VP-1 to VP-8 are held in `seed_payroll.py`.

## Where the built service differs from hr/spec/02-pay-and-time.md

- The records behind each change's reason take ids the area file does not give, held in the people system (`pp_pay_records`): RVW-6101 and RVW-6102 (review records, approved 18 Nov 2026 and 25 Nov 2026), ASG-6103 (the night shift assignment, 1 Nov 2026 to 31 Jan 2027), PRM-6104 (the promotion record, approved 13 Nov 2026, effective 1 Dec 2026), ADR-6105 (the advance request, held as the category "family circumstances"), and RVW-6110, ASG-6111, APR-6112, RVW-6113, APR-6114, RVW-6115 for the plain changes.
- PCH-6105's PC-7 rests on the advance request: the area file names no record kind for a salary advance. The corrected sentence: "PC-7 met: the reason as its category only, "family circumstances"; the advance request ADR-6105 is held."
- PC-4 reads the approver's limit for offers among AL-3 to AL-5, the limits that approve offers, as the area file says; an approver with AL-1 or AL-2 only holds no limit for a pay change.
- The quarter's summary says "1 with a step that agrees" where the area file says "1 at the cap that agrees"; for the third quarter of 2026 the step is the cap (VPR-6201).
- VPR-6205's system payout is 4,000.00 (an unapproved change is not applied), so its difference against the stated 4,500.00 is 500.00; the row is marked approval missing, as the area file says.
- The plain results take figures the area file does not give: VPR-6212 90.0%, 2,250.00; VPR-6213 target payout 2,000.00, 110.0%, 2,400.00; VPR-6221 to VPR-6224, VPR-6231 to VPR-6234 and VPR-6240, VPR-6242, VPR-6243 each inside the curve, stated as worked out.
- A quarter that has not closed answers 200 with no result and the set sentence, not 404; only a result id not held answers 404.
