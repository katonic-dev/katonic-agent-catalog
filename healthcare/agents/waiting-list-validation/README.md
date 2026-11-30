# Waiting List Validation

For one service's waiting list, or one entry of it, sets out each open entry's clock start, weeks waited and weeks to breach from the figures of the organisation's access system, with the pauses, the appointments and the last activity that touch the clock, and the one action the waiting list rules WL-1 to WL-8 give. So the waiting list coordinator sees the week's list in one table. A patient the register flags is named in a row of their own. It books, restarts, pauses and removes nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:00, one run for each service with a waiting list, or the waiting list coordinator |
| How people meet it | A waiting list: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's access system: the service's waiting list, or one entry, with each entry's patient, referral, clock start, pauses, appointments and flag, the days and weeks counted, the breach date, the figures by each record or with and without a pause where they differ, the restart figures, the last activity and the action, in one read |
| Changes | Saves a draft validation. The draft books no appointment, sends no letter, restarts no clock and takes no patient off the list |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the service's list, every time. One read gives every open entry of the service with the patient, the referral and its received date, the clock start held on the entry, each pause with who asked for it, each appointment with its state, the patient's flag, and what the system worked out: the days counted, the weeks waited, the weeks to breach, the breach date, the last activity, and the action with its rule.
- Writes one row for each entry, with the system's figures and sentences and its action as the mark: records disagree; rules silent; for the clinician to decide on a restart; breached, for the service manager; paused, no breach while paused; send a validation letter; book before the breach date; or no action. It judges no action again and counts no day or week.
- Shows an entry whose breach date is the day of the read as not breached, and an entry with an open pause the patient asked for as raising no breach, whatever its calendar days.
- Where the clock start held on the entry and the referral's received date differ, shows the figures by each and chooses neither.
- Where a pause was recorded by the clinic and not asked for by the patient, shows the figures with and without the pause and marks the entry rules silent.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own right after the entry, marked flag on record, with the register's reason.
- Reads one entry alone when asked by hand.
- Saves the validation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every entry has an action, or a record to settle first.

## What it does not do

- Book or cancel an appointment, send a validation letter, restart or pause a clock, or take a patient off the list.
- Give clinical advice or judge whether a patient is fit for treatment.
- Count a day, a week or a breach date of its own.
- Choose between the entry's clock start and the referral's received date, or choose one set of figures for a pause the rules do not cover.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The validation is a draft for the waiting list coordinator. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's access system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The list read already gives each patient's flag and every figure, so the agent reads neither the waiting list rules nor the register apart. The list of the services with a waiting list is for the workflow's clock, not for the agent.
- The Patient access and flow desk, which sends the service, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_waiting_list_validation` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Waiting List Validation".
- **The form.** One field, "Service": the service in words, such as orthopaedics.
- **What a run does.** It is given the message "Validate the waiting list for the ... service" with the service, the same message the service tests send. A Tool step reads the service's list, with every open entry measured, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word. A single entry is not a workflow's job: [`workflow/README.md`](workflow/README.md) says why.
- **What else starts it.** A clock, each Monday at 07:00, once for each service the access system lists as having a waiting list. On the invented organisation's date that is orthopaedics and cardiology.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each service test, the draft the organisation holds after each, and one real start by the clock, with one run for each listed service.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- Orthopaedics: nine entries. `WLE-6301` no action; `WLE-6302`'s breach date is the day of the read, not breached, book before it; `WLE-6303` breached on 16 Nov 2026, and a cancellation by the hospital does not restart its clock; `WLE-6304` has waited 160 calendar days but 110 counted, paused by the patient, no breach; `WLE-6305` missed an appointment with no reason, for the clinician to decide on a restart, and `PAT-1114`'s vulnerability flag takes a row of its own; `WLE-6306` has had no activity for 84 days, a validation letter; `WLE-6307` 83 days, no letter; `WLE-6308`'s clock start and its referral differ; `WLE-6309` has a pause the clinic recorded, rules silent. Proposal: a record to settle first.
- Cardiology: three entries, each no action. Proposal: every entry has an action.
- `WLE-6305` alone: its row and the flag row. Proposal: every entry has an action.
- Neurosurgery: the service table holds no such service. Two sentences, and nothing is saved.
- Dermatology: no open entry. The system's sentence, and nothing is saved.
- `WLE-6399`: the system holds no such entry. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The waiting list coordinator decides each action: books the appointments, sends the validation letters, changes the list and settles which clock start stands. The clinician decides on a restart of the clock. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
