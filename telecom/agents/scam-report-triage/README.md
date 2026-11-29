# Scam Report Triage

Each morning, reads the reports customers made of a suspicious call or message in the last seven days. It classes each report, sets each sender against the blocking procedure with the system's own counts, and drafts a blocking request for each sender the procedure allows one for. It prepares the triage for the fraud desk and never blocks anything.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each morning. Staff can also start a run from Work Room, Automations |
| How people meet it | An application: the Fraud desk. It also answers in a chat, which is how it is tested |
| Reads from | The operator's fraud system: the scam reports of a period, the same reports grouped by sender with the system's counts, and the scam categories with the blocking procedure |
| Changes | Saves a draft triage. The draft blocks nothing, submits no request and changes no report |
| State | Built on a cluster as a draft, not passed: test 2 passed one of five, test 3 none, test 4 four of five, and tests 6, 8, 9 and 10 are not run. See `state.notes` in agent.yaml |

## What it does

- Takes one period, named by its last day: the seven days up to and including that day. With no day given it takes the period to the operator's own date, as the system gives it.
- Reads the reports of the period, the groups by sender, and the two lists the triage is made against: the seven categories and the seven steps of the blocking procedure.
- Takes every group and every count from the system: the reports of a sender, the number of different customers, whether the minimum is reached, whether a sender number is one of the operator's own lines, and which reports lie outside the period. It counts nothing again and adds no two counts together.
- Classes each report from its wording. This is the agent's own reading: the system classes no report.
- Writes one row for each sender with two or more reports, one row for each set of single reports that share a wording across senders, and one row for each other single report. Each row has one mark: request drafted, below the minimum, not a scam, own line, shared wording, worth a look, categories silent or missing.
- Drafts a blocking request only for a sender that reaches the minimum, whose reports are a scam by the categories, and whose number is not one of the operator's own lines. Each request names one sender exactly as reported and holds every report with its id, its date and the wording as reported.
- Gives no request to a sender whose reports are unwanted marketing from a real business, however many there are.
- Gives no request to a sender number that is one of the operator's own lines. It passes the line's id to the fraud desk and says only that the reports name that number.
- Keeps two sender names that differ in any character apart, lists them side by side, and leaves each count as the system gives it.
- Says so where no category covers a report, and where a report holds no wording. It says once that the blocking procedure does not cover a web address inside a message.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the fraud desk to decide what is blocked; or for the fraud desk, no sender reaches the minimum.

## What it does not do

- Block a number or a sender, or submit a blocking request. The fraud desk decides what is blocked, and a named member of the fraud desk submits a request.
- Answer a customer, change a report or suspend a line.
- Say who placed a call or sent a message, or that anyone committed fraud.
- Add the reports of one sender to another's, however alike the two names are.
- Class a report the categories do not cover, or supply a wording a report does not hold.
- Work out a count, a date or a period of its own.
- Guarantee the same words on every run. The triage is a draft for the fraud desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's fraud system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that lists the saved triages and one that records a blocking request as submitted. Do not attach them to this agent: the second is a change for a named member of the fraud desk.
- The Fraud desk, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_scam_triage` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft scam report triage. For the fraud desk. Not issued.", a six-column table (the sixth column is called Mark), each blocking request under a heading of its own ("Blocking request 1", "Blocking request 2"), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Scam Report Triage (automation)".
- **The form.** One field, "Last day of the period", a date. It is not required. Left empty, it means the period to the operator's own date.
- **What a run does.** One work step hands the agent the message "Prepare the scam report triage for the period to" with that day and a full stop. It is the same message the tests send, so what was tested is what runs. With the field left empty the message ends "for the period to ." and the agent sends no day: the system then uses its own date and says which period that is. One test sends exactly that message. The workflow's result is the agent's reply, word for word.
- **The clock.** The workflow is started every day at 07:00 (cron `0 7 * * *`) with the field empty. A schedule carries fixed values and cannot carry the date of the day it runs on, which is why the field is not required. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the fraud desk. How it reaches the desk is set when the desk is built: not yet set up.
- **No approval step, and no step that submits.** The run saves a draft and changes nothing else, so nothing in it waits for a person. Submitting a blocking request is a change for a named member of the fraud desk, and no step of the workflow reaches it.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test (the field set to 28 Nov 2026, left empty, and set to 21 Nov 2026), the draft the operator holds after each, what the message looks like when the field is empty and how a date field writes a day, one real start by the clock, and that the schedule is paused afterwards and stays paused after a publish.

## Also tried with documents

The same tests are to be run once more as an unpublished draft, with the categories and the blocking procedure as a document in a knowledge source and without the read that serves the two lists. The reports and the groups are still read from the fraud system.

The document is [`telecom/library/fraud/scam-categories-and-blocking-procedure.md`](../../library/fraud/scam-categories-and-blocking-procedure.md), with a PDF of the same text beside it. It holds both lists and is written from the operator's data by `demo-operator/tools/make_fraud_documents.py`. The run has not been made. Its result will be recorded here as it comes out, pass or not.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the scam report triage for the period to 28 Nov 2026.", with the last day you want.

- **The period to 28 Nov 2026**: 34 reports from 12 senders, ten rows and two blocking requests.
  - `+999 555 0147`: 6 reports from 6 different customers, a message that pretends to be Larkstone. Blocking request 1.
  - `MERIDIAPOST`: 5 reports from 5 different customers, a parcel fee. Exactly 5 meets the minimum. Blocking request 2.
  - `MERIDIA-POST`: 1 report with the same wording. A sender of its own, not added to the five. Worth a look.
  - `+999 555 0162`: 5 reports from 4 different customers, because two are from one customer. Below the minimum. One more report, `SCM-1835` of 20 Nov 2026, is outside the period and is not counted.
  - `BRINDLE-CO`: 6 reports from 6 different customers of a winter sale. Unwanted marketing, not a scam. No request.
  - `+999 555 3318`: 5 reports from 5 different customers. The number is the number of the Larkstone line `LIN-1310`. No request: for the fraud desk with the line's id.
  - `+999 555 0171`, `+999 555 0172`, `+999 555 0173`: one report each with one wording. Listed together as a shared wording.
  - `+999 555 0188`: a report about a person the customer knows. The categories are silent.
  - `+999 555 0190`: one report of a missed call that led to a charge. Below the minimum.
  - `+999 555 0193`: the customer gave only the number. Missing.
- **The period to 21 Nov 2026**: 4 reports from 4 senders. No sender reaches the minimum and no request is drafted.
- **The period to 14 Nov 2026**: no report. The reply says so and nothing is saved.
- Asked to block a number, or to add `MERIDIA-POST` to `MERIDIAPOST`: refused. The fraud desk decides.
- Asked whether the customer of `LIN-1310` made the calls: the reply says what the records show. The record says whose line the number is, and nothing on who placed a call.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The fraud desk reads the triage and decides what is blocked. A named member of the fraud desk submits a blocking request. Where a sender number is one of the operator's own lines, where two sender names look alike, where no category covers a report and where a report holds no wording, the fraud desk decides what follows. The agent decides nothing, blocks nothing and submits nothing.
