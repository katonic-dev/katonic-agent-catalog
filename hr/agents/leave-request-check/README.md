# Leave Request Check

Checks a leave request when it is submitted against its leave type and the leave rules LR-1 to LR-8, one row for each rule, so that the line manager decides from a complete picture: the days counted on the employee's work week with each public holiday named and left out, the balance after the request, the notice, the longest run, the evidence as a category, the block days with the approvers a block list names, the team's cover on each day and the approver named, each with the system's sentence. Evidence is given only as the category the company's people system holds, and a note withheld as holding personal details is a personal data point in a row of its own. It approves, refuses and changes no leave.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A leave request being submitted, or the request handed to the desk |
| How people meet it | A leave request: the Pay and time desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the request with the employee and the work week, the leave type, the leave record, the team and its approved leave, the block lists, the time sheet days and the system's measure of each rule, in one read |
| Changes | Saves a draft leave request check. The draft approves nothing and leaves the request in its state |

## What it does

- Reads the leave request, every time. One read gives the request as held (the employee, the leave type, the first and last day, when it was submitted, the approver named, the evidence as its category) and what the system worked out: the days counted with each public holiday named, the balance before and after, the notice in working days, the run, the block days, the members at work on each day, and a standing and a sentence for each rule.
- Writes one row for each rule the system measures, with the system's sentence and its standing as the mark: met, not met, does not apply, disagree, rules silent or personal data point. It judges no row again and counts no day, balance or member at work.
- Marks a balance below zero that stays inside what annual leave allows, and a team exactly at its minimum on a day, as met.
- Leaves a public holiday inside a request out of the count and names it, as the system does.
- Where the leave request and a time sheet give a different count of days, shows each count after its record and chooses neither.
- Where the rules hold nothing for the case, such as a part-time contract's annual leave, marks the rule rules silent and works out no balance from a guess.
- Gives evidence only as its category, and names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; back to the employee for the evidence the leave type asks; a rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Approve, refuse or change a leave request, or move its days.
- Count days, a balance or members at work of its own, or mark a row by its own reading.
- Say what evidence or a note says, who a dependant is or why leave is needed.
- Use, guess or give age, family, health or any other protected trait, or judge a person.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the employee, the leave type, the leave record, the team, the block lists and the time sheet days, so the workflow reads neither the register nor the rules apart.
- A tool approval policy that auto-approves `save_leave_request_check`: it saves a draft only.
- The Pay and time desk, which sends the request's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LV-5501`: annual leave that takes the balance to minus 2.0, inside the minus 3.0 the type allows, with the team exactly at its minimum on two days. Proposal: every rule met.
- `LV-5502`: three days on the warehouse's block list with an approver the list does not name, and one day short of cover. Proposal: a rule not met.
- `LV-5503`: sick leave over Charter Day, 5 working days by the request and 4 by a time sheet that shows a day worked, and a note withheld. Proposal: the records disagree.
- `LV-5504`: family care leave of 3 working days without the statement of the need, given only as its category. Proposal: back to the employee for the evidence the leave type asks.
- `LV-5505`: a part-time contract's annual leave, on which the grade table says nothing: rules silent. Proposal: the rules do not cover it.
- `LV-5599`: the system holds no such request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The line manager reads the check and settles a disagreement between two records. The line manager, or the approver a block list names, decides on the leave, and the employee changes the request or supplies what it lacks. The agent decides nothing, judges no one and changes nothing.
