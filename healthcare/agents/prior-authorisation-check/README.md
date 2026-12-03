# Prior Authorisation Check

For a procedure booked that may need the payer's prior authorisation, checks the request against the payer's rules PR-1 to PR-9, one row for each rule as the organisation's revenue system measures it, so that the authorisation officer decides from a complete picture: the coverage on the planned date, whether authorisation is needed, not needed or already satisfied, each document the payer asks for with complete, incomplete or missing, whether the referral and the request name the same procedure, the authorised window, the units against the payer's limit, a patient who pays for themselves and a request the payer has pended. A patient the register flags is named in a row of their own. It sends no request, decides none, and never writes that a request is refused.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A procedure being booked that may need the payer's authorisation, or handed to the desk |
| How people meet it | A prior authorisation: the Revenue cycle desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's revenue system: the request with its documents and the payer's replies, the patient from the register with any flag, the coverage on the planned date, the referral, the approvals on file and the system's measure of each payer rule, in one read |
| Changes | Saves a draft check. The draft sends nothing to a payer and leaves the request and its status as they were |

## What it does

- Reads the request, every time. One read gives the request as held (the patient, the payer, the procedure, the units asked, the planned date, the referral, the clinic, each document held and the payer's replies) and what the system worked out: the patient with any flag, the coverage with whether it is active on the planned date, the referral's procedure code, the approvals on file with their window and the units left, each document the payer asks for with its state, and a standing and a sentence for each rule.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, not met, needed, not needed, satisfied, complete, incomplete, missing, pended, disagree, rules silent, recorded or does not apply. It judges no rule again and works out no date, count or units left.
- Lists each document the payer asks for, by name, with its kind and its state.
- Marks a coverage on its last day and units equal to the payer's limit as met, with the system's sentence that says so.
- Sets out a request the payer has pended with what the payer asked for, and writes that it stays open.
- Where the referral and the request name different procedures, shows both and chooses neither.
- Where the payer's rules hold no entry for the procedure, marks the rule rules silent.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked recorded, with the register's reason. The row changes no proposal.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to send; back to the clinic for documents; not needed; the records disagree; or the rules are silent.

## What it does not do

- Send a request to a payer, decide one, or change a request or its status.
- Write that a request is denied or refused.
- Give clinical advice, or say whether a patient needs a procedure.
- Work out a date, a count of days or the units left, or mark a rule by its own reading.
- Judge a person, or name a cause or a risk the records do not show.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the revenue system's fields and sentences.
- The organisation's revenue system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the patient from the register, the coverage, the referral and the approvals on file, so the workflow reads neither the payers' rules nor the register apart. Auto-approve the draft save before the first publish.
- The Revenue cycle desk, which shows the result, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft prior authorisation check. For the authorisation officer. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each measure and a row of its own for a flagged patient, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Prior Authorisation Check".
- **The form.** One field, "Prior authorisation request": the request's id.
- **What else starts it.** A webhook. When a procedure is booked that may need authorisation, the arrival `procedure-booked` calls the workflow's webhook with the request's id. On the simulated organisation, `POST /admin/simulate/procedure-booked` makes one arrive, numbered from `PA-8170`, booked on the organisation date. The knee joint replacement with every document held is ready to send; the gastroscopy without its specialist assessment goes back to the clinic; the two physiotherapy sessions are satisfied by an earlier approval.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `PA-8101`: a knee joint replacement with Harbourline Health Insurance. Coverage active, authorisation needed, four documents complete, the referral agrees, 1 unit within the limit of 1. Proposal: ready to send.
- `PA-8102`: 10 physiotherapy sessions. The payer pended the request on 26 Nov 2026 and asked for a signed physiotherapy assessment; the request stays open. The planned date is the coverage's last day (active), and 10 sessions are exactly the limit (within it). Proposal: back to the clinic for documents.
- `PA-8103`: 4 physiotherapy sessions, satisfied by the earlier approval `PA-8113`, which has 5 sessions left and covers the planned date. Proposal: not needed.
- `PA-8104`: a cataract operation for `PAT-1153`, who pays for themselves. No payer rule applies. The register's vulnerability flag takes a row of its own. Proposal: not needed.
- `PA-8105`: the referral names a gastroscopy, the request a colonoscopy: disagree. Proposal: the records disagree.
- `PA-8106`: a sleep study the payer's rules hold no entry for: rules silent. Proposal: the rules are silent.
- `PA-8115`: a second block of sessions planned one day after the coverage's last day: coverage not active. Proposal: back to the clinic for documents.
- `PA-8199`: the system holds no such request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The authorisation officer decides whether a request goes to the payer and sends it, settles a disagreement between the referral and the request with the clinic, and decides how to deal with a procedure the payer's rules are silent on. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
