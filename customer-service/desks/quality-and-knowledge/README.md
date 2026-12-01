# Quality and knowledge desk

The settings folder that turns the Katonic case desk into the quality and knowledge desk of a company's customer service team. Four kinds of case sit in one queue: the review of one call or chat, the review of a week's sample of them, a month's knowledge gaps and a month's feedback themes. Each kind goes to its own workflow. The quality and training lead, the knowledge base owner or the customer service lead decides. Self-Service Answer, the fourth agent of the group, is answered in chat and has no desk.

Tarnwell Group (an invented company), its customers, calls, chats, tickets, orders, help articles, contact topics and survey comments are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Conversation review | [Conversation Review](../../agents/conversation-review/README.md), the workflow for one conversation | The call or chat with its customer, topic, wrap-up code and ticket, and no adviser | One row for each step of the quality checklist QR-1 to QR-9: the identity check, the wrap-up code, the articles sent, each commitment, a refund promised, each hold, the ticket's id, the outcome, a request not to keep it | The quality and training lead |
| Weekly sample | [Conversation Review](../../agents/conversation-review/README.md), the workflow for a week's sample | The week and the sample's conversations | One row for each step QR-1 to QR-7 with its gaps and their topics, the gaps by topic, and a row of its own for each conversation at a control point, with records that disagree or that the rules do not cover | The quality and training lead |
| Knowledge gaps | [Knowledge Gap](../../agents/knowledge-gap/README.md) | The month and the contacts coded in it by topic | The topics answered by a current article in one row, then each other topic by its number: a gap, below the threshold, an article to review, a draft held, two articles that disagree, contacts coded Other, by the rules KG-1 to KG-9 | The knowledge base owner |
| Feedback themes | [Feedback Theme](../../agents/feedback-theme/README.md) | The month and its survey comments | One row for each theme FT-1 to FT-6 with its count, share, average and the month before's, then the comments in no theme, the names removed, each comment for the complaints handler and the comments not in English, by the rules FB-1 to FB-9 | The customer service lead |

The pack's design ([04-desks.md](../../spec/04-desks.md)) gives the quality and knowledge desk three kinds, with the weeks as cases of the conversation review. Here the week is a kind of its own, because the engine sends each kind to one agent, and Conversation Review is built as two workflows: a workflow has no Branch step, and a conversation and a week are read and saved by different operations (see the agent's [workflow README](../../agents/conversation-review/workflow/README.md)). Both kinds go to the quality and training lead and take the same decisions.

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Review conversation CHT-4401.", "Review the sample for the week of 23 Nov 2026.", "List the knowledge gaps for October 2026." or "Group the feedback for October 2026." The agent reads the record itself from the company's support system.

Each workflow's first Code step takes one pattern from the message: a call or chat id, a week, or a month. So no instruction holds an id, a date or a month, and each case's account names only its own conversation, or its own week or month. No case names an adviser.

## What the desk does not do

A decision on this desk records that the quality and training lead, the knowledge base owner or the customer service lead accepts, sends back or sets aside the agent's draft, and nothing more. It names and scores no adviser, contacts no customer, raises no refund, credit or replacement, changes no ticket or order, writes, changes and publishes no help article, and logs no complaint. The desk calls no change operation of the company. "Accept the review" records that the quality and training lead notes the gaps for training by step and topic. "Accept the list" records that the knowledge base owner plans the articles to write or review. "Accept the themes" records that the customer service lead shares them with the team. "Pass the comment to the complaints handler" records that the lead accepts the themes and passes the named comment on, and the complaints handler decides whether it is a complaint. The person who entered a case cannot decide it.

The adviser a conversation review is about must not see the review on the desk. The engine has no rule that hides one case from one member, so the desk is to be opened only to the quality and training lead, the knowledge base owner and the customer service lead, and no adviser is put in its access group. No case, no draft and no reply names an adviser, so a review shown by mistake points to no one.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind in the order of the scenario list: the seven conversations, then the conversation not held; the week of 23 Nov 2026, then the week running; for knowledge gaps and feedback themes, October, September and August 2026, then November 2026, which has not ended. Each line has the title (the kind, the record and the customer, the week or the month), when (the conversation's day, Monday's run, the month's run, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: CHT-4403 (a refund promised on ORD-4516 with no refund request or credit record) and the week of 23 Nov 2026 (the same conversation in its own row). Records disagree: CHT-4404 (the wrap-up code against TKT-4194) and the knowledge gaps of September 2026 (KB-12 against KB-27). Rules silent: CHT-4405 (asked not to be kept), the knowledge gaps of August 2026 (contacts coded Other) and the feedback themes of August 2026 (a comment not in English). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 not met" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Conversation review | met | Quiet: grey, a tick. A hold of exactly 180 seconds is met |
| Weekly sample | no gap | Quiet: grey, a tick |
| Feedback themes | reported | Quiet: grey, a tick. A theme of exactly 5 comments is reported |
| Knowledge gaps, feedback themes | listed | Quiet: grey, a tick |
| Conversation review | does not apply | Quiet: grey, a dash |
| Knowledge gaps, feedback themes | below the threshold | Quiet: grey, a dash |
| Weekly sample | gaps found | Amber, an exclamation mark: a gap to teach, not a person to blame |
| Knowledge gaps | gap, review due, draft held | Amber, an exclamation mark: an article to write or review, not a broken rule. A topic asked exactly 3 times is a gap |
| Feedback themes | moved, for complaints | Amber, an exclamation mark: an average that moved by 1.00 or more, or a comment for the complaints handler |
| Conversation review | not met | Red, a cross: the step does not keep to its rule. It names the step, never the adviser |
| Conversation review, weekly sample | control point | Blue, an exclamation mark: a record the rules name for a second look. It says nothing about any person |
| Every kind but feedback themes | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Conversation review, weekly sample | Accept the review | The review is accepted; the quality and training lead notes the gaps for training by step and topic. No adviser is named |
| Knowledge gaps | Accept the list | The list is accepted; the knowledge base owner plans the articles to write or review |
| Feedback themes | Accept the themes | The themes are accepted; the customer service lead shares them with the team |
| Feedback themes | Pass the comment to the complaints handler | The themes are accepted and the comment named for the complaints handler is passed on; the complaints handler decides whether it is a complaint |
| Conversation review, weekly sample, knowledge gaps | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a review, "no gap found" and "process gaps to note" each mark "Accept the review". On knowledge gaps, "gaps to write", "articles to review" and "no gap found" mark "Accept the list". On feedback themes, "themes ready" marks "Accept the themes" and "a comment for the complaints handler first" marks its own button. On a review and on knowledge gaps, "a control point first" and "the records disagree" mark "Settle a record first". "The rules do not cover it" marks no button on any kind: the customer service lead decides, and records the ruling in the note. Every decision takes a note. The server refuses a decision the kind does not offer.

## The eighteen demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| Conversation review, CHT-4401 | Every step met; KB-5 current; the commitment followed up on TKT-4191. No gap found |
| Conversation review, CHT-4402 | Identity checked after the first account detail; a commitment with no follow-up; TKT-4192 not given. Process gaps to note |
| Conversation review, CHT-4403 | KB-27 reviewed 400 days before, not current; "We'll refund the difference on ORD-4516." with no refund request or credit record: control point. A control point first |
| Conversation review, CHT-4404 | Resolved by the wrap-up code, open by TKT-4194; neither chosen. The records disagree |
| Conversation review, CHT-4405 | The customer asked that the chat not be kept: rules silent. The rules do not cover it |
| Conversation review, CALL-4311 | A hold of 180 seconds, exactly the limit, met. No gap found |
| Conversation review, CALL-4312 | A hold of 260 seconds, above 180, not met. Process gaps to note |
| Conversation review, CHT-4499 | Not held: two sentences |
| Weekly sample, the week of 23 Nov 2026 | SMP-2026-11-23, seven conversations: gaps for identity (1), articles (1), commitment (2), hold (1) and ticket id (1); by topic, missing or short items 3, returns for a change of mind 2, no topic 1; CHT-4403, CHT-4404 and CHT-4405 in rows of their own. A control point first |
| Weekly sample, the week of 30 Nov 2026 | The system's sentence: the week ends on 6 Dec 2026. Nothing saved |
| Knowledge gaps, October 2026 | TP-12 a gap (4); TP-13 a gap at exactly 3; TP-14 below the threshold (2); TP-9 review due (KB-16, 400 days); TP-15 draft held (KB-38). Gaps to write |
| Knowledge gaps, September 2026 | TP-7: 30 calendar days by KB-12, 28 days by KB-27; neither chosen. The records disagree |
| Knowledge gaps, August 2026 | TP-20, 3 contacts coded Other: rules silent. The rules do not cover it |
| Knowledge gaps, November 2026 | The system's sentence: November 2026 ends on 30 Nov 2026. Nothing saved |
| Feedback themes, October 2026 | FT-1 moved (average 1.75 against 3.33); FT-2 reported at exactly 5; FT-4 reported; FT-3, FT-5, FT-6 below the threshold; names removed from four comments. Themes ready |
| Feedback themes, September 2026 | FBK-4830, a formal complaint about invoice errors, for the complaints handler. A comment for the complaints handler first |
| Feedback themes, August 2026 | FBK-4835 not in English, counted apart: rules silent. The rules do not cover it |
| Feedback themes, November 2026 | The system's sentence: November 2026 ends on 30 Nov 2026. Nothing saved |

## What the engine cannot do here

- **One chip per case**, the first flag that fits, so the week of 23 Nov 2026, which holds a control point, a disagreement and a silence, shows only "Control point". Its account names all three.
- **No case can be hidden from one member.** The engine shows every case to everyone who can open the desk. Who opens it is set by the desk's access group, not by the case: see above.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: not met, control point, disagree and rules silent for a conversation; gaps found, control point, disagree and rules silent for a week; gap, review due, draft held, disagree and rules silent for knowledge gaps; moved, for complaints and rules silent for feedback themes.
- **The count's words are one setting for the whole desk**, so a mark has the same words in the count on every kind.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it. So does a week or a month that has not ended.
- **The answer box of a waiting case has one label for every kind**: "What was settled or completed".
- **The register shows the desk's own decision only**: what the lead, the owner or the complaints handler then does is not read back.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), as the procurement and sales desks. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/customer-service/desks/quality-and-knowledge/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
CONVERSATION_REVIEW_AGENT_ID=<id of the workflow Conversation Review, one conversation> \
REVIEW_SAMPLE_AGENT_ID=<id of the workflow Conversation Review, for a week's sample> \
KNOWLEDGE_GAP_AGENT_ID=<id of Knowledge Gap> \
FEEDBACK_THEME_AGENT_ID=<id of Feedback Theme> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Conversation review`, `Weekly sample`, `Knowledge gaps` or `Feedback themes`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `Conversation review, CHT-4401:`, `Weekly sample, the week of 23 Nov 2026:`, `Knowledge gaps, October 2026:` or `Feedback themes, October 2026:`). Each full reply is the reply the agent's workflow form writes: its `step.py` was run against the invented company at 30 Nov 2026, read the case, built the draft, had it saved by a fresh copy of the company and wrote the reply in the Output shape of the agent's instructions; then its Saved line was put in the stand-in's words, that nothing was saved. Every id, date, figure and sentence of the system in it is what the company returns. The short replies are the two sentences the instructions set for a conversation not held, and the system's sentence for a week or a month that has not ended with the sentence that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/customer-service/desks/quality-and-knowledge/desk.config.json PORT=8832 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8832`, `PORT=8831`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's support system sends it to `POST /api/intake` with the intake token, from its clocks: each Monday the week's review sample, on the first day of each month the knowledge gaps and on the second day the feedback themes of the month just ended. A conversation is reviewed when a member enters it. The clocks' events carry a week or a month, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in platform through the desk's own API, on the engine's `main` at commit 4510e5e, with the desk and the stand-in each on a local port and the desk trusting sign-in headers so that two members could be played: the eighteen demo cases in the order of the queue, each drafted by the workflow its kind names, with its rows, marks, proposal and chip set against its canned reply, the button each proposal marks, and the decisions and marks each kind offers; a decision of every kind on a case it fits (accept the review, settle a record first with what came back and the draft again, send back with the redo, accept the list, accept the themes, pass the comment to the complaints handler, a removal); decisions a kind does not offer, and a second decision on a closed case, refused by the server; a case entered by hand, with four eyes; a form with no kind, refused; and the register, with no employee id in it. All 290 checks passed. The company's own tests keep the settings in step: [`test_desk_support_quality.py`](../../../demo-company/tests/test_desk_support_quality.py) holds each canned reply to the reply the workflow's `step.py` writes against the company (each body posted to the company and accepted), each case to its agent's test message with one conversation, week or month for the workflow's first step, each instruction to the agent's sections word for word, and the cases and replies to naming no adviser and no name removed from a comment.

Not run: a headless browser through the screens (no browser automation was used), so the themes, the phone-width window, the row filter, search and the look of the marks and chips have not been seen; the intake by webhook; and a run against real agents on a platform. A person has not yet looked at the desk.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The eighteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
