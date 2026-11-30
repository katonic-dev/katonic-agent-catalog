# Capacity Huddle Summary

For a day, sets out each ward of the hospital in one row, so that the site manager's morning huddle starts from one table: the beds, the beds closed, the occupancy and the beds free by evening, the day's expected discharges and admissions, the patients medically optimised and still in a bed with the reason the records give, and the escalation level the organisation's inpatient system works out under the escalation rules EL-1 to EL-6. A delayed patient the register flags is named in a row of their own. It moves no patient, opens no bed and sets no escalation.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 07:30, for that day, or the site manager |
| How people meet it | A capacity huddle: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's inpatient system: the day's capacity snapshot with each ward's beds, closures, occupied beds, expected discharges and admissions, and what the system worked out (open beds, occupancy, beds free by evening, the level, the figures by each record where two records of a closure differ, the delayed patients, the flags), with the site totals, in one read |
| Changes | Saves a draft huddle summary. The draft opens and closes no bed, moves no patient and sets no level |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the day's snapshot, every time. One read gives every ward, a quiet ward included, with its beds, the beds closed by the bed board, the occupied beds, the expected discharges and admissions and every closure record, and what the system worked out: the open beds, the occupancy to one decimal, the beds free by evening, the level and its sentence, the delayed patients with the days delayed and the reason a record gives, the encounters not counted as delayed, the flags, and the site totals.
- Writes one row for each ward with the system's figures and sentences and its standing as the mark: level 1 to level 4, rules silent for the children's ward, or disagree. It works out no occupancy, no bed free and no level.
- Takes the higher level for an occupancy exactly on a threshold, and keeps a ward with zero beds free by evening below level 4, as the system gives it.
- Lists as delayed only the patients the system lists; an encounter medically optimised on the day of the snapshot, or by a clinician who is not the consultant responsible, is not delayed.
- Where the bed board and another record of a closure differ, shows the figures by each and chooses neither.
- Names a delayed patient with the register's safeguarding or vulnerability flag in a row of their own right after the ward, marked flag on record, with the register's reason.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no ward above level 2; a ward at level 3 or 4; or a record to settle first.

## What it does not do

- Open or close a bed, open escalation beds, move a patient or set an escalation level.
- Give clinical advice or judge whether a patient is fit to leave.
- Work out a figure, a level or a day delayed of its own, or take the day from a clock of its own.
- Choose between two records of a closure.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The summary is a draft for the site manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's inpatient system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The snapshot read already gives every closure record, the delayed patients and their flags, so the agent reads neither the escalation rules, the bed closures nor the register apart.
- The Patient access and flow desk, which sends the day, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_capacity_huddle_summary` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Capacity Huddle Summary".
- **The form.** One field, "Day", not required: the day written as day, short month and year, such as 29 Nov 2026, or left empty for the organisation's day.
- **What a run does.** It is given the message "Prepare the capacity huddle summary for" with the day, the same message the tests send; an empty day is read as the organisation's day. A Tool step reads the day's snapshot, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A clock, each day at 07:30, half an hour after the day's snapshot is taken. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the field empty. The inpatient system reads the snapshot with no day as the organisation's day and names the day it read; the agent uses no clock of its own.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each day test, the draft the organisation holds after each, and one real start by the clock with the field empty.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- 30 Nov 2026: Kestrel 89.3%, level 2, with `ENC-7130` delayed 2 days and `ENC-7104` not counted. Heron 95.8% with 0 beds free by evening: level 3, not level 4; `PAT-1122`'s flag takes a row of its own. Plover 85.0%, exactly on the threshold: level 2. Tern, the children's ward: rules silent. Curlew: the bed board and the infection prevention record differ on two beds: disagree. 108 of 130 beds occupied. Proposal: a record to settle first.
- 29 Nov 2026: Kestrel 96.4% and 2 beds short by evening: level 4. Proposal: a ward at level 3 or 4.
- 28 Nov 2026: Kestrel 92.0% of 25 open beds with three closed for a ceiling repair: level 3. Proposal: a ward at level 3 or 4.
- 27 Nov 2026: no ward above level 2 and no flagged delayed patient. Proposal: no ward above level 2.
- No day, as the clock's run sends it: the snapshot of the organisation's day, 30 Nov 2026, as above.
- 1 Dec 2026: no snapshot held. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The site manager decides on beds, moves and escalation, and settles which record of a closure stands. The consultant responsible decides discharge. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
