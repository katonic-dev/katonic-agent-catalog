# Leads and accounts desk

The settings folder that turns the Katonic case desk into the leads and accounts desk of a company's sales team. Four kinds of case sit in one queue: the check of an inbound lead, the routing of a sales-ready lead, the duplicate check of an account, and the check of a partner's deal registration. Each kind goes to its own agent. The sales development lead, the sales operations manager or the partner manager decides.

Tarnwell Group (an invented company), its leads, prospects, accounts, contacts, partners, registrations and staff are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Inbound lead | [Inbound Lead Check](../../agents/inbound-lead-check/README.md) | The lead as received, with its company, contact, consent, budget, timing, channel and any company register extract | One row each for the kind of enquiry, the country, the size, the industry, the consent, the email domain, the competitor list, the records already held and the fit score, by the inbound lead rules QL-1 to QL-9 | The sales development lead |
| Lead to route | [Lead Routing](../../agents/lead-routing/README.md) | The sales-ready lead, with who qualified it and when, and any company register extract | One row each for the kind of lead, the segment, the territory, the account held, each owner's open leads and the owner proposed, by the routing rules RT-1 to RT-9 | The sales operations manager |
| Account | [Duplicate Record Check](../../agents/duplicate-record-check/README.md) | The account, the other accounts with the same web domain, registration number or name, and their open opportunities | One row for each candidate and each control point, then the survivor and the records to move, by the duplicate rules DU-1 to DU-9 | The sales operations manager |
| Deal registration | [Partner Deal Registration Check](../../agents/partner-deal-registration-check/README.md) | The registration with its partner and agreement, the account, the products, the value by each record and who entered it | One row each for the agreement, the tier limit, the existing customer, the account in play, the products and who entered it, by the partner registration rules PD-1 to PD-9 | The partner manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Check inbound lead LD-1401.", "Route lead LD-1411.", "Check account ACC-1201 for duplicates." or "Check deal registration DR-2201." The agent reads the record itself from the company's sales system. Each of the four agents is built as a workflow of fixed steps (see its `workflow/README.md`), whose reply has the same shape as the chat form's, so the desk reads either.

## What the desk does not do

A decision on this desk records what the sales development lead, the sales operations manager or the partner manager decided, and nothing more. It contacts no lead and writes to no customer or partner, assigns no lead and moves none between owners, merges no record and changes none, and approves or refuses no registration. The desk calls no change operation of the company. "Ready for an account executive" records that the lead passes to routing in the sales system. "Route as proposed" records that the sales operations manager assigns the lead in the sales system. "Merge as proposed" records that the sales operations manager merges the records in the sales system. "Approve the registration" records that the partner manager approves it in the partner portal. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind in the set order of the area file: the lead not marked sales-ready and the ids not held come last. Each line has the title (the id and the company, or the partner on the account), when (received, qualified, created, submitted, or entered by hand) and the status. A lead to route is titled "LD-0000, to route:", so that the inbound check and the routing of the same id are two cases.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records. Control point: LD-1403 (a web domain on the competitor list), LD-1413 (the owner proposed qualified the lead), ACC-1204 (two open opportunities with two owners) and DR-2203 (entered by the partner manager who decides it). Records disagree: LD-1404, LD-1414, ACC-1205 and DR-2204. Rules silent: LD-1405, LD-1415, ACC-1206 and DR-2205. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 at a control point" shows only that row, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Every kind | met | Quiet: grey, a tick. A figure exactly on its limit meets it: exactly 20 employees, exactly 500 for key accounts, an owner brought to exactly 25 open leads, a value exactly the tier's limit |
| Inbound lead | found | Quiet: grey, a tick. An account or open lead already held with the same web domain, named with its owner |
| Inbound lead | sales-ready | Quiet: grey, a tick. A score of 80 points or more; exactly 80 is sales-ready |
| Lead to route | proposed | Quiet: grey, a tick. The owner with room holding the fewest open leads |
| Account | duplicate | Quiet: grey, a tick. A finding, not a fault |
| Every kind | nothing found, does not apply | Quiet: grey, a dash |
| Inbound lead | nurture | Amber, an exclamation mark: a band, not a broken rule |
| Lead to route | no room | Amber, an exclamation mark: every owner the rules name holds 25 open leads |
| Account | possible duplicate | Amber, an exclamation mark: the same name only |
| Inbound lead, deal registration | not met | Red, a cross: the rule is not kept |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "at a control point", "to nurture", "with no room", "where records disagree" and "where the rules are silent", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Inbound lead | Ready for an account executive | The check is accepted; the lead passes to routing in the sales system |
| Inbound lead | To nurture | Marketing keeps the lead to nurture |
| Inbound lead | Back to marketing | What marketing must obtain or correct. The case waits; what came back is added and the agent checks again |
| Lead to route | Route as proposed | The routing is accepted; the sales operations manager assigns the lead in the sales system |
| Lead to route | No owner has room, hold the lead | The lead waits until an owner has room. What came back is added and the agent routes again |
| Account | Merge as proposed | The check is accepted; the sales operations manager merges the records in the sales system |
| Account | Keep apart | The records stay apart, with the reason in the note |
| Deal registration | Approve the registration | The check is accepted; the partner manager approves the registration in the partner portal |
| Deal registration | Back to the partner | What the partner must correct or show. The case waits; what came back is added and the agent checks again |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On an inbound lead, "ready for an account executive", "to nurture" and "back to marketing, a requirement not met" mark their own buttons, a control point and records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button, as the sales development lead decides on a request to resell and records the ruling in the note. On a lead to route, "route to the owner proposed" marks "Route as proposed", "no owner has room" marks "No owner has room, hold the lead", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On an account, "merge as proposed" marks "Merge as proposed", "no duplicate found" marks "Keep apart", the control point and the records that disagree mark "Settle a record first", and "possible duplicates to look at" and "the rules do not cover it" mark no button, as the sales operations manager looks and decides between a merge and keeping apart. On a deal registration, "ready to approve" marks "Approve the registration", "back to the partner, a requirement not met" marks "Back to the partner", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-seven demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| LD-1401 | Every check met; 20 employees, exactly 20, met; 80 points (country, size, industry, budget), exactly 80, sales-ready. Ready for an account executive |
| LD-1402 | Consent not met: none recorded on the trade show list TS-26-114; existing records found: ACC-1205 (Dorian Halsey) and ACC-1214 (Perpetua Venn); 80 points. Back to marketing, a requirement not met |
| LD-1403 | Competitor list control point: brackley-valves.example is on the list; industry not met. A control point first |
| LD-1404 | Company size disagree: 45 by the form, met; 12 by CRX-5521, not met. Score disagree: 80 sales-ready by the form, 60 nurture by CRX-5521. The records disagree |
| LD-1405 | Kind of enquiry rules silent: a request to resell; 40 points, nurture. The rules do not cover it |
| LD-1406 | Every check met; 60 points (country, size, industry), below 80. To nurture |
| LD-1499 | Not held: two sentences |
| LD-1411 | Dorian Halsey (EMP-3351) holds 24 open leads, room, the lead makes exactly 25, within; Mila Overend (EMP-3041) 25, no room. Route to the owner proposed, Dorian Halsey |
| LD-1412 | 500 employees, exactly 500, key accounts; Jonah Kilbride (EMP-3040) and Perpetua Venn (EMP-3352) hold 25 each, no room. No owner has room |
| LD-1413 | Owner proposed control point: Rollo Fenwick (EMP-3353) is proposed and qualified the lead on 28 Nov 2026 at 16:00. A control point first |
| LD-1414 | Territory disagree: Tallowby, north, by the form; Marlow Reach, south, by CRX-5540; owner proposed disagree: Dorian Halsey or Rollo Fenwick. The records disagree |
| LD-1415 | Kind of lead rules silent: a maintenance contract for 14 sites, services only. The rules do not cover it |
| LD-1401, to route | Not marked sales-ready: the system's sentence, and nothing routed or saved |
| LD-1499, to route | Not held: two sentences |
| ACC-1201 | ACC-1211 duplicate; ACC-1211, created 26 Oct 2025, survives; from ACC-1201 2 contacts, 0 opportunities and 1 activity to move. Merge as proposed |
| ACC-1202 | Candidates nothing found. No duplicate found |
| ACC-1203 | ACC-1212 Ruddock possible duplicate, the name only. Possible duplicates to look at |
| ACC-1204 | ACC-1213 duplicate; two owners control point: OPP-1531 (Dorian Halsey) and OPP-1532 (Jonah Kilbride). A control point first |
| ACC-1205 | ACC-1214 disagree: the same web domain, MR-448812 and MR-448821. The records disagree |
| ACC-1206 | ACC-1215 rules silent: recorded as the parent of ACC-1206. The rules do not cover it |
| ACC-1299 | Not held: two sentences |
| DR-2201 | Every row met; USD 250,000.00, exactly the gold limit, within. Ready to approve |
| DR-2202 | Account in play not met: OPP-1531 open, and DR-2211 by PRT-2101 in force to 19 Jan 2027. Back to the partner, a requirement not met |
| DR-2203 | Entered by control point: Barnaby Coote (EMP-3355), the partner manager who decides it. A control point first |
| DR-2204 | Tier limit disagree: USD 46,000.00 by the form, within; USD 64,000.00 by the portal, USD 14,000.00 over the silver limit. The records disagree |
| DR-2205 | Products rules silent: PRD-1707 planned maintenance is a service the partner price list does not hold. The rules do not cover it |
| DR-2299 | Not held: two sentences |

## What the engine cannot do here

- **One chip per case**, the first flag that fits (`lib/cases.js`, `flagOf`), so a case whose rows hold two of control point, disagree and rules silent would show only the first; no demo case of this desk holds two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: not met, nurture, control point, disagree and rules silent for an inbound lead; no room, control point, disagree and rules silent for a lead to route; duplicate, possible duplicate, control point, disagree and rules silent for an account; not met, control point, disagree and rules silent for a deal registration.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **The stand-in finds a canned reply by a part of the case title**, the first key it finds in the title line (`demo/fake-platform.js`, `cannedFromFile`), so the inbound check and the routing of the same lead are kept apart by their titles ("LD-1401:" and "LD-1401, to route:").
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit**, so the company register extract, the other accounts and the open opportunities sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held, and a lead not marked sales-ready, still show the buttons of their kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled, obtained or freed".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), the engine the procurement desks name. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The five-column table is read by its own header row.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/sales/desks/leads-accounts/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
INBOUND_LEAD_CHECK_AGENT_ID=<id of Inbound Lead Check> \
LEAD_ROUTING_AGENT_ID=<id of Lead Routing> \
DUPLICATE_RECORD_CHECK_AGENT_ID=<id of Duplicate Record Check> \
DEAL_REGISTRATION_CHECK_AGENT_ID=<id of Partner Deal Registration Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Inbound lead`, `Lead to route`, `Account` or `Deal registration`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `LD-1401:`, `LD-1411, to route:`, `ACC-1204:` or `DR-2203:`). Each full reply is what the agent's workflow form, its `workflow/step.py`, writes from the invented company's own read of the case and its answer to the save, on its date of 30 Nov 2026, built by a script; the Saved line says that it comes from the stand-in and that nothing was saved or changed. A case not held, and the lead not marked sales-ready, get the system's set reply.

```bash
DESK_CONFIG=../katonic-agent-catalog/sales/desks/leads-accounts/desk.config.json PORT=8752 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8752`, `PORT=8751`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's sales system sends it to `POST /api/intake` with the intake token: when a lead arrives (`inbound-lead`), a lead is marked sales-ready (`lead-qualified`), an account is created (`account-created`) or a partner submits a deal registration (`deal-registration`). Their events carry an id and a message, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in, on the engine's `main` at commit 4510e5e, by a script that called the engine's own functions and then drove the desk server over HTTP, with the stand-in platform on a port of its own; 793 checks, no fault.

- Through the engine's functions, for each of the twenty-seven demo cases: the kind's agent and instruction, each instruction set against the four sections of its agent's `instructions.md` word for word, the prompt the desk sends with the case's ask, the stand-in's reply, the rows the page reads (each row's check, sentence, rule and mark set against the company's own measure for the case), the mark's tone, the summary's first line, the proposal, the one button the proposal marks (or none), the chip, and that no reply holds a stored date or a field name. The set replies give no table and no proposal.
- Over HTTP, with `SEED_DEMO=true`: the twenty-seven cases in the order of the queue; each drafted by the stand-in, with the page's rows, proposal, chip and buttons as above; decisions a kind does not offer, and a decision with no note, refused; a decision of each kind on a case it fits (ready, to nurture, back to marketing, route, hold, merge, keep apart twice, approve, back to the partner, settle a record twice), with the status each gives; a closed case that takes no second decision and no new draft; a waiting case that is not drafted again until what came back is added, and is then drafted again; a send-back whose redo carries the note; four eyes on a case entered by hand; a case the stand-in has no reply for; the intake with a good token and a bad one; an invalid form; the register with who, when, the note and the draft version for each decision; and its export.
- The desk was then opened in a browser at 1300 wide and read by the builder: the queue with its three chips, the head of LD-1413 naming its control point, the case beside the draft, the count of marks and "Settle a record first" marked as the agent's proposal.

A person has not yet looked at the desk. Not yet done: the themes, a phone-width window, a reload, the row filter by a press of the count, and a check that the desk called nothing but the platform's chat, all of which the procurement desks' browser run covered; a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-seven demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
