# Offer Letter Check

When an offer is drafted, checks it against the offer rules OF-1 to OF-8, one row for each rule, so that the HR business partner starts from a complete picture: the offer against its requisition, the salary against the grade's band and the requisition's range with the position in band, the approver's limit and who drafted the offer, the start date against the candidate's notice, the contract template, the benefits, the probation and the panel's outcome, each with the company's people system's sentence. An approver who drafted the offer is a control point in a row of its own, as the record that holds it, accusing no one. It drafts the covering note to the candidate from the offer as drafted. The workflow then stops for the HR business partner, who approves the offer before the letter is recorded as sent. The agent sends nothing, changes no salary and makes no offer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval |
| What starts it | An offer being drafted, or the offer handed to the desk |
| How people meet it | An offer check: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the offer with the candidate's name for the letter, its requisition, the grade table's row, the approver's limit, the candidate's notice by each record, the panel's outcome, the system's measure of each rule and the figures of the covering note, in one read |
| Changes | Saves a draft offer check with its covering note. The draft sends nothing and leaves the offer ready to send. The letter is recorded as sent only by the workflow, after the HR business partner approves |

## What it does

- Reads the offer, every time. One read gives the offer as held (the candidate, the requisition, the position, entity and grade, the contract type, the salary full time and paid, the start date, the template, the benefits, the probation, who drafted it and the approver named) and what the system worked out: the position in band, the margin against the approver's limit, the notice end and earliest start by each notice record, the accept by date, and a standing and a sentence for each rule.
- Writes one row for each rule the system measures, with the system's sentence and its standing as the mark: met, not met, disagree, rules silent or control point. It judges no row again and works out no position in band, margin or date.
- Marks a start date equal to the earliest start, and a salary on an edge or equal to a limit, as met.
- Where the application and the candidate's reply form give a different notice, shows the earliest start by each and chooses neither.
- Where the rules hold nothing for the case, such as the leave of a part-time contract, marks the rule rules silent and gives the figure without judging it.
- Names an approver who drafted the offer in a row of its own, marked control point, and names no motive.
- Drafts the covering note under the heading The letter, in every case, from the offer as drafted: the position, the entity, the start date, the yearly salary and the accept by date, and that the letter and contract are attached. The note holds no band, no position in band, no score and no other candidate.
- Saves the check and the note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the HR business partner to approve, the offer agrees with the rules; back to the recruiter to correct the offer; a rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Send a letter, record one as sent, make an offer, or tell a candidate anything.
- Change a salary, a start date, a template, a benefit or the probation, or change a figure to make an offer meet a rule.
- Work out a position in band, a margin, a notice end, an earliest start or an accept by date of its own, or mark a row by its own reading.
- Judge a person, or name a motive the records do not show.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the requisition, the grade table's row, the approver's limit, the notice records and the figures of the note, so the workflow reads nothing apart.
- A tool approval policy that auto-approves `save_offer_check`: it saves a draft only. The workflow's own send step, `send_offer_letter`, gets no auto-approval: it runs only after the HR business partner approves.
- The Hiring and onboarding desk, which sends the offer's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step and one approval. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`. Every case offer has a planned send date of 30 Nov 2026 and an accept by date of 7 Dec 2026:

- `OFR-5301`: every rule met, the start date exactly the earliest start; the note names service planner, Tarnwell Services, 29 Dec 2026 and USD 46,000. Proposal: for the HR business partner to approve, the offer agrees with the rules. On approval the letter is recorded as sent by Dorian Elsdon.
- `OFR-5302`: 52,000, over the band and the range and 32,000 over the approver's limit, and the approver drafted the offer: a control point. Proposal: a rule not met.
- `OFR-5303`: a fixed-term template and 3 months' probation on a permanent G4 contract, the salary inside the band. Proposal: back to the recruiter to correct the offer.
- `OFR-5304`: 4 weeks' notice by the application, 8 weeks by the candidate's reply form: disagree. Proposal: the records disagree.
- `OFR-5305`: 13 days' leave on a part-time contract, on which the grade table is silent. Proposal: the rules do not cover it.
- `OFR-5399`: the system holds no such offer. The run ends at the read with the system's own words, and nothing is saved or sent.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The HR business partner approves the offer before the letter is sent, and settles a disagreement between two records. The people who draft and approve the offer set its salary and terms, and the recruiter corrects it. The agent decides nothing, judges no one and changes nothing.
