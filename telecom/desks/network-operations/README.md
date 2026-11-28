# Network operations desk

The settings folder that turns the Katonic case desk into a desk for an operator's network operations team. Two kinds of case sit in one queue. A trouble ticket gets a summary of what the records hold about it. A closed incident gets the first draft of its review. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator in the invented country Meridia), its customers, its sites, its equipment, its tickets and its incidents are invented. Nothing here is a real fault or a real decision.

## The two kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Ticket | [Trouble Ticket Enrichment](../../agents/trouble-ticket-enrichment/README.md) | The trouble ticket with its notes | Sets out the alarms around the ticket and where each one sits, the changes on the same equipment, what depends on that equipment, the other open tickets and the similar past tickets. It names no cause | The engineer who owns the ticket |
| Incident review | [Post-incident Review](../../agents/post-incident-review/README.md) | The incident with its bridge notes | Writes the first draft of the review: the timeline with a source for every entry, what was affected, the cause as the records show it, the decisions taken, the gaps and the actions proposed | The incident manager |

Two more kinds belong to this desk in the design, Fault (Fault Diagnosis) and Security alert (Network Security). They join the desk when their groups are built.

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send, with the id: "Prepare the summary of trouble ticket TT-6001." or "Prepare the post-incident review of incident INC-8001." The agent reads the ticket or the incident itself from the operator's assurance system.

## What the desk does not do

The desk decides nothing about the network. A decision on the desk records that a person takes, sends back or sets aside the agent's draft.

- **"Add to the ticket" records the engineer's decision in the register.** It does not call the operator's `add_trouble_ticket_note` or `update_trouble_ticket_status`. The engineer adds the summary to the ticket in the assurance system.
- The desk names no cause and closes no ticket.
- "Accept the draft" issues nothing and sends the review to nobody. The incident manager owns the findings and the actions.
- The desk runs no test and touches no equipment.

## What the person sees

- **A queue of cases**, each with its id, its severity and its status. The time a case reached the desk is in the head of the case.
- **The case beside the draft.** The ticket with its notes, or the incident with its bridge notes, is on one side. The agent's draft is on the other. On a phone the case is folded, so the draft comes first.
- **One row for each finding**, with a mark. A ticket has a row for each alarm, each point worth a look and each group of services that depend on the equipment. An incident review has a row for each timeline entry that matters and for each gap. The time of the entry is the title of the row.
- **The agent's summary**, folded above the rows.
- **The review of an incident** on a card of its own under the table: the seven sections RV-1 to RV-7, with a box of its own when the text is edited.
- **The agent's proposal**, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason where a draft was sent back or set aside.

### The queue

The queue is ordered by severity (Critical, Major, Minor, then cases with no severity given), and then by the time the case reached the desk, earliest first. A ticket reaches the desk when it is created. A review reaches the desk when its incident is closed, and carries the severity of the incident's ticket. The engine lists the newest case first and cannot sort by a field of the case, so the demo cases are listed in that order by hand in `cases.json`. A case added later goes to the top of the list.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Ticket | related | An alarm on the ticket's equipment, at an end of its link or downstream of it. Also a service the system gives as affected, with its proof | Blue, a dot |
| Ticket | at the same site | An alarm at the same site and of another kind | Grey, a dot, a thin edge |
| Ticket | worth a look | A point the engineer should see: a change, a similar past ticket, another open ticket, planned work | Amber, an exclamation mark |
| Ticket | disagree | Two records say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| Ticket | missing | Something needed to place the fault that the records do not hold | Amber, a question mark |
| Ticket | checked, nothing found | Looked for and absent, by the system's own sentence | Grey, a dash, a thin edge |
| Ticket | not checked | The operator has no way to check it, as the system says | Amber, a question mark |
| Incident review | recorded | A record gives the entry, with its time and its source | Grey, a dot, a thin edge |
| Incident review | gap | A wait the system says is longer than the limit of the review format | Red, a cross |
| Incident review | disagree | Two records give different times for one step | Red, a not-equal sign |
| Incident review | not stated | No record says it: a step with no recorded time, or a cause no record states | Amber, a question mark |

A gap is red, not amber. The design puts a term that was missed with the red marks, the complaints desk of the insurance pack draws its mark "late" in red, and a gap is the same thing: a time limit that the system's own figure says was missed. No mark on this desk is green with a tick, because no mark is a pass. No mark names a cause. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Ticket | Add to the ticket | The engineer takes the summary for the ticket. The desk adds nothing to the ticket and changes no status |
| Incident review | Accept the draft | The incident manager accepts the draft review. Nothing is issued and the review goes to nobody |
| Both | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back for review |
| Both | No action | The reason. The draft is set aside and nothing changes on the ticket or the incident |

The server refuses a decision the kind does not offer. The person who entered a case by hand cannot decide it. No button is marked "Agent's proposal": the four proposals name who the draft is for and whether a point is open, and none of them is a step of this desk.

### A short reply

Where the assurance system holds no ticket or incident with the id, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows. The person sends it back or closes it with no action.

## The twelve demo cases

| Case | Kind | What the agent should find |
|---|---|---|
| INC-8004, Tallowby lost both ways to the core | Incident review | Two records give different restore times, 02:14 and 02:31: one row marked disagree, neither chosen. The cause of the failed link is recorded. Why the standby link was down is not covered. Proposal: for the incident manager to check |
| INC-8003, Tallowby Down radio site cut off | Incident review | A gap: 47 minutes from the first alarm to the first ticket, with no reason on record. The cause is recorded. Proposal: for the incident manager to check |
| INC-8002, Fenwick Lane cabinet cut off | Incident review | No record names a cause, and the time of the first action cannot be told: two rows marked not stated. Proposal: for the incident manager, with a cause the records do not show |
| INC-8001, Orchard Road cut off | Incident review | A complete record: eight rows marked recorded, the cause confirmed on site, no gap. Proposal: for the incident manager to check |
| TT-6006, the Fenwick Lane line terminal | Ticket | One alarm, 212 home lines, one service affected with its proof. Proposal: for the engineer who owns the ticket |
| TT-6002, the Marlow Reach router | Ticket | A change carried out 19 whole hours before the first alarm, first among the points worth a look. A change that is approved and not carried out, listed apart. Proposal: for the engineer who owns the ticket |
| TT-6001, a site-to-site connection down | Ticket | A clean case: five related alarms, a similar past ticket, four services in three groups. Proposal: for the engineer who owns the ticket |
| TT-6003, no mobile coverage | Ticket | The ticket names one site and the alarms are at another: one row marked disagree. One alarm is not in the alarm reference. Proposal: for the engineer, with a point that needs settling first |
| TT-6004, high processor load at Tallowby | Ticket | Three related alarms. A door alarm and an alarm raised during planned work are at the same site, never related. An alarm in another region has no row. No service is affected |
| TT-6005, slow internet access | Ticket | No alarm at all and no test on record: one row marked missing. Proposal: for the engineer, with a point that needs settling first |
| TT-6999 | Ticket | A short reply: the system holds no such ticket |
| INC-8999 | Incident review | A short reply: the system holds no such incident |

Between them: a case that goes straight through (TT-6001, INC-8001), one that goes back (any case, with a reason), one where the records name no cause (INC-8002) and one the system does not hold (TT-6999, INC-8999).

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), with the change that reads a table by its own header row (pull request 4, merged into `main` on 26 November 2026). Both tables here have five columns with the mark in the fifth. The settings use `routing` with decisions, marks and row labels for each kind, `draft.sections` for the review card, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` for the severity, `case.foldOnPhone` and `desk.documentLinkLabel`.

What the engine cannot do for this desk today:

- It reads a row whose second cell starts with a dash as the table's rule line and drops it, so the agent writes the words "no time recorded" in the Time cell of a review row that has no time, never "-".
- It cannot sort the queue by severity, so the demo cases are listed in order by hand.
- Its register does not keep the agent's proposal, so the register has no proposal column. The proposal stays on the case, which the register row names.
- It has one approving decision for a desk. "Add to the ticket" and "Accept the draft" are two decisions with two outcomes, so a ticket that was taken closes with a grey notice and an accepted review with a green one, and only an accepted review can be downloaded as a document.
- Without `draft.rowLabels.citation` it breaks a row's text into columns at every id. The setting is given here for that reason alone: no row has such a line.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/network-operations/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
TICKET_AGENT_ID=<id of Trouble Ticket Enrichment> \
REVIEW_AGENT_ID=<id of Post-incident Review> \
KATONIC_AGENT_ID=<either of the two, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `TICKET_AGENT_ID` | The agent for cases of the kind Ticket. If it is empty, drafting such a case fails and says which variable to set |
| `REVIEW_AGENT_ID` | The same, for Incident review |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is neither. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `SEED_DEMO` | `true` loads the twelve demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's assurance system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Ticket` or `Incident review`.

Build the two agents from [`trouble-ticket-enrichment`](../../agents/trouble-ticket-enrichment/README.md) and [`post-incident-review`](../../agents/post-incident-review/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the case title. Each follows the right answers of the assurance section of the invented operator's scenario list, and every id, time, figure and system sentence in it is what the invented operator returns when it is started with the date 28 November 2026. Each full reply says that it comes from the stand-in and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/network-operations/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the three agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the network operations team enters it, or the operator's assurance system sends it to `POST /api/intake` with the intake token: when a trouble ticket is opened, or when an incident is closed. The assurance system's own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 28 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e: the shape of the canned replies and of the two instructions, set against the agents' own instructions and tests; the queue and its order; the twelve demo cases with their rows, marks, review card and proposals, set against the right answers of the invented operator's scenario list and against what the operator returns; which agent and which instruction each kind used, and that the message names the record; a question to the agent; a draft sent back with a reason, and an edit of a review; every decision (add to the ticket, accept the draft, send back, no action) on a case it fits, and on a short reply; a decision the kind does not allow, refused by the server; the register and its export; filters and search; a case entered by hand, an invalid form and a kind the desk does not know; the themes, with the contrast of every mark measured in light and in dark; a phone-width window at 390 and 360; and a reload.

All 15 scenarios passed (556 checks), and the browser reported no error. An earlier run failed 4 checks on INC-8002: the engine dropped the two rows whose Time cell was "-". The agent now writes "no time recorded" there, and both rows are drawn.

The desk was looked at for visual design by the person who built it: every state at 1440 and at 390 wide, in light and in dark, as screenshots read at full size, the long phone pages cut into pieces.

Not yet done: a run against real agents on a platform. Neither agent is built on a cluster yet.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the two instructions |
| `cases.json` | The twelve demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
