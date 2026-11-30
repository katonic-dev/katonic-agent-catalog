# Job Requisition Check

Checks a job requisition when it is raised against the requisition rules RQ-1 to RQ-7, one row for each rule, so that the HR business partner starts from a complete picture: the position on the register, the salary range against the grade's band, the approver's limit for the yearly cost, the approver against the requester, the cost centre's headcount the company's people system works out, whether each criterion is job-related, and the leaver a replacement names, each with the system's sentence. A criterion that names a protected trait is a fairness point, and an approver who is also the requester a control point, each in a row of its own, as the record that holds it, accusing no one. It approves no requisition, changes no criterion and opens no vacancy.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A job requisition being raised, or the requisition handed to the desk |
| How people meet it | A job requisition: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the requisition with its criteria, the position from the register with its holder, the grade table's band, the approver's limit, the cost centre's headcount budget and the system's measure of each rule, in one read |
| Changes | Saves a draft requisition check. The draft approves nothing and leaves the requisition in its state |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The check is a draft for the HR business partner. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the position, its holder, the band, the approver's limit and the headcount budget, so the agent reads neither the register nor the rules apart.
- The Hiring and onboarding desk, which sends the requisition's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_requisition_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft requisition check. For the HR business partner. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Rule cell is never a dash) with one row for each rule, fairness point and control point, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Job Requisition Check (automation)".
- **The form.** One field, "Job requisition": the requisition's id.
- **What a run does.** One work step hands the agent the message "Check job requisition" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a requisition is raised, the arrival `requisition-raised` calls the workflow's webhook with the requisition's id. On the invented company, `POST /admin/simulate/requisition-raised` makes one arrive, numbered from `REQ-5170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `REQ-5101`: a replacement whose range tops out exactly on the band's maximum, in a cost centre with no room, which a named leaver does not need. Proposal: every rule met.
- `REQ-5102`: a yearly cost 36,000 over the approver's limit, the requester as the approver named, no room, and a criterion on age: a fairness point and a control point. Proposal: a rule not met.
- `REQ-5103`: a replacement that names no leaver, with a cost exactly on the limit and a criterion of 60 months that is not an age. Proposal: back to the hiring manager to correct the requisition.
- `REQ-5104`: the requisition states G4 and the register gives G3: disagree. Proposal: the records disagree.
- `REQ-5105`: a cover for a holder on "long-term leave": rules silent. Proposal: the rules do not cover it.
- `REQ-5199`: the system holds no such requisition. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The HR business partner reads the check and settles a disagreement between two records. The approver named on the requisition approves it, and the hiring manager corrects it. The agent decides nothing, judges no one and changes nothing.
