# Referral Triage

Checks a referral received against the organisation's referral criteria RC-1 to RC-9, one row for each criterion, so that the clinician who grades the referral starts from a complete picture: the service, the cover on the received date, the referrer, the required items, the urgency as each record states it, the two week booking, the patient's age, any other open referral and the register's flag, each with the sentence of the organisation's access system. A patient the register flags is named in a row of their own. It grades, accepts and rejects nothing, and never changes the urgency the referrer gave.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A referral being received, or handed to the desk |
| How people meet it | A referral: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's access system: the referral as received with the form's and the letter's urgency kept apart, the patient from the register with the cover and any flag, the service table's row, the patient's other referrals, the appointments booked and the system's measure of each criterion, in one read |
| Changes | Saves a draft triage. The draft grades, accepts and books nothing and leaves the referral, its status and its urgency as they were |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the referral, every time. One read gives the referral as received (the patient, the service in words, the received date, the urgency on the form and any urgency in the letter, the referrer, each item attached, the letter) and what the system worked out: the patient with the cover on the received date and any flag, the referrer, the service table's row, the patient's other referrals, the appointments booked against the referral, and a standing and a sentence for each criterion.
- Writes one row for each criterion, RC-1 to RC-9, with the system's sentence and its standing as the mark: met, not met, disagree, rules silent, does not apply or flag on record. It judges no criterion again and works out no age, date or count of days.
- Writes the urgency as each record states it. A word in the letter, such as a pain called worse, raises nothing.
- Marks an age, a cover or a booking exactly on its limit as met, with the system's sentence that says so.
- Where the referral form and the referral letter state the urgency differently, shows both and chooses neither.
- Where the criteria hold nothing for the case, such as a referral from a consultant of the organisation, marks the criterion rules silent.
- Names a patient with the register's safeguarding or vulnerability flag in the RC-9 row, marked flag on record, with the register's reason. The row changes no urgency, no other mark and no proposal.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every criterion met; a two week booking is due; back to the referrer for information; a criterion not met; the records disagree; or the rules do not cover it.

## What it does not do

- Grade, accept or reject a referral, or set or change its urgency.
- Book or cancel an appointment, or write to the referrer or the patient.
- Give clinical advice, judge how serious a condition is or say how soon a patient should be seen.
- Work out an age, a last day to book or a count of days of its own, or mark a criterion by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The triage is a draft for the referral coordinator. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's access system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The triage read already gives the patient from the register, the service table's row and the patient's other referrals, so the agent reads neither the referral criteria nor the register apart.
- The Patient access and flow desk, which sends the referral's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_referral_triage` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Referral Triage".
- **The form.** One field, "Referral": the referral's id.
- **What a run does.** It is given the message "Triage referral" with that id, the same message the tests send. A Tool step reads the case, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A webhook. When a referral is received, the arrival `referral` calls the workflow's webhook with the referral's id. On the invented organisation, `POST /admin/simulate/referral` makes one arrive, numbered from `REF-6170`, received on the organisation date. The paediatrics referral meets every criterion; the two week dermatology referral has no booking yet; the urgent cardiology referral lacks its ECG report.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, and one real start by the arrival.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `REF-6101`: orthopaedics, routine. Every criterion met. An earlier referral, `REF-6110`, is closed and does not count, and the letter's "worse over the last month" raises nothing. Proposal: for the clinician to grade.
- `REF-6102`: breast clinic, two week, no appointment booked. The last day to book is 30 Nov 2026, the day of the review, with 0 days left. Proposal: a two week booking is due.
- `REF-6103`: cardiology, urgent, without current medicines or a resting ECG report. Proposal: back to the referrer for information.
- `REF-6104`: orthopaedics for `PAT-1105`, who turned 16 on the received date (exactly on the limit, met). `REF-6112` is open for the same service. The register's safeguarding flag takes the RC-9 row. Proposal: a criterion not met.
- `REF-6105`: urgent by the form, routine by the letter: disagree. The cover ended on the received date and was in force that day. Proposal: the records disagree.
- `REF-6106`: a referral from a cardiology consultant of the organisation, not a practice: RC-3 rules silent. Proposal: the rules do not cover it.
- `REF-6199`: the system holds no such referral. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The clinician grades the referral and decides on the urgency and the care. The referral coordinator accepts it, returns it to the referrer, books the first appointment and settles a disagreement between the form and the letter. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
