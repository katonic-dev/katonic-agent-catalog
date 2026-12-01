# Legal front door desk

The settings folder that turns the Katonic case desk into the legal front door desk of a company's in-house legal team. Three kinds of case sit in one queue: a request to legal from a member of staff, a person's request for their personal data, and the IP renewal check of a right or of the register for the week. Each kind goes to its own agent. The legal operations manager, privacy counsel or IP counsel decides. Legal Policy Q&A, the fourth agent of the group, is answered in chat and has no desk.

Tarnwell Group (an invented company), its staff, lawyers, parties, matters, requests, records and rights are invented. Nothing on this desk is legal advice.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Request to legal | [Legal Request Triage](../../agents/legal-request-triage/README.md) | The request as submitted: who sent it and when, the kind on the form, the entity, the party, the value, the deadline asked and the attachments | One row each for the kind, the information the kind needs (or each item missing), the owner, the response target in working days and the open matters check, by the triage rules TG-1 to TG-8 | The legal operations manager |
| Request for personal data | [Data Subject Request Preparation](../../agents/data-subject-request-preparation/README.md) | The request: the person, the type, the day received by the mailbox log and by the form, and the identity check. Never a record of the person | One row each for the request type, the identity check, the due date and the records in scope by system, then each possible withholding, each record kept by retention and each record under a legal hold, by the rules DS-1 to DS-9 | Privacy counsel |
| IP renewals | [IP Renewal Check](../../agents/ip-renewal-check/README.md) | One right of the register with its owner, territory, number, filing date and the registry's renewal date, or the clock's run for today | One row for each right, with the renewal date the rules give against the registry's and a control point row for a right held by a person, by the renewal rules IP-1 to IP-9 | IP counsel |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Triage legal request LRQ-9501.", "Prepare data subject request DSR-4801.", "Prepare the IP renewal check for IPR-4901." or "Prepare the IP renewal check for today." The agent reads the record itself from the company's legal system.

Each of the three agents is built as a workflow of fixed steps whose first Code step takes one pattern from the message: a request id, a request id for personal data, or a right's id or the word today. So no instruction holds an id of that pattern, each case names only its own request or right, and the case for the run for today names no right at all.

## What the desk does not do

A decision on this desk records that the legal operations manager, privacy counsel or IP counsel accepts, sends back or sets aside the agent's draft, and nothing more. It assigns no request on the legal system, answers no question a request asks and gives no legal advice, sends no reply to a person, withholds, releases and erases no record, renews, pays for and transfers no right, and instructs no registry's agent. The desk calls no change operation of the company. "Assign as proposed" and "Assign to another lawyer" record that the legal operations manager assigns the owner on the request's record. "Accept the preparation" records that privacy counsel decides each withholding and the reply on the request's record, and that the privacy team sends the reply. "Accept the check" records that IP counsel instructs each renewal, or lets a right lapse, on the register. The person who entered a case cannot decide it.

No case shows a record of a request for personal data, what a record says, or a person a record names. The case gives the request and its identity check; the draft gives systems, kinds of record and counts, as the legal system's sentences do.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind in the order of the scenario list, then the id not held. Each line has the title (the record and a few words), when (the time received, the day received, the registry's renewal date, Monday's run, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: LRQ-9503 (Vellacott Engineering, the other side of the open matter MAT-4403), DSR-4804 (records under the legal hold of MAT-4401), IPR-4904 (a domain name held by a person) and the run for today (the same domain name). Records disagree: LRQ-9504 (the form and the attachment on the kind), DSR-4805 (the mailbox log and the form on the day received) and IPR-4905 (the registry's date and the date the rules give). Rules silent: LRQ-9505 (a personal matter), DSR-4806 (portability) and IPR-4906 (a trade name). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 missing" shows only those rows, and "Show all rows" brings the rest back. A request's row reads "What the request shows" and "Rule", a request for personal data's "What the records show" and "Rule", and an IP renewal's "Owner and territory" and "Renewal date".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Request to legal | listed, complete, proposed, within target | Quiet: grey, a tick. A contract review of exactly USD 250,000.00 is proposed to commercial counsel |
| Request for personal data | listed, verified, within time, in scope | Quiet: grey, a tick |
| IP renewals | nothing due | Quiet: grey, a tick |
| Every kind | nothing found | Quiet: grey, a dash |
| Request to legal | sooner than the target | Amber, an exclamation mark: a deadline asked earlier than the target, not a broken rule |
| Request for personal data | due soon, possible withholding, kept by retention | Amber, an exclamation mark: a date or a record to act on. Exactly 7 days ahead is due soon |
| IP renewals | renew due, in grace | Amber, an exclamation mark: a renewal to instruct. Exactly 90 days ahead is renew due |
| Request to legal | missing | Red, a cross: an item of information the kind needs |
| Request for personal data | not verified, overdue | Red, a cross |
| IP renewals | lapsed | Red, a cross |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. No demo case has the marks overdue or lapsed: the legal system gives them where a reply's due date or a right's grace period has gone by, and none has.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Request to legal | Assign as proposed | The legal operations manager assigns the owner proposed on the request's record |
| Request to legal | Assign to another lawyer | The lawyer in the note; the legal operations manager assigns on the request's record |
| Request to legal | Back to the requester | What the requester must send. The case waits; what came back is added and the agent triages again |
| Request for personal data | Accept the preparation | Privacy counsel decides each withholding and the reply on the request's record; the privacy team sends it |
| Request for personal data | Back to the privacy team for identity | What the privacy team must check. The case waits; what came back is added and the agent prepares again |
| IP renewals | Accept the check | IP counsel instructs each renewal, or lets a right lapse, on the register |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a request to legal, "assign as proposed" marks "Assign as proposed" and "back to the requester, information missing" marks "Back to the requester". On a request for personal data, "ready to reply" and "withholdings to decide" each mark "Accept the preparation", and "identity first" marks "Back to the privacy team for identity". On an IP renewal, "renewals to instruct", "a renewal in its grace period", "a right lapsed" and "nothing due" each mark "Accept the check". On every kind, "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button: the person who decides records the ruling in the note, with "Assign to another lawyer" for a request to legal. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-two demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| LRQ-9501 | A contract review of exactly USD 250,000.00 a year to commercial counsel, EMP-3441; target 4 Dec 2026, the deadline asked later. Assign as proposed |
| LRQ-9502 | The yearly value and the draft missing; target 7 Dec 2026. Back to the requester, information missing |
| LRQ-9503 | An NDA with Vellacott Engineering, the other side of MAT-4403: control point; the deadline asked, 27 Nov 2026, is sooner than the target of 30 Nov 2026. A control point first |
| LRQ-9504 | An NDA by the form, a contract review by the attachment; the target 27 Nov 2026 or 2 Dec 2026. The records disagree |
| LRQ-9505 | Advice on the employee's own house purchase, a kind outside the seven: rules silent, no owner and no target. The rules do not cover it |
| LRQ-9599 | Not held: two sentences |
| DSR-4801 | Verified; due 16 Dec 2026; 34 records in 4 systems. Ready to reply |
| DSR-4802 | Identity not verified; nothing gathered. Identity first |
| DSR-4803 | Due 7 Dec 2026, exactly 7 days ahead, due soon; a grievance record names other people, a memo holds legal advice. Withholdings to decide |
| DSR-4807 | An erasure; payslips and expense claims kept for 7 years. Withholdings to decide |
| DSR-4804 | Two incident statements under the legal hold of MAT-4401: control point. A control point first |
| DSR-4805 | Due 2 Dec 2026 by the mailbox log, 9 Dec 2026 by the form; neither chosen. The records disagree |
| DSR-4806 | Portability: rules silent, no due date. The rules do not cover it |
| DSR-4899 | Not held: two sentences |
| IPR-4901 | Renews 28 Feb 2027, exactly 90 days ahead, renew due. Renewals to instruct |
| IPR-4903 | A patent fee of 10 Oct 2026 not paid; the grace period ends 10 Apr 2027. A renewal in its grace period |
| IPR-4907 | A design renewing 12 Jun 2028, 560 days ahead. Nothing due |
| IPR-4904 | Nothing due (15 Jun 2027), and held in the name of EMP-3019, a person: control point. A control point first |
| IPR-4905 | Worked out 3 Feb 2027, renew due; by the registry 3 Mar 2027, nothing due; neither chosen. The records disagree |
| IPR-4906 | A trade name: rules silent. The rules do not cover it |
| The run for today | Seven rows in date order, from IPR-4903 in grace to IPR-4906 rules silent; IPR-4911, 92 days ahead, not listed. The rules do not cover it |
| IPR-4999 | Not held: two sentences |

IPR-4902 (a domain name renew due) is not a desk case, as the desk table of the pack's specification leaves it out; it shows in the run for today.

## What the engine cannot do here

- **One chip per case**, the first flag that fits. The run for today holds a control point, a disagreement and a silence at once, and shows only "Control point"; its "To settle first" field names the other two. No other demo case holds two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: missing, sooner than the target, control point, disagree and rules silent for a request to legal; not verified, due soon, overdue, possible withholding, kept by retention, control point, disagree and rules silent for a request for personal data; renew due, in grace, lapsed, control point, disagree and rules silent for IP renewals.
- **The count's words are one setting for the whole desk**, so a mark has the same words in the count on every kind.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or completed".
- **The register shows the desk's own decision only**: what the legal operations manager, privacy counsel or IP counsel then does on the legal system is not read back.
- **Who may see a case is the desk's whole membership.** A request for personal data shows only the request and its identity check, and its draft only systems and counts, but the engine has no access rule of its own for one kind. Give the desk to the legal team only.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), as the procurement and sales desks. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The IP renewal table has its Mark in the fifth column and no Rule column; the engine reads it by its own header row.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/legal/desks/front-door/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
LEGAL_REQUEST_TRIAGE_AGENT_ID=<id of Legal Request Triage> \
DATA_SUBJECT_REQUEST_PREPARATION_AGENT_ID=<id of Data Subject Request Preparation> \
IP_RENEWAL_CHECK_AGENT_ID=<id of IP Renewal Check> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Request to legal`, `Request for personal data` or `IP renewals`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `LRQ-9501:`, `DSR-4801:`, `IPR-4901:` or `IP renewals for today`). Each full reply is the reply the agent's workflow form writes: its `step.py` was run against the invented company at 30 Nov 2026, read the case, built the draft, had it saved by a fresh copy of the company and wrote the reply in the Output shape of the agent's instructions; then its Saved line was put in the stand-in's words, that nothing was saved. Every id, date, count and sentence of the system in it is what the company returns. The short replies are the two sentences the instructions set for an id not held.

```bash
DESK_CONFIG=../katonic-agent-catalog/legal/desks/front-door/desk.config.json PORT=8822 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8822`, `PORT=8821`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's legal system sends it to `POST /api/intake` with the intake token: a request to legal when it is submitted (the arrival `legal-request`), a request for personal data when the privacy team records it (the arrival `data-subject-request`), and the IP renewal check from its weekly clock. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in platform through the desk's own API, on the engine's `main` at commit 4510e5e, with the desk and the stand-in each on a free local port: the twenty-two demo cases in the order of the queue, each routed to the agent its kind names, with its rows, marks, tones, summary, proposal and chip set against its canned reply and against the company's own read, the button each proposal marks, and the decisions each kind offers; then over HTTP every case drafted, a decision of every kind on a case it fits (assign as proposed, assign to another lawyer, back to the requester, accept the preparation, back to the privacy team for identity, accept the check, settle a record first), decisions a kind does not offer and a decision with no note refused by the server, a closed case refused a second decision and a new draft, two waiting cases with what came back added and the draft again, send back with the redo carrying the note, a case not held removed with a note, the register and its export, and a case entered by hand, with four eyes, the stand-in's plain default, the intake with a good and a bad token, and a form with no kind. All 596 checks passed. The company's own tests keep the settings in step: [`test_desk_legal_front.py`](../../../demo-company/tests/test_desk_legal_front.py) holds each canned reply to the reply the workflow's `step.py` writes against the company, each case to its agent's test message with one id (or today) for the workflow's first step, each instruction to the agent's sections word for word, and each request for personal data's case to show no record of the person.

Not run: a headless browser through the screens (no browser automation was used), so the themes, the phone-width window, the row filter, search and the look of the marks and chips have not been seen; and a run against real agents on a platform. A person has not yet looked at the desk.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twenty-two demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
