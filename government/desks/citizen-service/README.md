# Citizen service desk

The settings folder that turns the Katonic case desk into the citizen service desk of a city authority. Three kinds of case sit in one queue: the triage of a resident's service request, the reply to a resident whose case is ready for one, and the assessment of a hardship assistance application. Each kind goes to its own agent. An official decides.

Port Ilvane Municipality (an invented authority), its residents, premises, service requests, replies and assistance applications are invented. Nothing here routes a request, sends a reply or pays assistance.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Service request | [Citizen Case Triage](../../agents/citizen-case-triage/README.md) | The request as received | Sets out the required details, the routing rule RR-1 to RR-9 that matches with its team and service level, the clock and the due date, other open requests from the same resident or at the same premises, and the registry's vulnerability flag | The case officer; the team leader where no rule matches |
| Reply to a resident | [Citizen Correspondence Reply](../../agents/citizen-correspondence-reply/README.md) | The case ready for a reply | Sets out what the reply must hold under the service guide against what the records show, and drafts the reply | The team leader |
| Assistance application | [Benefit Eligibility Assessment](../../agents/benefit-eligibility-assessment/README.md) | The application as submitted | Sets the application against the eligibility rules EL-1 to EL-9, keeps the amount applied for apart from any amount awarded, and turns missing evidence into questions for the applicant | The benefits officer; the team leader where the rules are silent |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words and repeats the Output section of the agent's `instructions.md`. The case ends with the message the agent's own tests send, for example "Triage service request REQ-6101.", "Draft the reply to service request REQ-6121." or "Assess assistance application HAA-7101." The agent reads the record itself from the authority's case or benefits system.

Service and Policy Q&A is answered in chat and has no place on this desk.

## What the desk does not do

A decision on this desk is a record of what an official decided, and nothing more. It routes, merges or closes no request, sends no reply, tells no resident anything, awards, refuses or pays no assistance, and changes no request, reply, application or registry record. The desk calls no change operation of the authority, and `send_case_reply` is not called: "Approve the reply" records that the team leader approves the reply; the team leader sends it from the case system (or the agent's own workflow sends it after its approval step), not the desk. "Accept the route" and "Merge with the open request" record that the case officer will route or merge the request there. "Ready to decide" records that the assessment is accepted and the benefits officer decides the payment in the benefits system. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top. Each line has the title (the id and a few words), when (received, the reply's due date, or the date applied) and the status.
- **A chip of its own**, "Vulnerable resident", in blue, in the queue and in the head of a case where a resident named in it has the registry's vulnerability flag. The head names the resident and the registry's reason. In the demo: RES-3197 Joram Vell on REQ-6101, RES-3187 Signe Calder on REQ-6125, and RES-3184 Edda Sarn, a household member, on HAA-7102.
- **The case beside the draft.** The desk's account of the case on one side, the agent's draft on the other. On a phone the account is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the agent's proposal in one line.
- **Two cards for long writing.** The reply to the resident, under "The reply to the resident", marked as a draft not sent; and the questions for the applicant, under "Questions for the applicant", where evidence is missing.
- **The register** afterwards: who decided what, when, on which version, with the note.

### The marks

| Mark | Kind | Shown as |
|---|---|---|
| met, in the reply, followed | all | Quiet: grey, a tick, a thin edge |
| not met | Assistance | Red, a cross: the rule is not kept |
| missing | Service request, Assistance | Amber, an exclamation mark: a detail or a piece of evidence to ask for |
| not yet | Reply | Amber, an exclamation mark: no work done and none booked |
| worth a look | Service request | Amber, an exclamation mark: another open request |
| disagree | all | The brand colour, a not-equal sign: two records or two rules differ and a person settles it |
| rules silent, not in the record | all | Amber, a question mark: nothing is guessed |
| recorded | all | Quiet: a dot, a thin edge. A fact as the record holds it (the clock, the amount applied for, a vulnerable resident's row) |
| nothing found, does not apply | all | Quiet: grey, a dash |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Service request | Accept the route | The triage is accepted, with the route chosen where two rules match; the case officer routes the request |
| Service request | Merge with the open request | The request joins the open request; the case officer merges them |
| Service request | Back to the resident | What the resident must tell us. The case waits; the answer is added and the agent drafts again |
| Service request, Assistance | Refer to the team leader | No rule matches, or the rules do not cover the application; the team leader decides |
| Reply | Approve the reply | The team leader approves the reply, as drafted or edited, and sends it from the case system |
| Reply | Decline the reply | The draft is not to be sent. Nothing is sent |
| Assistance | Ready to decide | The assessment is accepted; the benefits officer decides the payment |
| Assistance | Back to the applicant | What the applicant must send. The case waits; the answer is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. "Two rules match" marks "Accept the route", as the case officer chooses the route and writes it in the note. Each of the three reply proposals marks "Approve the reply" (a reply that sets out two accounts, or a holding reply, is still approved and sent by the team leader). "The records disagree" on an application marks "Ready to decide", as the benefits officer settles it. Every decision takes a note. The server refuses a decision the kind does not offer.

## The eighteen demo cases

In the order of the queue. Every figure is what the invented authority returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| REQ-6101 | RR-9 takes the place of RR-1 (vulnerable resident), due 1 Dec 2026; REQ-6113 worth a look, same resident, another service, not a duplicate; RES-3197 Joram Vell in a row of his own. One route |
| REQ-6103 | No routing rule matches; no team, no due date. For the team leader |
| REQ-6102 | RR-2 (due 3 Dec 2026) and RR-8 (due 1 Dec 2026) both match; the request's due date cannot be told. Two rules match |
| REQ-6105 | RR-4, due 7 Dec 2026; RR-5 does not fire at 30 mm; REQ-6112 the same service at the same premises. A duplicate |
| REQ-6106 | Times heard missing; received at the weekend, counts from 30 Nov 2026; RR-6, due 7 Dec 2026. Back to the resident |
| REQ-6104 | RR-3; received at 17:00 exactly, the clock counts from 27 Nov 2026; due 4 Dec 2026. One route |
| REQ-6199 | Not held: two sentences |
| REQ-6125 | Large print followed, the reply opens with "Format: large print"; RES-3187 Signe Calder in a row of her own; bin emptied inside the due date. Approve and send |
| REQ-6123 | The team's record and the resident's account differ; both set out; recheck 1 Dec 2026 from 09:00 to 12:00. The accounts differ |
| REQ-6122 | A complaint at stage 1; the missed visit of 12 Nov 2026 has no reason in the record and none is given; an apology; new visit 3 Dec 2026; stage 2 by 28 Dec 2026. Approve and send |
| REQ-6124 | No work done and none booked; due 7 Dec 2026. A holding reply |
| REQ-6121 | Bin emptied 27 Nov 2026 at 11:20, inside the due date; not a complaint, no stage. Approve and send |
| HAA-7102 | EL-6 and EL-7 missing; fast track, decision due 7 Dec 2026; RES-3184 Edda Sarn in a row of her own; two questions. Back to the applicant |
| HAA-7104 | EL-5 rules silent (no cap for funeral costs); EL-1 exactly 6 whole months, met. For the team leader |
| HAA-7105 | EL-1 disagree: 5 whole months by the registry, 22 by the application; EL-8 met with the guardian. The records disagree |
| HAA-7103 | EL-4 not met: PAY-7205, rent arrears, 267 days before. A rule not met |
| HAA-7101 | Every rule met; income exactly on the threshold; PAY-7203 of another kind does not count; decision due 18 Dec 2026 |
| HAA-7199 | Not held: two sentences |

REQ-6199 is also the id the reply agent's tests use for a request not held; the desk holds it once, as a service request.

## What the engine cannot do here

- **A vulnerable resident's row has no colour of its own.** The agents mark that row `recorded`, the same mark as the clock and the amount applied for, and the engine colours a row by its mark only. The row is quiet; the blue chip in the head carries the flag.
- **The reply card shows the agent's text until the decision.** After "Edit the text" the card under the rows still shows the version the agent wrote; the edited text is kept and shown once decided, and the page says so (`app.js`, line 792, `c.sections` from the saved version, drawn at line 1169).
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: met and missing for a request, in the reply for a reply, met, not met and missing for an application.
- **A case shows one chip**, the first flag that fits.
- **The answer box of a waiting case has one label for every kind**, so it reads "from the resident or applicant".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` with two cards, `draft.markIcons`, `draft.quietMarks`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs` and `options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/government/desks/citizen-service/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
CASE_TRIAGE_AGENT_ID=<id of Citizen Case Triage> \
CORRESPONDENCE_REPLY_AGENT_ID=<id of Citizen Correspondence Reply> \
BENEFIT_ASSESSMENT_AGENT_ID=<id of Benefit Eligibility Assessment> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Service request`, `Reply to a resident` or `Assistance application`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `REQ-6101:`). Each follows its agent's Output section and the right answers of the invented authority's scenario list, and every id, date, figure and sentence of the system in it is what the authority returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved or sent.

```bash
DESK_CONFIG=../katonic-agent-catalog/government/desks/citizen-service/desk.config.json PORT=8622 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8622`, `PORT=8621`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the authority's systems send it to `POST /api/intake` with the intake token: the case system when a service request arrives and when a case is ready for a reply, the benefits system when an application is submitted. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8621 and the stand-in on 8622: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests, and each proposal set against the scenario list; the eighteen demo cases in the order of the queue, with their rows, marks, proposals and the two cards; the three vulnerable residents' chips and rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a reply; every decision on a case it fits, with the two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; and a reload.

The first run passed 11 of 15 scenarios (412 of 421 checks). One failure was a wrong canned reply: REQ-6124 was proposed for approval when no work is done and none is booked; it now proposes a holding reply, with "What was done" marked not yet. One was the order of the buttons on an application. The rest were wrong expectations in the test script. After the design review the settings changed (the recorded rows made quiet, shorter wording of the vulnerable resident in the head, a shorter register label for an approved reply, the case history written as sentences). The final run passed all 15 scenarios (422 checks) with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder, the long phone pages cut into pieces.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The eighteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
