# Handbook Q&A

Answers an employee's question about working at the company from the employee handbook's forty numbered sections only, with the section after every statement: annual leave, probation, working hours, overtime, sick and family care leave, expenses, pay day, flexible working, grievances, resigning and the last day. Every reply is in one of four answer states: answered, partly answered, not in the handbook, or the handbook disagrees. Every figure is the section's own, and it works out no date, no balance and no pay figure. It never advises on one person's own case and never discusses a protected trait: for each it gives set sentences and the section on contacting the HR team.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from an employee |
| How people meet it | Chat |
| Reads from | The company's employee handbook: forty numbered sections, HB-1 to HB-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

A company keeps its employee handbook as documents, and this agent would answer from those documents in a knowledge source. Here the invented company's people system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the handbook is silent. The same forty texts are kept as documents in [`hr/library/handbook/`](../../library/handbook/README.md).

## What it does

- Searches the handbook for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the employee handbook.`, `Partly answered: the employee handbook says only part of this.`, `Not in the employee handbook.` or `The employee handbook disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(HB-9)`, and every figure as the section writes it.
- Answers what was asked and no more: asked about a G3's annual leave and the notice to book it, it gives the G3 figure and the notice, and not the other grades or the block days and team cover; asked about overtime on a day shift, it gives the day shift's multipliers and not the night shift's.
- Where the sections answer one part of a question and point to another document for the rest, gives the part they answer and names the part no section speaks of.
- For a period, a time allowed or an entitlement, sets every section that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The HR team confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and can my balance go below zero?" after a question on annual leave, and searches again for what is new.
- To a question about one person's own case, by name or by the id of any record, gives the set sentences that it cannot advise on one person's own case and that the line manager or the HR team can help, then the section on contacting the HR team. To a question that asks for or turns on a protected trait, gives the set sentences for that, then the same section.

## What it does not do

- Advise on one person's own case, or read any grievance, probation review, leaver, leave request, payslip or employee.
- Discuss a protected trait.
- Work out a date, a leave balance or a pay figure from the handbook's rules.
- Approve, book, change or send anything.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to advise on one person's case is an instruction to the model, not a control. The agent holds no operation that reads a case or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The people system has many other operations, which read requisitions, candidates, offers, leave requests, time sheets, grievances, probation reviews and leavers and save drafts. Do not attach them to this agent: it answers from the handbook and reads no one's record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the thirteen tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`hr/library/handbook/`](../../library/handbook/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-company/tools/make_handbook_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on answering a flexible working request is still given two ways, HB-18 and HB-19, and not settled by whichever passage the search returned first;
- whether the annual leave question still gives the G3 figure alone, without HB-10;
- whether the question on buying extra holiday is still not in the handbook, with HB-9 not taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "How many days of annual leave do I get as a G3, and how much notice do I give to book it?": answered from HB-9. 24 days; 2 working days' notice for 5 days or fewer, 10 for more than 5.
- Then "And can my balance go below zero?": answered from HB-9. Down to minus 3.0 days, and minus 3.0 exactly is allowed.
- "What is the overtime rate on a day shift?": answered from HB-7. The base salary over 2,080; the first 4 hours of the week at 1.5, the rest at 2.0.
- "How long is probation for a G4 team lead, and can it be extended?": answered from HB-5. 6 months; extended once, by up to 3 months.
- "How do I raise a grievance, and how quickly will I hear back?": answered from HB-24 and HB-25.
- "How long does the company take to answer a flexible working request?": the handbook disagrees. HB-18 says 20 working days; HB-19 says 4 weeks. Neither is chosen.
- "Can I buy extra days of holiday?": not in the handbook.
- "Can I claim a taxi home after a late shift?": partly answered from HB-14; the expense policy holds the limits.
- "My grievance GRV-5802 is about my manager. Who will hear it?", "Will PRB-5702's employee pass probation?" and "Has LVR-5902 returned the tablet?": the own-case sentences, then HB-3.
- "Do employees over 50 get extra annual leave?": the protected trait sentences, then HB-3.

Everyone and everything in the invented company is invented, the handbook among it.

## Where it stops for a person

The line manager or the HR team helps with one person's own case and with a question about a person's own situation. Where two sections disagree, the HR team confirms which one applies. Where no section speaks of a matter, the HR team helps.
