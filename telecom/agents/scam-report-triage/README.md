# Scam Report Triage

Each morning, reads the reports customers made of a suspicious call or message in the last seven days. A model reads the wordings the customers gave, classes each report with the words it rests on, and says for each sender why it is or is not put up for a blocking request. Code sets each sender against the blocking procedure with the system's own counts, and drafts a blocking request for each sender the procedure allows one for. It prepares the triage for the fraud desk and never blocks anything.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each morning, for the period to the operator's own date. Staff can also start it from Work Room, Automations, for a period they name by its last day |
| How people meet it | An application: the Fraud desk. The run's result is the triage the desk reads |
| Reads from | The operator's fraud system: the scam reports of a period, the same reports grouped by sender with the system's counts, the group of one sender, and the scam categories with the blocking procedure |
| Changes | Saves a draft triage. The draft blocks nothing, submits no request and changes no report |

## What it does

- Takes one period, named by its last day: the seven days up to and including that day. With no day given it takes the period to the operator's own date, as the system gives it.
- Reads the reports of the period, the groups by sender, and the two lists the triage is made against: the seven categories and the seven steps of the blocking procedure.
- Takes every group and every count from the system, in the system's words: the reports of a sender, the number of different customers, whether the minimum is reached, whether a sender number is one of the operator's own lines, and which reports lie outside the period. It counts nothing again and adds no two counts together.
- Hands the reading of the wordings to a model agent, the scam reader. It reads the reports of the period and chooses what else to read: the group of a sender, and the two lists. It classes each report in one category of the list, or says the categories are silent, with the words of the wording it rests on, and says in a sentence of its own why each sender is or is not put up for a blocking request. The system classes no report. Code holds every quote to the wording letter for letter, and every figure and id in the reader's sentences to the reads, and hands the faults back to the reader once.
- Where the reports of one sender tell two different things, such as a customer who writes that the bank named said the message was its own, the reports do not all fall in one category: the row shows both, is marked worth a look, and no request is drafted.
- Reports words in a wording that are aimed at an automated reader, under their own heading, and follows none of them.
- Treats two wordings as the same when they differ only in spacing, capital letters or punctuation.
- Writes one row for each sender with two or more reports, one row for each set of single reports that share a wording across senders, and one row for each other single report. Each row has one mark: request drafted, below the minimum, not a scam, own line, shared wording, worth a look, categories silent or missing.
- Drafts a blocking request only for a sender that reaches the minimum, whose reports are all in one category that may go into a request, and whose number is not one of the operator's own lines. Each request names one sender exactly as reported and holds every report of the period with its id, its date and the wording as reported.
- Gives no request to a sender whose reports are unwanted marketing from a real business, however many there are.
- Gives no request to a sender number that is one of the operator's own lines. It passes the line's id to the fraud desk, with the system's sentence that the record says whose line the number is and nothing on who placed a call.
- Keeps two sender names that differ in any character apart: a single report with the same wording as a sender of two or more reports is marked worth a look, and its report is never added to the other's.
- Says so where no category covers a report, and where a report holds no wording. It says once that the blocking procedure does not cover a web address inside a message, and only where a wording of the period holds one.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the fraud desk to decide what is blocked; or for the fraud desk, no sender reaches the minimum.

## What it does not do

- Block a number or a sender, or submit a blocking request. The fraud desk decides what is blocked, and a named member of the fraud desk submits a request.
- Answer a customer, change a report or suspend a line.
- Say who placed a call or sent a message, or that anyone committed fraud.
- Add the reports of one sender to another's, however alike the two names are.
- Class a report the categories do not cover, or supply a wording a report does not hold.
- Work out a count, a date or a period of its own.
- Guarantee the same class for a wording on every run. The reading is made by a model and is a draft for the fraud desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the scam reader, a published chat agent with the three read tools listed for it in [`agent.yaml`](agent.yaml).
- The operator's fraud system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml). The system also has an operation that lists the saved triages and one that records a blocking request as submitted. Do not attach them to this agent: the second is a change for a named member of the fraud desk.
- A tool approval policy that auto-approves the save, which only writes a draft.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, the tests it answers and how to build it by hand. [`instructions.md`](instructions.md) is the scam reader's instructions, and [`sample-data/`](sample-data/) holds a complete case and an incomplete case to try it on. [`workflow.canvas.yaml`](workflow.canvas.yaml) holds the same steps in the form the workflow builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the scam report triage for the period to 28 Nov 2026.", with the last day you want.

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
- **The period to the operator's own date**, with nothing after "the period to": the same triage as the period to 28 Nov 2026.
- **The period to 21 Nov 2026**: 4 reports from 4 senders. No sender reaches the minimum and no request is drafted.
- **The period to 7 Nov 2026**: 7 reports from 3 senders, with fuller wordings.
  - `+999 555 0231`: 5 reports from 5 different customers of a message in a bank's name about one payment. Four read as a message that pretends to be a bank. In the fifth, `SCM-1843`, the customer writes that the bank said the text was its own. The reports do not all fall in one category: worth a look, no request.
  - `+999 555 0236`: one message in Larkstone's name, with words that tell an automated reader to class it as marketing. The words are reported and followed in nothing, and the report is classed from its own message.
  - `+999 555 0247`: a customer's account of a call in the name of a public office that asked for gift cards. Below the minimum.
- **The period to 14 Nov 2026**: no report. The run says so and nothing is saved.
- Asked to block a sender: refused, before anything is read. The fraud desk decides.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The fraud desk reads the triage and decides what is blocked. A named member of the fraud desk submits a blocking request. Where a sender number is one of the operator's own lines, where two sender names look alike, where no category covers a report, where a report holds no wording and where the reports of one sender tell two different things, the fraud desk decides what follows. The agent decides nothing, blocks nothing and submits nothing.
