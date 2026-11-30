# Clinical Audit Sample Check

For an audit sample marked ready for checking, sets out each sampled record against each audit standard with the result the organisation's quality system sets (compliant, not compliant, missing, unclear, not applicable), and each standard's percentage against its target as the system works it out, against the audit standards AS-1 to AS-9. So the clinical audit lead sees the month's sample in one table. A preliminary document is not final and proves nothing either way. A patient the register flags is named in a row of their own. It passes and fails nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first working day of each month at 07:00, one run for each sample marked ready for checking, or the clinical audit lead |
| How people meet it | An audit sample: the Quality and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's quality system: the sample with its sampled records and their documents, each preliminary, final or amended, the patients from the register with any flag, the result of each record against each standard with its figure, and each standard's percentage against its target, in one read |
| Changes | Saves a draft check. The draft passes and fails nothing and leaves the sample and its state as they were |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the sample, every time. One read gives the sample as held (the audit, the ward or clinic, the day drawn and the day marked ready, and each sampled record with its patient and its documents, each with its state, who authenticated it, its date and time and what it holds) and what the system worked out: the patients with any flag, the result of each record against each standard with the figure it turns on, each standard's percentage against its target, the rows of the table in order, and the proposal the rules give.
- Writes, for each standard, one row for each result that occurs, with the records that have it written in full with their patients, and one row with the standard's percentage against its target. The marks are the system's: compliant, not compliant, missing, unclear, not applicable, target met, target not met, disagree or rules silent. It judges no result again and works out no percentage, gap or count.
- Keeps a figure exactly on its limit as the system does: a gap of exactly 12 hours, a reconciliation at exactly 24 hours and a percentage exactly on its target keep the standard.
- Marks a result unclear where the only document is preliminary: it proves neither way, and the percentage may change when the document is final.
- Leaves out of the percentage a record the standard does not reach, such as a procedure cancelled before it took place.
- Where two records give different figures for the same item, shows the result and the percentage by each and chooses neither.
- Where the standards hold nothing for a record, such as a consent form signed for the patient by her attorney, marks it rules silent and says the percentage cannot be told.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked recorded, with the register's reason. The row changes no result and no proposal.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every standard on or above target; a standard below target; back to the ward, a document not final; the records disagree; or the standards are silent.

## What it does not do

- Pass or fail a ward, a sample or a standard, or say what the results mean.
- Read a preliminary document as proof either way.
- Give clinical advice, or say whether a patient was harmed or what a patient's medicines should be.
- Work out a percentage, a length of time or a count of its own.
- Judge a person.
- Guarantee the same words on every run. The check is a draft for the clinical audit lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the patients from the register and the words of the standards, so the agent reads neither the register nor the audit standards apart. The list of samples ready for checking is read by the workflow's clock, not by the agent.
- The Quality and compliance desk, which sends the sample's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_audit_check` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Clinical Audit Sample Check".
- **The form.** One field, "Audit sample": the sample's id.
- **What a run does.** It is given the message "Check audit sample" with that id, the same message the tests send. A Tool step reads the case, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A clock on the first working day of each month at 07:00: the first day of the month that is not a Saturday, a Sunday or a holiday of Meridia. The clock reads the quality system's list of samples ready for checking, whose answer also says whether the day is a first working day, and starts one run for each sample. On the invented organisation 30 Nov 2026 is not a first working day; the next run, on 1 Dec 2026, starts `AUD-9201` to `AUD-9205`. `AUD-9212`, drawn and not marked ready, is not started.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, and one real start by the clock.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `AUD-9201`: consent on Osprey Ward. One form missing, one risks section blank, one cancelled procedure left out. AS-1 80.0%, AS-2 60.0%, AS-3 80.0%, each against 95%. Proposal: a standard below target.
- `AUD-9202`: observations on Kestrel Ward. A longest gap of exactly 12 h 00 keeps AS-4; an escalation recorded only in a preliminary note is unclear. Proposal: back to the ward, a document not final.
- `AUD-9203`: medicines reconciliation on Heron Ward. A reconciliation at exactly 24 h 00 keeps AS-6, and 80.0% against 80% meets the target. A row of its own for `PAT-1186`, whose register flag is a vulnerability. Proposal: every standard on or above target.
- `AUD-9204`: medicines reconciliation on Curlew Ward. The pharmacy system and the ward's electronic record give two completion times for one record: 100.0% by one, 75.0% by the other. Proposal: the records disagree.
- `AUD-9205`: consent at Northgate Clinic. A form signed for the patient by her registered attorney: AS-3 rules silent, its percentage cannot be told. A row of its own for `PAT-1190`. Proposal: the standards are silent.
- `AUD-9299`: the system holds no such sample. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The clinical audit lead decides what the results mean and reports them, and settles two records that disagree. The ward finishes a document that is not final. The agent decides nothing, passes and fails nothing, judges no one, gives no clinical advice and changes nothing.
