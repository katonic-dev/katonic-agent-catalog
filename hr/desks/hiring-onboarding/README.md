# Hiring and onboarding desk

The settings folder that turns the Katonic case desk into the hiring and onboarding desk of a company's HR team. Four kinds of case sit in one queue: the check of a job requisition, the screening summary of a candidate's application, the check of an offer with the covering note it drafts, and the readiness check of a starter whose start date is near. Each kind goes to its own agent. A member of HR or a manager decides.

Tarnwell Group (an invented company), its entities, staff, candidates, requisitions, offers and onboarding cases are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Requisition | [Job Requisition Check](../../agents/job-requisition-check/README.md) | The requisition as held: position, entity, cost centre, grade, range, reason, leaver, requester, approver and the numbered criteria | One row for each requisition rule RQ-1 to RQ-7, then a fairness point row for each criterion that matched the job-related rule's list, then a control point row where the approver is the requester | The HR business partner; the approver named approves the requisition |
| Candidate | [Candidate Screening Summary](../../agents/candidate-screening-summary/README.md) | The application by candidate id only, the requisition's criteria, the documents seen, the references and the interview | One row for each numbered criterion of the requisition, then a fairness point row for an expected rating recorded after the interview began, then a personal data point row for a withheld panel note | The hiring manager |
| Offer letter | [Offer Letter Check](../../agents/offer-letter-check/README.md) | The offer as held: salary, start date, template, benefits, probation, who drafted it, the approver and the notice on record | One row for each offer rule OF-1 to OF-8, then a control point row where the approver drafted the offer. Then the covering note to the candidate | The HR business partner |
| Onboarding | [Onboarding Readiness](../../agents/onboarding-readiness/README.md) | The starter, the start date and the eight tasks with their owners | One row for each task ON-1 to ON-8 with what the records show and one proposed action, then a personal data point row for a withheld note | The onboarding coordinator |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, and "Writing the letter" for the offer letter check, so the two stay in step. The case carries the message the agent's own tests send: "Check job requisition REQ-5101.", "Summarise candidate CAN-5201 for requisition REQ-5101.", "Check offer OFR-5301." or "Check onboarding readiness for ONB-5401." The agent reads the record itself from the company's people system.

## What the desk does not do

A decision on this desk records that a member of HR or a manager accepts, sends back or sets aside the agent's draft, and nothing more. It approves no requisition, opens no vacancy, shortlists, interviews and rejects no one, makes no offer, sends no letter and records none as sent, changes no salary or term, completes no task, orders and books nothing, moves no start date and tells a candidate nothing. The desk calls no change operation of the company, `send_offer_letter` included. "Accept the requisition" records that the HR business partner has read the check; the approver named approves the requisition and the HR business partner opens the vacancy in the people system. "Accept the summary" records that the hiring manager has read the summary; the hiring manager decides the next step. "Approve the letter" records the HR business partner's approval of the offer and its covering note; the HR business partner sends the letter after approval, outside this desk. "Decline the letter" records that the offer is not approved as it stands. "Accept the actions" records that the onboarding coordinator accepts the proposed actions and chases the tasks; each task's owner records that a task is done. The person who entered a case cannot decide it.

## Fairness and personal data on screen

- **No candidate's name.** A candidate is shown by id only, in the queue, the case, the rows and the register. The name appears only in the covering note to the candidate, where the system gives it for the letter. The test checks every screen for it.
- **No protected trait.** No case, row or summary names a person's age, sex, family, health, religion, race or nationality. One record under review is itself a criterion on age: REQ-5102's criterion 3, "Aged between 25 and 40.". It is shown as the requisition holds it, in the case and quoted in its fairness point row, because the job-related rule names it; it says nothing about any person.
- **A medical or family detail only as its category.** A holder on leave is "long-term leave"; a right to work check is the category the system gives, in the onboarding rows only. A withheld panel note or note on a case is named as withheld and never described.
- **A chip of its own**, in blue, in the queue and in the head of a case that holds a point: "Fairness point" (CAN-5206), "Control point" (OFR-5302), "Personal data" (CAN-5202 and ONB-5402), and "Fairness and control" where a case holds both (REQ-5102). The head names the record, under "Points named". The chip names records only and accuses no one. A closed case shows no chip.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the oldest requisition, the earliest interview, the offers in order, and the earliest start (the order of the 08:00 onboarding run). Each line has the title, when (raised, interview, to send, starts, or entered by hand) and the status.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "4 not met" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Source", or "The records show" and "Action" on an onboarding check.
- **The covering note on a card of its own** below the rows of an offer: "The covering note to the candidate" (Draft. Not sent.). "Edit the text" gives it a box of its own.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Mark | Shown as |
|---|---|
| met, done | Quiet: grey, a tick. A figure exactly on its limit meets the rule |
| does not apply, open | Quiet: grey, a dash. An open task is not yet due |
| not met | Red, a cross: a rule or criterion not kept, with the system's figure |
| late | Red, an exclamation mark: a task not done after its due date, with the working days late |
| not shown | Amber, an empty circle: nothing on record either way. Something to get, not a failing |
| due today | Amber, an exclamation mark: due today and not late |
| reported done | Amber, a half circle: a person reported it done and no record shows it yet |
| rules silent | Amber, a question mark: nothing is guessed |
| disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| fairness point, control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| personal data point | Blue, a dot: a note withheld by the system, never described |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Requisition | Accept the requisition | The HR business partner has read the check; the approver named approves the requisition and the partner opens the vacancy in the people system |
| Requisition | Back to the hiring manager | What the hiring manager is to correct. The case waits; the correction is added and the agent checks again |
| Requisition | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent checks again |
| Candidate | Accept the summary | The hiring manager has read the summary and decides the next step |
| Candidate | Back to the recruiter | What the recruiter is to show or settle. The case waits; the answer is added and the agent summarises again |
| Offer letter | Approve the letter | The HR business partner approves the offer and its covering note; the letter is sent after approval, outside this desk |
| Offer letter | Decline the letter | The offer is not approved as it stands |
| Offer letter | Back to the recruiter | What the recruiter is to correct or settle. The case waits |
| Onboarding | Accept the actions | The onboarding coordinator accepts the proposed actions and chases the tasks |
| Onboarding | Settle a record first | The record to settle with the task's owner. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a requisition, "every rule met" marks "Accept the requisition", "back to the hiring manager to correct the requisition" marks "Back to the hiring manager", and "a rule not met" and "the records disagree" mark "Settle a record first" (an approver's limit, an approver who is the requester, a headcount and a grade are records to settle before a vacancy opens). On a candidate, "every criterion met" and "a criterion not met" mark "Accept the summary" (the hiring manager weighs a criterion not met), and "back to the recruiter for what is not shown" and "the records disagree" mark "Back to the recruiter". On an offer, "the offer agrees with the rules" marks "Approve the letter", "a rule not met" marks "Decline the letter", and "back to the recruiter to correct the offer" and "the records disagree" mark "Back to the recruiter". On an onboarding check, "on track", "tasks due today" and "tasks late" mark "Accept the actions", and "the records disagree" marks "Settle a record first". On every kind "the rules do not cover it" marks no button: the person decides. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-five demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| REQ-5101 | Every rule met; the range tops out exactly on G3's maximum, which is inside; CC-127 has no room, and the replacement names its leaver and needs none. Every rule met |
| REQ-5103 | RQ-7 not met: a replacement that names no leaver, the register's last holder EMP-3103 left on 18 Nov 2026; a yearly cost of 75,000 exactly on the limit, met. Back to the hiring manager |
| REQ-5104 | RQ-2 disagree: inside G4 by the requisition, 6,000 over G3's maximum by the register; neither chosen. The records disagree |
| REQ-5105 | RQ-1 rules silent: a cover for a holder on "long-term leave"; CC-121 remaining 1 against 1 asked, met. The rules do not cover it |
| REQ-5102 | RQ-3, RQ-4, RQ-5 and RQ-6 not met: 36,000 over the approver's limit, the requester approving, short by 1, criterion 3 on age; a fairness point and a control point row. A rule not met |
| REQ-5199 | Not held: two sentences |
| CAN-5205 | Criterion 2 disagree: 60 months by the application, 26 by the reference; neither chosen. The records disagree |
| CAN-5201 | Every criterion met; criterion 5's average 3.5 exactly the rating. Every criterion met |
| CAN-5202 | Criteria 1 and 3 not met; exactly 36 months meets criterion 2, and the gap between roles is not named; 1 panel note withheld. A criterion not met |
| CAN-5203 | Criteria 1 and 5 not shown. Back to the recruiter |
| CAN-5204 | The twin of CAN-5203: the same rows, marks and proposal |
| CAN-5206 | Criterion 3 rules silent; the expected rating recorded at 15:10, after the interview began at 14:00, a fairness point. The rules do not cover it |
| CAN-5299 | Not held: the system's answer and that nothing was summarised or saved |
| OFR-5301 | Every rule met; the start date exactly the earliest start, 29 Dec 2026. The covering note: USD 46,000, accept by 7 Dec 2026. For the HR business partner to approve |
| OFR-5302 | OF-2 and OF-3 not met: 2,000 over the band, 4,000 over the range, 32,000 over the approver's limit; the approver drafted the offer, a control point. A rule not met |
| OFR-5303 | OF-5 and OF-7 not met: fixed term v3 on a permanent contract, 3 months' probation against 6. Back to the recruiter |
| OFR-5304 | OF-4 disagree: 4 weeks' notice by the application, 8 by the reply form; neither chosen. The records disagree |
| OFR-5305 | OF-6 rules silent: 13 days' leave on a part-time contract. The rules do not cover it |
| OFR-5399 | Not held: two sentences |
| ONB-5402 | ON-4 and ON-8 late, 1 and 2 working days; 1 note withheld. Tasks late |
| ONB-5405 | ON-5 rules silent: accounts kept from the earlier employment, due 26 Nov 2026 and not called late. The rules do not cover it |
| ONB-5401 | ON-5 due today, not late; ON-7 reported done, no booking record. Tasks due today |
| ONB-5404 | ON-1 disagree: reported done by the recruiter, the signature record not signed. The records disagree |
| ONB-5403 | 10 working days to the start, inside the window; every open task not yet due. On track |
| ONB-5499 | Not held: two sentences |

## What the engine cannot do here

- **One chip for each case** (`lib/cases.js`, `flagOf`, line 321: the first flag that fits is the one shown), so REQ-5102, which holds a fairness point and a control point, shows one chip, "Fairness and control", from a flag that matches both words in the case's "Points named" field.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so criteria, documents, notice records and tasks sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was corrected or settled".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the covering note, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/hr/desks/hiring-onboarding/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
REQUISITION_AGENT_ID=<id of Job Requisition Check> \
SCREENING_AGENT_ID=<id of Candidate Screening Summary> \
OFFER_AGENT_ID=<id of Offer Letter Check> \
ONBOARDING_AGENT_ID=<id of Onboarding Readiness> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Requisition`, `Candidate`, `Offer letter` or `Onboarding`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `REQ-5101:` or `ONB-5401:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved or sent.

```bash
DESK_CONFIG=../katonic-agent-catalog/hr/desks/hiring-onboarding/desk.config.json PORT=8741 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8741`, `PORT=8742`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's people system sends it to `POST /api/intake` with the intake token: when a requisition is raised, when an application is complete, when an offer is drafted, and from the onboarding run at 08:00 each working day. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with a recording proxy for the stand-in on port 8741 and the desk on port 8742: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-five demo cases in the order of the queue, with their rows, marks, proposals, the button each proposal marks and the covering note card, each row set against the company's own measure and each case against the people section of the invented company's scenario list; that no candidate's name and no protected trait is on any screen outside a covering note, or in any message to an agent; the chips and the point rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a covering note; every decision on a case it fits, with three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat, and no send of a letter. Before the browser, a script set every canned reply against the scenario list (537 checks) and against the agents' own test checks (137 checks), with no fault.

The first run passed 13 of 15 scenarios (786 of 798 checks). Every failure was the test's own: a count-of-marks check read "Criterion 1 not met" as a count, a screen check read text the page does not show, and two checks looked for summary lines that sit folded. After the design review the settings changed: shorter words for the points in the head of a case, candidate and offer titles that fit, a queue line that does not wrap beside its status, a shorter word in the count, and a case label that fits its column. The final run passed all 15 scenarios, with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-five demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
