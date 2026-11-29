# Licensing desk

The settings folder that turns the Katonic case desk into the licensing desk of a city authority. Four kinds of case sit in one queue: the check of a business licence application, the review of a building permit application, the follow-up of an inspection report and the monthly list of licences due for renewal. Each kind goes to its own agent. An official decides.

Port Ilvane Municipality (an invented authority), its businesses, residents, premises, applications, inspection reports and licences are invented. Nothing here grants a licence, issues a permit, serves a notice or records a lapse.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Licence application | [Business Licence Application Check](../../agents/business-licence-application-check/README.md) | The application as submitted | Sets the application against the licence rules LR-1 to LR-9: documents, zone, heritage consent, applicant and owner, money owed, revocations, inspection, fee and premises | The licensing officer; the licensing manager where the rules are silent |
| Building permit | [Building Permit Review](../../agents/building-permit-review/README.md) | The application as submitted | Sets the drawings against the building rules BR-1 to BR-9, with the margin against each limit, and names an objector with the registry's vulnerability flag in a row of its own | The building control officer |
| Inspection report | [Inspection Report Review](../../agents/inspection-report-review/README.md) | The report as filed | For each finding: the standard item and severity, the earlier findings at the premises, and the follow-up the table FU-1 to FU-6 gives | The environmental health manager (food); the building control officer (building) |
| Renewal list | [Licence Renewal and Lapse Check](../../agents/licence-renewal-and-lapse-check/README.md) | The month | For each licence due: expiry, last day of grace, what the records show and the one action the renewal rules RN-1 to RN-7 give | The licensing officer |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words and repeats the Output section of the agent's `instructions.md`. The case ends with the message the agent's own tests send, for example "Check licence application LAP-5101." or "Check the licences due for renewal in December 2026." The agent reads the record itself from the authority's licensing system.

## What the desk does not do

A decision on this desk is a record of what an official decided, and nothing more. It grants, refuses or conditions no licence, issues or refuses no permit, judges no objection, serves no notice, sends no letter or reminder, books no visit or inspection, renews no licence, records no lapse and changes no application, report, licence or registry record. The desk calls no change operation of the authority. "Ready to decide" records that the check or review is accepted and the application is ready for the officer, who decides it in the licensing system. "Accept the follow-ups" and "Accept the actions" record that the manager or officer will act on them there. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top. Each line has the title (the id and a few words), when (submitted, filed, or the months the list covers) and the status.
- **A chip of its own**, "Vulnerable resident", in blue like its mark, in the queue and in the head of a case where a resident named in it has the registry's vulnerability flag. The head names the resident and the registry's reason. In the demo that is BPA-5301, with RES-3131 as an objector.
- **The case beside the draft.** The desk's account of the case on one side, the agent's draft on the other. On a phone the account is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the agent's proposal in one line. A row's lines carry the labels of its kind: "The application shows", "Source" for an application; "The drawings show", "Worked out", "Source" for a permit; "The report shows", "Item and severity", "Earlier findings" for a report; "Holder and kind", "Expires", "Last day of grace" for a renewal list, whose mark is the action.
- **No card for long writing.** None of the four agents writes a letter or a notice.
- **The register** afterwards: who decided what, when, on which version, with the note.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Application, permit | met | Quiet: grey, a tick, a thin edge |
| Application, permit | not met | Red, a cross: the rule is not kept |
| Permit | does not apply | Quiet: grey, a dash |
| Application, permit | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Application, permit | rules silent | Amber, a question mark: nothing is guessed |
| Permit | vulnerable resident | Blue, a dot: a record of the registry, not a mark of the drawings |
| Report | no action | Quiet: grey, a dot |
| Report | advice letter | Neutral, a dot |
| Report | re-inspection | Amber, an exclamation mark. The last date is in the row |
| Report | consider a notice | Red, an exclamation mark: an action for the manager, not a failed check, so no cross |
| Report | standard silent | Amber, a question mark |
| Report | records disagree | The brand colour, a not-equal sign |
| Renewal list | lapsed | Red, an exclamation mark: the officer records the lapse |
| Renewal list | records disagree | The brand colour, a not-equal sign |
| Renewal list | ask for money owed, ask for conditions, book an inspection, late reminder | Amber, an exclamation mark |
| Renewal list | renewal reminder | Neutral, a dot |
| Renewal list | renewal in hand | Quiet: grey, a tick |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Licence application | Ready to decide | The check is accepted; the licensing officer decides the licence in the licensing system |
| Licence application, building permit | Back to the applicant | What the applicant must send or settle. The case waits; the answer is added and the agent drafts again |
| Licence application | Refer to the licensing manager | The rules do not cover the application; the manager decides |
| Building permit | Ready to decide | The review is accepted; the building control officer decides the permit |
| Inspection report | Accept the follow-ups | The manager or officer acts on each follow-up |
| Inspection report | Settle a finding first | The finding to settle and who settles it. The case waits |
| Renewal list | Accept the actions | The licensing officer sends the reminders and records any lapse |
| Renewal list | Settle a record first | The record to settle and who settles it. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. Two choices of this desk: where the records disagree (a licence application or a building permit), the proposal marks "Back to the applicant", as the applicant is asked which figure is right; on a building permit, "the rules do not cover it" marks "Ready to decide", as the spec gives the building control officer no one to refer to. Every decision takes a note, so what was checked is in the register. The server refuses a decision the kind does not offer.

## The nineteen demo cases

In the order of the queue. Every figure is what the invented authority returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| LAP-5105 | LR-1, LR-2, LR-3, LR-7, LR-8 and LR-9 rules silent (no market stall food licence in the rules, no premises in the registry). For the licensing manager |
| LAP-5104 | LR-8 disagree: 240 square metres on the form (USD 380, matches), 262 on the floor plan (USD 560, short by USD 180). The records disagree |
| LAP-5103 | LR-2 not met (residential zone), LR-5 not met (OWE-1505, USD 600, 59 days past due), LR-7 not met. A rule not met |
| LAP-5101 | LR-1 not met: the food hygiene certificate expired on 12 Nov 2026. Back to the applicant for documents |
| LAP-5102 | Every rule met; OWE-1503 due on the day of the check and LIC-5240 revoked one day before the window do not count |
| LAP-5199 | Not held: two sentences |
| BPA-5301 | BR-1 (63.0%), BR-4 (east side 0.8 m) and BR-5 (short by 1) not met; BR-3 exactly on 3.0 m, met; RES-3131 Ilse Marrow in a row of her own. Back to the applicant |
| BPA-5304 | BR-1 to BR-5 and BR-8 rules silent (no premises for Berth 4). The rules do not cover it |
| BPA-5303 | BR-8 height disagree (13.1 m by the drawings, 11.8 m by the form); BR-8 materials not met (zinc cladding). The records disagree |
| BPA-5302 | Every rule met; north side exactly on 1.5 m; BR-6 does not apply |
| BPA-5305 | Every rule met; coverage exactly on 75.0% |
| BPA-5399 | Not held: two sentences |
| INR-5401 | FND-5501 consider a notice (a major repeat); FND-5502 advice letter; FND-5503 records disagree (58.0 and 66.0 °C); FND-5504 standard silent; FND-5505 no action. A finding to settle first |
| INR-5403 | FND-5521 consider a notice (critical); FND-5522 re-inspection by 10 Dec 2026; FND-5523 exactly on 8.0 °C, no action |
| INR-5402 | FND-5511 re-inspection by 11 Dec 2026; FND-5512 re-inspection by 18 Dec 2026 (a repeat); FND-5513 advice letter (FND-5592 before the window) |
| INR-5499 | Not held: two sentences |
| December 2026 | Eight licences: LIC-5201 conditions; LIC-5202 records disagree; LIC-5203 book an inspection; LIC-5204 renewal reminder; LIC-5205 money owed (61 days); LIC-5206 lapsed from 14 Nov 2026; LIC-5207 late reminder, not lapsed, late fee USD 50; LIC-5208 renewal in hand. A record to settle first |
| January 2027 | LIC-5206, LIC-5207, LIC-5209 renewal in hand, LIC-5210 renewal reminder. Every licence has an action |
| LIC-5299 | Not held: two sentences |

## What the engine cannot do here

- **A renewal row does not show what the records show.** The agent's table has seven columns with Mark last; the engine keeps at most three cells between the first two and the mark (`lib/cases.js`, `parseGapTable`, line 221), so the sixth cell, the system's sentences, is dropped from the row. The marks, dates and holders show; the sentences are in the summary and under "The draft as the agent wrote it".
- **A mark cannot carry its own date.** The pill shows the label of the mark (`app.js`, `Mark`, line 88), so "re-inspection by 11 Dec 2026" reads "Re-inspection"; the date is in the row's sentence.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each of its marks** (`app.js`, `tally`, line 248). The two "consider a notice" marks are left out of the kind's list so a food report does not read "0 notice to consider" for the building one; they are counted when given.
- **A case shows one chip**, the first flag that fits.
- **A figure and its unit can break across lines** ("0.8" and "m"): the engine keeps ids and dates whole, not measures (`app.js`, `withIds`, line 183).

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs` and `options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/government/desks/licensing/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
LICENCE_CHECK_AGENT_ID=<id of Business Licence Application Check> \
BUILDING_PERMIT_AGENT_ID=<id of Building Permit Review> \
INSPECTION_REVIEW_AGENT_ID=<id of Inspection Report Review> \
RENEWAL_CHECK_AGENT_ID=<id of Licence Renewal and Lapse Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Licence application`, `Building permit`, `Inspection report` or `Renewal list`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `LAP-5101:` or `December 2026:`). Each follows its agent's Output section and the right answers of the invented authority's scenario list, and every id, date, figure and sentence of the system in it is what the authority returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/government/desks/licensing/desk.config.json PORT=8612 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8612`, `PORT=8611`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the authority's licensing system sends it to `POST /api/intake` with the intake token: when an application is submitted, when an inspection report is filed, and on the first working day of a month for its renewal list. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8611 and the stand-in on 8612: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the nineteen demo cases in the order of the queue, with their rows, marks and proposals, each checked against the licensing section of the invented authority's scenario list and against what the authority returns; the vulnerable resident's chip and row; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with the three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; and a reload.

The first run passed 11 of 14 scenarios that ran (314 of 317 checks); the three failures were wrong expectations in the test script, and the last scenario did not run. After the design review the settings changed (shorter labels in the case text, so each line keeps its label; a register wording that names whose decision is ready). The final run passed all 15 scenarios (334 checks), the new-case form at phone width among them, with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder, the long phone pages cut into pieces.

Later the same day the renewal agent's table named its last column Mark, like every other table in the pack; the instruction and the two canned renewal replies followed, and the whole run was repeated: all 15 scenarios passed (334 checks), the renewal rows now marked.

Not yet done: a run against real agents on a platform; the sentences of a renewal row, which wait on the engine (see above).

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The nineteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
