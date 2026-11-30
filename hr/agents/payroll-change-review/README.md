# Payroll Change Review

Reviews a payroll change when it is submitted against the pay elements, the grade table, the payroll calendar and the payroll rules PC-1 to PC-7, one row for each rule, so that the payroll officer starts from a complete picture: the new salary's position in the grade's band, the component and its dates, the back pay the company's payroll system works out against the figure entered, the approver's limit for the yearly amount, the approver against the employee and the submitter, the payroll month the change falls in, and the reason with the record behind it, each with the system's sentence. An approver who is also the employee changed or the submitter is a control point, and a note withheld as holding personal details a personal data point, each in a row of its own, accusing no one. It approves, applies and changes no pay.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A payroll change being submitted, or the change handed to the desk |
| How people meet it | A payroll change: the Pay and time desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payroll system: the change with the employee, the current pay, the pay element, the grade band, the approver's limit, the payroll calendar, the record behind the reason and the system's measure of each rule, in one read |
| Changes | Saves a draft payroll change review. The draft approves nothing and leaves the change in its state |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the payroll change, every time. One read gives the change as received (the employee, the component, the old and new amount, the dates, the back pay entered, the reason and its record, the submitter, the approver named, when it was received) and what the system worked out: the position in band, the payroll month and why, the back pay against the figure entered, the yearly amount against the approver's limit, and a standing and a sentence for each rule.
- Writes one row for each rule the system measures, with the system's sentence and its standing as the mark: met, not met, does not apply, disagree, rules silent, control point or personal data point. It judges no row again and works out no position in band, back pay, yearly amount or payroll month.
- Marks a change received exactly at 18:00 on a cut-off, and a yearly amount exactly on the approver's limit, as met. A change received after a cut-off goes to the next month's payroll: that meets the rule and is not an error.
- Where the change and the record behind its reason give a different effective date, shows each after its record and chooses neither.
- Where the rules hold nothing for the case, such as a salary advance, marks the rule rules silent.
- Names an approver who is also the employee changed or the submitter in a row of its own, marked control point, and names no motive.
- Gives a personal reason only as its category, and names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready for the payroll; back to the submitter to correct the change; a rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Approve, apply or change a pay change, or move it to another payroll month.
- Work out a position in band, back pay, a yearly amount or a payroll month of its own, or mark a row by its own reading.
- Say what lies behind a personal reason or what a withheld note holds.
- Use, guess or give age, sex, family, health or any other protected trait, judge a person, or name a motive.
- Guarantee the same words on every run. The review is a draft for the payroll officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payroll system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the employee, the current pay, the grade band, the approver's limit, the calendar and the record behind the reason, so the agent reads neither the register nor a payslip apart.
- The Pay and time desk, which sends the change's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_payroll_change_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft payroll change review. For the payroll officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Rule cell is never a dash) with one row for each rule, control point and personal data point, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Payroll Change Review (automation)".
- **The form.** One field, "Payroll change": the change's id.
- **What a run does.** One work step hands the agent the message "Review payroll change" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a payroll change is submitted, the arrival `payroll-change-submitted` calls the workflow's webhook with the change's id. On the invented company, `POST /admin/simulate/payroll-change-submitted` makes one arrive, numbered from `PCH-6170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PCH-6101`: an annual review received exactly at the November cut-off, with back pay entered as the system works it out. Proposal: ready for the payroll.
- `PCH-6102`: a salary 2,000 over the band's maximum, with the employee changed named as the approver: a control point. Proposal: a rule not met.
- `PCH-6103`: a temporary allowance with no end date and back pay 150.00 over, received 25 minutes after the cut-off and so in the December payroll, which is not an error. Proposal: back to the submitter to correct the change.
- `PCH-6104`: the change and the promotion record give different effective dates: disagree. Proposal: the records disagree.
- `PCH-6105`: a salary advance, which the pay elements do not hold, with a reason given only as its category and a note withheld. Proposal: the rules do not cover it.
- `PCH-6199`: the system holds no such change. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The payroll officer reads the review, settles a disagreement between two records and applies the change. The approver named on the change approves it, and the submitter corrects it. The agent decides nothing, judges no one and changes nothing.
