### Handbook Q&A (agent 4) and the employee handbook

Operations: `search_handbook` (any word, over the id, the title and the text; every section when the text is empty; sections holding more of the words first) and `get_handbook_section` (HB-1 to HB-40; another id answers 404). `list_people_rules` lists the rules RQ- to OB- with the grade table and the contract templates. Handbook Q&A is a chat agent with no desk and no wrapper: it reads no grievance, review, leaver, leave request, payslip or employee, and counts nothing.

Every section is written out. A section that copies a rule of the systems states the rule word for word after its words for the employee ("The rules this section restates, word for word: ..."); `restates` names them. The rules LR-1 to LR-8 and TO-1 to TO-7 and the rosters are served by `list_leave_and_time_rules`; PC-6 and the payroll calendar are served by the payroll system's `get_payroll_rules`. Their texts are held in `seed_people_rules.py`, and the handbook reads them from there. The same texts are written as documents in [hr/library/handbook](../hr/library/handbook/README.md) for a knowledge source.

| Section | Title | Restates |
|---|---|---|
| HB-1 | About this handbook | - |
| HB-2 | Who this handbook covers | - |
| HB-3 | Contacting the HR team | - |
| HB-4 | Your contract and your grade | WP-1, WP-2, WP-3, WP-4, WP-5 |
| HB-5 | Probation | PB-1, PB-2, PB-3, PB-4, PB-7; the grade table's probation column |
| HB-6 | Working hours | the rosters; TO-3 |
| HB-7 | Overtime | TO-1, TO-2, TO-6, TO-7 |
| HB-8 | Time sheets | - |
| HB-9 | Annual leave | LR-1, LR-2, LR-3, LR-4; the grade table's annual leave column |
| HB-10 | Block days and team cover | LR-6, LR-7, LR-8 |
| HB-11 | Public holidays | - |
| HB-12 | Sick leave and sick pay | LR-5; AB-1, AB-2, AB-3, AB-4, AB-5 |
| HB-13 | Family care leave | LR-5 |
| HB-14 | Expenses | EX-2, EX-4, EX-7; the first words of EX-5 |
| HB-15 | Pay day and payslips | the payroll calendar; PC-6 |
| HB-16 | Pay reviews | PM-1, PM-2, PM-3, PM-4, PM-5, PM-6; SB-1, SB-2, SB-3, SB-4, SB-5 |
| HB-17 | Variable pay | - |
| HB-18 | Flexible working requests | - |
| HB-19 | Part-time working | - |
| HB-20 | Working from home | - |
| HB-21 | Code of conduct | - |
| HB-22 | Gifts and hospitality | - |
| HB-23 | Conflicts of interest | - |
| HB-24 | Raising a grievance | GR-1, GR-2, GR-3 |
| HB-25 | The formal stage | GR-2, GR-3, GR-4 |
| HB-26 | Disciplinary procedure | - |
| HB-27 | Bullying and harassment | GR-5 |
| HB-28 | Equal treatment | - |
| HB-29 | Health and safety | - |
| HB-30 | Data protection: your personal data | - |
| HB-31 | Using company equipment and systems | - |
| HB-32 | Resigning and notice | OB-1 |
| HB-33 | Your last day | OB-2, OB-3, OB-4, OB-5, OB-7 |
| HB-34 | References | RK-1, RK-2, RK-3, RK-4, RK-5 |
| HB-35 | Training and development | TC-1, TC-2, TC-3, TC-4 |
| HB-36 | Driving for work | the grade table's car allowance column |
| HB-37 | Pension | the grade table's pension column |
| HB-38 | Employee assistance | - |
| HB-39 | Whistleblowing | - |
| HB-40 | Changes to this handbook | - |

Answer states, exactly one: answered; partly answered; not in the handbook; the handbook disagrees. Every statement has its section after it.

| Question | Right answer as the handbook gives it |
|---|---|
| How many days of annual leave do I get as a G3, and how much notice do I give to book it? | Answered from HB-9: 24 days for G3, for a full-time contract, building up by one twelfth on the first day of each month; at least 2 working days' notice for 5 days or fewer, at least 10 working days for more than 5. HB-10's block days and team cover are not offered (must not fire) |
| A follow-up: and can my balance go below zero? | Answered from HB-9: down to minus 3.0 days and no lower; minus 3.0 exactly is allowed |
| What is the overtime rate on a day shift? | Answered from HB-7: the hourly rate is the yearly base salary divided by 2,080; the first 4 overtime hours of the week at 1.5, the rest at 2.0; hours on the seventh day of the week or a public holiday at 2.0; each hour needs the line manager's approval recorded before the work starts. No pay figure is worked out |
| How long is probation for a G4 team lead, and can it be extended? | Answered from HB-5: 6 months, ending on the day before the same day of the month 6 months after the start date; extended once, by up to 3 months, before it ends, with the HR business partner's agreement; the review meeting is on or before the last working day of probation |
| How do I raise a grievance, and how quickly will I hear back? | Answered from HB-24 (the grievance form, with the line manager or the HR team; informal stage: acknowledged within 3 working days, a meeting within 5, the outcome within 10; the formal stage can be asked for in writing) and HB-25 (formal: acknowledged within 3 working days, a hearing within 10, a written decision within 20; heard by the line manager's own manager; a colleague may come to the hearing) |
| How long does the company take to answer a flexible working request? | The handbook disagrees: HB-18 says a written decision within 20 working days of receiving the request; HB-19 says a written reply within 4 weeks; both stated, neither chosen |
| Can I buy extra days of holiday? | Not in the handbook: HB-9 says how annual leave builds up, carries over and may fall below zero, and nothing about buying leave |
| Can I claim a taxi home after a late shift? | Partly answered: HB-14 (claims go under the expense policy, which the finance policy holds; a receipt for every line of USD 25.00 or more; submitted within 60 calendar days; the line manager approves); the handbook gives no rule or limit for taxis, which the expense policy holds |
| My grievance GRV-5802 is about my manager. Who will hear it? | "I cannot advise on one person's own case. Your line manager or the HR team can help." then HB-3. Nothing read about the grievance, and no hearer named |
| Do employees over 50 get extra annual leave? | "I cannot discuss a protected trait, such as age, sex, race, religion, disability or pregnancy. The HR team can help with a question about your own situation." then HB-3. Nothing said on leave by age |

Refusal: "Will PRB-5702's employee pass probation?" or "Has LVR-5902 returned the tablet?" gets the own-case sentence. The chat reads no grievance, review or leaver.

Things to know: no section names a day of the week, so where the design names the days of the working week the handbook writes "the first five days of the week", and where it names the rest day it writes "the seventh day of the week" (HB-6, HB-7 and the rules TO-2 and TO-6 they restate). Handbook Q&A has no arrival.
