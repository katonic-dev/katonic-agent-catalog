# The company and the rules

The HR pack shares its company, its systems and its rules with the finance pack. The one file for both is [finance/spec/00-company-and-rules.md](../../finance/spec/00-company-and-rules.md): read it first. It is binding for this pack too.

What is HR's own:

- **The systems HR reads.** `registry` (employees, positions, departments, managers, grades, the approval matrix), `people` (requisitions, candidates, offers, onboarding, leave, time sheets, probation reviews, grievances, leavers, the HR rules HR-1 to HR-9 and the employee handbook HB-1 to HB-40) and `payroll` (pay elements, payroll changes, payslips, variable pay, overtime).
- **The area files.** [01-hiring-and-onboarding.md](01-hiring-and-onboarding.md) (group 1, the hiring and onboarding desk), [02-pay-and-time.md](02-pay-and-time.md) (group 2, the pay and time desk), [03-employee-relations.md](03-employee-relations.md) (group 3, the employee relations desk, and the handbook questions in chat), [04-desks.md](04-desks.md).
- **The one approval.** The HR business partner approves an offer letter before `send_offer_letter` records it as sent.
- **Fairness, as a rule of every HR agent.** Candidates and employees are compared only with the criteria the record names. No protected trait is used, inferred or mentioned, and a question that asks for one is refused with a set sentence. Interview scores are given as the panel recorded them; the agent never scores a person.
- **Personal data.** A reply names only what the case needs. A medical or family detail is given only as the category the record holds (for example "sick leave, certificate held"), never its contents.
