# Job Requisition Check

Checks a job requisition when it is raised against the requisition rules RQ-1 to RQ-7, one row for each rule, so that the HR business partner starts from a complete picture: the position on the register, the salary range against the grade's band, the approver's limit for the yearly cost, the approver against the requester, the cost centre's headcount the company's people system works out, whether each criterion is job-related, and the leaver a replacement names, each with the system's sentence. A criterion that names a protected trait is a fairness point, and an approver who is also the requester a control point, each in a row of its own, as the record that holds it, accusing no one. It approves no requisition, changes no criterion and opens no vacancy.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A job requisition being raised, or the requisition handed to the desk |
| How people meet it | A job requisition: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the requisition with its criteria, the position from the register with its holder, the grade table's band, the approver's limit, the cost centre's headcount budget and the system's measure of each rule, in one read |
| Changes | Saves a draft requisition check. The draft approves nothing and leaves the requisition in its state |

## What it does

- Reads the requisition, every time. One read gives the requisition as held (the position, the entity and cost centre, the grade it states, the range, the positions asked, the contract type, the reason, the leaver, the requester and approver, the criteria) and what the system worked out: the yearly cost, the margins against the band and the limit, the remaining headcount, each criterion against the list of words that are not job-related, and a standing and a sentence for each rule.
- Writes one row for each rule the system measures, with the system's sentence and its standing as the mark: met, not met, does not apply, disagree, rules silent, fairness point or control point. It judges no row again and works out no margin, cost or headcount.
- Marks a range that tops out exactly on the band's maximum, a yearly cost exactly equal to the approver's limit, and a remaining headcount exactly equal to the positions asked as met. A replacement that names its leaver needs no room.
- Where the requisition and the register give a different grade, shows the range against each band and chooses neither.
- Where the rules hold nothing for the case, such as a cover for a holder on leave, marks the rule rules silent. A holder's leave is given only as the category the people system holds.
- Names each criterion that names a protected trait in a row of its own, marked fairness point, quoting the criterion, and an approver who is also the requester in a row of its own, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; back to the hiring manager to correct the requisition; a rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Approve a requisition, open a vacancy, or change a criterion, a range or the leaver a requisition names.
- Fill in a leaver the requisition does not name.
- Work out a margin, a yearly cost or a headcount of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, name a motive, or say anything of a person's protected traits.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the position, its holder, the band, the approver's limit and the headcount budget, so the workflow reads neither the register nor the rules apart.
- A tool approval policy that auto-approves `save_requisition_check`: it saves a draft only.
- The Hiring and onboarding desk, which sends the requisition's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `REQ-5101`: a replacement whose range tops out exactly on the band's maximum, in a cost centre with no room, which a named leaver does not need. Proposal: every rule met.
- `REQ-5102`: a yearly cost 36,000 over the approver's limit, the requester as the approver named, no room, and a criterion on age: a fairness point and a control point. Proposal: a rule not met.
- `REQ-5103`: a replacement that names no leaver, with a cost exactly on the limit and a criterion of 60 months that is not an age. Proposal: back to the hiring manager to correct the requisition.
- `REQ-5104`: the requisition states G4 and the register gives G3: disagree. Proposal: the records disagree.
- `REQ-5105`: a cover for a holder on "long-term leave": rules silent. Proposal: the rules do not cover it.
- `REQ-5199`: the system holds no such requisition. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The HR business partner reads the check and settles a disagreement between two records. The approver named on the requisition approves it, and the hiring manager corrects it. The agent decides nothing, judges no one and changes nothing.
