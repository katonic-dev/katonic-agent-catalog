# Waiting List Validation

For one service's waiting list, or one entry of it, sets out each open entry's clock start, weeks waited and weeks to breach from the figures of the organisation's access system, with the pauses, the appointments and the last activity that touch the clock, and the one action the waiting list rules WL-1 to WL-8 give. So the waiting list coordinator sees the week's list in one table. A patient the register flags is named in a row of their own. It books, restarts, pauses and removes nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:00, one run for each service with a waiting list, or the waiting list coordinator |
| How people meet it | A waiting list: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's access system: the service's waiting list, or one entry, with each entry's patient, referral, clock start, pauses, appointments and flag, the days and weeks counted, the breach date, the figures by each record or with and without a pause where they differ, the restart figures, the last activity and the action, in one read |
| Changes | Saves a draft validation. The draft books no appointment, sends no letter, restarts no clock and takes no patient off the list |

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

## What you set up

- No model: the workflows have no model step. Code writes every row and line from the access system's fields and sentences.
- The organisation's access system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The list read already gives each patient's flag and every figure, so the workflows read neither the waiting list rules nor the register apart. The list of the services with a waiting list is for setting up the clock's schedules, not for a step. Auto-approve the draft save before the first publish.
- The Patient access and flow desk, which shows the result, if you want to meet the agent through a screen.

## Build it

This agent is two workflows of fixed steps: one for a service's list, which the clock starts, and one for a single entry. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests they answer and how to build them by hand. [`workflow.yaml`](workflow.yaml) gives the triggers, the forms and what to check once the workflows are built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft waiting list validation. For the waiting list coordinator. Not issued.", a seven-column table (the first column is # and the seventh is called Mark and holds the action) with one row for each entry and a row of its own for each flagged patient, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Waiting List Validation" for a service's list and "Waiting List Validation, one entry" for one entry.
- **The forms.** For a service's list, one field, "Service": the service in words, such as orthopaedics. For one entry, one field: the entry's id, such as WLE-6305.
- **What else starts it.** A clock, each Monday at 07:00, one run for each service the access system lists as having a waiting list, each schedule carrying its service. On the simulated organisation's date that is orthopaedics and cardiology.
- **No approval step.** A run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- Orthopaedics: nine entries. `WLE-6301` no action; `WLE-6302`'s breach date is the day of the read, not breached, book before it; `WLE-6303` breached on 16 Nov 2026, and a cancellation by the hospital does not restart its clock; `WLE-6304` has waited 160 calendar days but 110 counted, paused by the patient, no breach; `WLE-6305` missed an appointment with no reason, for the clinician to decide on a restart, and `PAT-1114`'s vulnerability flag takes a row of its own; `WLE-6306` has had no activity for 84 days, a validation letter; `WLE-6307` 83 days, no letter; `WLE-6308`'s clock start and its referral differ; `WLE-6309` has a pause the clinic recorded, rules silent. Proposal: a record to settle first.
- Cardiology: three entries, each no action. Proposal: every entry has an action.
- `WLE-6305` alone: its row and the flag row. Proposal: every entry has an action.
- Neurosurgery: the service table holds no such service. The run ends at the read with the system's own words, and nothing is saved.
- Dermatology: no open entry. The run ends with the system's sentence, and nothing is saved.
- `WLE-6399`: the system holds no such entry. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The waiting list coordinator decides each action: books the appointments, sends the validation letters, changes the list and settles which clock start stands. The clinician decides on a restart of the clock. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
