# Employee relations desk

The settings folder that turns the Katonic case desk into the employee relations desk of a company's HR team. Three kinds of case sit in one queue: the triage of a grievance just raised, the preparation of a probation review that is coming up, and the offboarding checklist of a leaver. Each kind goes to its own agent. A member of HR or a manager decides.

Tarnwell Group (an invented company), its staff, grievances, probation reviews and leavers are invented.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Grievance | [Grievance Case Triage](../../agents/grievance-case-triage/README.md) | The grievance by its id and category: whether the formal stage was asked for, the HR officer's one-line summary, the acknowledgement, any meeting or hearing, the status and each record of receipt. Never who raised it | One row for the stage, one for each of the three last dates, one for the hearer and the next manager up, one for the specialist route, one for each related grievance or one that says there is none, and a personal data point row for a withheld note | The employee relations lead decides the route and appoints the hearer; the hearer decides the grievance |
| Probation review | [Probation Review Preparation](../../agents/probation-review-preparation/README.md) | The employee, the start date by each record, the probation length, the meeting, any extension, the objectives, the check-ins with their ratings as recorded, the training, and approved leave as dates only | One row for each probation rule PB-1 to PB-7, then a fairness point row for each check-in that cites a day of approved leave, then a personal data point row for a withheld note | The line manager decides the outcome; the HR business partner agrees any extension |
| Leaver | [Exit and Offboarding Checklist](../../agents/exit-and-offboarding-checklist/README.md) | The leaver: the reason in the record's own word, the notice, the last day, each record of the resignation's receipt, and each step as reported | One row for the notice, the holiday, the handover, each asset, the access, the final pay, the exit interview and the final statement, then a control point row where the final statement is marked ready while an asset is still allocated, then a personal data point row for a withheld note | The HR operations officer chases; each step's owner reports a step, and payroll marks the final statement |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Triage grievance case GRV-5801.", "Prepare probation review PRB-5701." or "Check offboarding for leaver LVR-5901." The agent reads the record itself from the company's people system.

## What the desk does not do

A decision on this desk records that a member of HR or a manager accepts, sends back or sets aside the agent's draft, and nothing more. It appoints no hearer, decides no grievance, changes no grievance's status and tells no one anything. It records no probation outcome, ends no probation, extends none, books no meeting and changes no rating. It reports no leaving step done, marks no asset returned, removes no access, sets up and pays no final pay, and marks no final statement ready, paid or held. The desk calls no change operation of the company. "Accept the route" records that the employee relations lead accepts the route as triaged; the lead acknowledges the grievance and appoints the hearer in the people system. "Appoint another hearer" records that the lead appoints a hearer other than the one the rules give; the desk names no one. "Accept the preparation" records that the line manager has read the preparation and holds the review. "Accept the checklist" records that the HR operations officer accepts the checklist and chases the steps. "Hold the final statement" records the officer's decision that the statement is to be held; payroll marks it in the payroll system. The person who entered a case cannot decide it.

## Fairness and personal data on screen

- **Who raised a grievance is never in the desk's own text.** The queue, the case, the register and the export give a grievance by its id and its category only. The agent's draft names the raiser, as its Output section asks, and the desk names no one beyond it. The raiser of a related grievance is in no screen and no draft. The test checks every screen for the six raisers' names and ids.
- **No protected trait.** No case, row or summary names a person's age, sex, family, health, religion, race or nationality. One grievance's category is itself "harassment or discrimination (a protected characteristic)"; it is shown in the category's own words, and the specialist route turns on the category alone. Which characteristic it concerns is not in the read and is never named.
- **A medical or family detail only as its category.** Absence in a probation is approved leave or not, in working days, with no type and no reason, and never a point against the employee: the mark "Approved leave" is grey. A leaver's reason is the record's own word ("resigned", "end of fixed term") and nothing more. A withheld note is named as withheld and never described.
- **A chip of its own**, in blue, in the queue and in the head of a case that holds a point: "Conflict of interest" (GRV-5802), "Fairness point" (PRB-5702), "Control point" (LVR-5902), "Personal data" (PRB-5705 and LVR-5903), and "Fairness and personal data" where a case holds both (GRV-5803, the specialist route and a withheld note). The head names the record, under "Points named". The chip names records only and accuses no one. A closed case shows no chip.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the oldest grievance received, the earliest review by date (the overdue review first, then the order of the probation clock's list), and the earliest last day. Each line has the title, a date (received, review by, last day, or entered by hand) and the status. Where two records give different dates, the line gives both ("Received 19 or 23 Nov 2026"), so the queue chooses neither.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "3 late" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Mark | Shown as |
|---|---|
| informal stage, formal stage | Quiet: grey, an arrow. The stage the rules give |
| met, no conflict, booked | Quiet: grey, a tick. A step on its last date, or a figure exactly on its limit, meets the rule |
| due, does not apply, not counted, approved leave, no absence, no extension, nothing owed, open | Quiet: grey, a dash. Due means not yet recorded with its last date ahead; open means not reported with its due date ahead |
| worked out | Quiet: grey, an equals sign. The end date and review by date the system works out |
| extension used, owed | Quiet: grey, a plus. An extension within the rules; holiday paid with the final pay |
| reported done | Quiet: grey, a half circle. A person reported it, with who and when. Never verified |
| not met | Red, a cross: a rule not kept, with the system's figure |
| overdue, late | Red, an exclamation mark: a step not done after its last date, with the working days |
| not booked, not approved | Amber, an empty circle: something to do or to get, not a failing |
| overtaken | Amber, a minus: holiday to recover, not a failing |
| counted | Amber, a plus: an open related grievance, by its id and the person in common only |
| due today | Amber, an exclamation mark: due today and not late |
| rules silent | Amber, a question mark: nothing is guessed |
| disagree | The brand colour, a not-equal sign: two records give a different date and a person settles it |
| conflict of interest, specialist route, fairness point, control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| personal data point | Blue, a dot: a note withheld by the system, never described |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Grievance | Accept the route | The employee relations lead accepts the route; the lead acknowledges the grievance and appoints the hearer in the people system |
| Grievance | Appoint another hearer | The lead appoints a hearer other than the one the rules give. The desk names no one |
| Grievance | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent triages again |
| Probation review | Accept the preparation | The line manager has read the preparation and holds the review |
| Probation review | Complete points first | The points to complete or settle before the review. The case waits; what was done is added and the agent prepares again |
| Leaver | Accept the checklist | The HR operations officer accepts the checklist and chases the steps |
| Leaver | Hold the final statement | The officer's decision that the final statement is to be held; payroll marks it |
| Leaver | Settle a record first | The record to settle with the line manager. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a grievance, "the informal stage as routed", "the formal stage as routed" and "to the equality case specialist" mark "Accept the route", "a hearer to appoint" marks "Appoint another hearer", and "the records disagree" marks "Settle a record first". On a probation review, "ready for the review" and "the review is overdue" mark "Accept the preparation" (the line manager holds the review now), and "points to complete before the review" and "the records disagree" mark "Complete points first" (which first day holds is a point to settle with the HR team before the review). On a leaver, "on track for the last day" and "steps to chase" mark "Accept the checklist", "hold the final statement" marks "Hold the final statement", and "the records disagree" marks "Settle a record first". On every kind "the rules do not cover it" marks no button: the person decides. Every decision takes a note. The server refuses a decision the kind does not offer.

## The nineteen demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| GRV-5806 | Formal stage, asked in writing. Acknowledgement met, last date 18 Nov 2026; hearing overdue, last date 27 Nov 2026, 1 working day late; decision due, 11 Dec 2026. Charter Day left out of every count. The formal stage as routed |
| GRV-5804 | Formal stage. Every deadline disagree: by the form (received 19 Nov 2026) the acknowledgement 1 working day late and the hearing booked a day after its last date; by the HR team's log (received 23 Nov 2026) both in time; neither chosen. The records disagree |
| GRV-5803 | Category "harassment or discrimination (a protected characteristic)": formal stage, the specialist route by category alone. Acknowledgement met on its last date; hearing and decision due. GRV-5811 counted, by its id and the person in common only. 1 note withheld. To the equality case specialist |
| GRV-5805 | Raised by a person who left on 18 Nov 2026: stage, the three deadlines and the hearer rules silent; nothing worked out from a guess. The rules do not cover it |
| GRV-5801 | Informal stage. Acknowledgement met; the meeting booked on its last date, 3 Dec 2026, in time; outcome due. GRV-5810 resolved, listed, not counted. The informal stage as routed |
| GRV-5802 | Informal stage; every step due. The hearer the rules give is named in the grievance, and the next manager up manages that person: both a conflict of interest; no one named in their place. A hearer to appoint |
| GRV-5899 | Not held: two sentences |
| PRB-5704 | The extension used, exactly 3 months; the review by date 3 Nov 2026 passed, 18 working days since, no meeting and no outcome. The review is overdue |
| PRB-5703 | The register (start 2 Jun 2026) and the signed contract (9 Jun 2026) give different first days: the end and the meeting disagree; neither chosen. The records disagree |
| PRB-5701 | Every rule met or booked; 2 check-ins against 2, exactly the minimum; 3 working days of approved leave, shown as approved leave and nothing more. Ready for the review |
| PRB-5705 | A run of 25 working days of approved leave: the end date rules silent, 7 Dec 2026 given and not moved; the meeting on the review by date, met. 1 note withheld. The rules do not cover it |
| PRB-5702 | Meeting not booked; 1 check-in against 2; data protection not recorded. The check-in of 14 Oct 2026 cites two days of approved leave (LV-5541): a fairness point, the rating stands as recorded. Points to complete before the review |
| PRB-5799 | Not held: two sentences |
| LVR-5902 | Notice exactly the last day, met; holiday 0.0 days, nothing owed; the tablet still allocated, 6 working days after the last day. FST-5902 marked ready while the tablet is still allocated: a control point. Hold the final statement |
| LVR-5903 | Notice not met, ending 19 days after the last day; holiday overtaken, USD 200.00 to recover; the scanner, the access and the exit interview late. 1 note withheld, no reason for leaving. Steps to chase |
| LVR-5905 | End of fixed term: the notice rule silent; holiday owed USD 432.00. The rules do not cover it |
| LVR-5901 | Notice met; holiday owed USD 900.00; the laptop, phone and badge open, due by the last day, not late. On track for the last day |
| LVR-5904 | Notice disagree: by the line manager's mail record met, by the HR leaver record not met; neither chosen. Holiday owed USD 1,400.00. The records disagree |
| LVR-5999 | Not held: two sentences |

## What the engine cannot do here

- **One chip for each case** (`lib/cases.js`, `flagOf`, line 321: the first flag that fits is the one shown), so GRV-5803, which holds a fairness point and a personal data point, shows one chip, "Fairness and personal data", from a flag that matches both words in the case's "Points named" field.
- **A kind's count shows a zero for each mark it lists, and counts every mark it finds, quiet ones too** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero, and "1 worked out" or "1 formal stage" stays in the count.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so objectives, check-ins, receipts and steps sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or completed".
- **A row's text breaks where the browser breaks it**, so a figure and its word ("1 working day late") can part at a line end inside the system's sentence.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/hr/desks/employee-relations/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
GRIEVANCE_AGENT_ID=<id of Grievance Case Triage> \
PROBATION_AGENT_ID=<id of Probation Review Preparation> \
OFFBOARDING_AGENT_ID=<id of Exit and Offboarding Checklist> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Grievance`, `Probation review` or `Leaver`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `GRV-5801:` or `LVR-5901:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/hr/desks/employee-relations/desk.config.json PORT=8761 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8761`, `PORT=8762`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's people system sends it to `POST /api/intake` with the intake token: when a grievance is raised, from the probation clock each working day (the reviews due in the next ten working days), and when a leaver is recorded. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here. The adapter for a grievance sends the id and the category only, never who raised it.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with a recording proxy for the stand-in on port 8761 and the desk on port 8762: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the nineteen demo cases and one manual case in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure and each case against the employee relations part of the invented company's scenario list; that no grievance raiser is in the queue, the case, the register, the export or any case sent to an agent, and that no protected trait, medical or family detail, or raiser of a related grievance is on any screen; the chips and the point rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a draft; every decision on a case it fits, with three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (295 checks) and against the agents' own test checks (131 checks), with no fault.

The first run passed 12 of 15 scenarios with 602 checks passed and 2 failed; both failures were the test's own (an edit box check that missed the stand-in's first line, and a phone check that looked for a closed case in the open list, which stopped the run before the reload scenario). After the design review the settings changed: the category is no longer printed twice in the head of a grievance, the long category is cut to its first words in the title, the points named are shorter, a queue line with two dates is shorter, "reported done" is grey so the rows that need action stand out on a leaver, objectives and check-ins name who recorded them once, and a register label fits its column. The final run passed all 15 scenarios, with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The nineteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
