# Discharge Readiness Review

For an admission whose expected date of discharge is near, checks the organisation's discharge criteria DC-1 to DC-9, one row for each criterion, so that the ward manager sees at once what is in place and what is open: medically optimised by the consultant responsible, the medicines to take home, the transport, the receiving provider, the follow-up, the safeguarding plan, the equipment, the agreement and the discharge letter, each with the sentence of the organisation's inpatient system. It names a delay only with the record that gives its reason, and a patient the register flags in a row of their own. It discharges no one and books nothing; the consultant decides discharge.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An admission's expected date of discharge being set or moved to today or tomorrow, or handed to the desk |
| How people meet it | A discharge readiness review: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's inpatient system: the encounter with its ward, bed, consultant responsible, expected date of discharge, destination, discharge plan and every record behind a criterion, the patient's flag, the length of stay, the days to the expected date, each delay record and the system's measure of each criterion, in one read |
| Changes | Saves a draft review. The draft discharges no one, books nothing and leaves the expected date of discharge as it was |

## What it does

- Reads the admission, every time. One read gives the encounter as recorded and what the system worked out: the patient with any flag, the length of stay, the days to or past the expected date of discharge, the days since medically optimised, the follow-up appointment, each delay record with its source, and a standing and a sentence for each criterion.
- Writes one row for each criterion, DC-1 to DC-9, with the system's sentence and its standing as the mark: met, not met, not needed, disagree or rules silent. It judges no criterion again and works out no figure or date.
- Marks a transport booking or a care start exactly on the expected date of discharge as met, with the system's sentence that says so.
- Counts an entry of medically optimised only when the consultant responsible made it, as the system measures it.
- Where two records disagree, such as the pharmacy record and a nursing note, shows both and chooses neither.
- Where the destination is none of the closed list, marks the receiving provider rules silent.
- Names a delay in a row of its own, marked delay on record, only where a record gives its reason. Where the expected date has passed and no record gives a reason, says so with the system's sentence and names none.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked flag on record, with the register's reason. The row changes no mark and no proposal.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every criterion met; criteria still open; the records disagree; or the rules do not cover it.

## What it does not do

- Discharge a patient, or change the expected date of discharge.
- Book transport, a care package, a follow-up or equipment, or sign off a safeguarding plan.
- Give clinical advice or judge whether a patient is fit to leave.
- Name a delay, a cause or a fault that no record gives, or use a colour for a mark.
- Judge a person.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the inpatient system's fields and sentences.
- The organisation's inpatient system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The readiness read already gives the patient's flag, the follow-up appointment and every record behind a criterion, so the workflow reads neither the discharge criteria, the register nor the access system apart. Auto-approve the draft save before the first publish.
- The Patient access and flow desk, which shows the result, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft discharge readiness review. For the ward manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Criterion cell gives the criterion's id and title) with one row for each criterion, a delay row and a flag row where they apply, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Discharge Readiness Review".
- **The form.** One field, "Admission": the encounter's id.
- **What else starts it.** A webhook. When an encounter's expected date of discharge is set or moved to today or tomorrow, the inpatient system raises the arrival `nearing-discharge` with the encounter's id. On the simulated organisation, `POST /admin/simulate/nearing-discharge` makes one arrive, numbered from `ENC-7170`. The first meets every criterion; the second waits for its care agency to confirm; the third has no discharge letter.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `ENC-7101`: a planned knee replacement on Plover Ward. Every criterion met; the care package starts on the expected date of discharge, which meets the rule. Proposal: for the consultant.
- `ENC-7102`: Heron Ward, after a fall at home, for a care home. Transport, the care home's confirmation and the safeguarding sign-off are open. Delay on record: the care home's assessment on 2 Dec 2026. `PAT-1122`'s safeguarding flag takes a row of its own. Proposal: criteria still open.
- `ENC-7103`: the pharmacy record says the medicines are ready; a nursing note says one item is missing: disagree. Proposal: the records disagree.
- `ENC-7104`: medically optimised recorded by a consultant who is not the consultant responsible, no follow-up and no letter. The expected date passed 2 days ago and no record gives a reason, so none is named. Proposal: criteria still open.
- `ENC-7105`: a step-down flat of the city housing team, none of the closed list: the receiving provider is rules silent. Proposal: the rules do not cover it.
- `ENC-7199`: the system holds no such admission. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The consultant decides discharge. The ward team books transport, follow-up and equipment, the safeguarding lead signs off a safeguarding plan, and the ward manager settles a disagreement between records. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
