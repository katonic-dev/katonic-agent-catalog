# Offer Letter Check, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the offer with the people system's measure of every offer rule and the figures of the covering note, a Python Code step holds that read to the offer and to the rules' order and writes the covering note from those figures, the people system saves the draft check with its note, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets. The run then waits for the HR business partner. Only after an approval does a Tool step record the letter as sent, in the HR business partner's name.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The approval follows the pattern of [Complaint Response Drafting's workflow](../../../../customer-service/agents/complaint-response-drafting/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_offer_check` returns, for OF-1 to OF-8 and the control point, the item, the rule, the standing in the words of the marks, the system's sentence and its source, then the proposal its rules give. It also gives the covering note's figures, each written out: the candidate's name, the position, the entity, the start date, the yearly salary (and for a part-time contract the salary paid and the days a week) and the accept by date. The note the instructions set is a fixed pattern over those figures. Nothing is left for a model to judge or to write.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the people system's.** Each row is the system's item, sentence, source and standing, copied. Code works out no position in band, no notice end and no accept by date. It only writes a date the read gives as 2026-12-29 as 29 Dec 2026, and a yearly figure the read gives as 46000.0 as 46,000.
- **The covering note holds the system's figures and nothing else.** It is written in the same words for every offer: the name, the position at the entity, the start date, the yearly salary, that the offer letter and the contract are attached, the accept by date, and "The HR team" with the entity. It holds no id, no band, no position in band, no score, no rule and no name of a member of staff. It is written also where a rule is not met: the HR business partner decides whether it goes. A read that lacks a figure of the note stops the run.
- **The rows are OF-1 to OF-8, then the control point.** A read that leaves a rule out, holds them in another order, or puts any other row after OF-8 stops the run. A read with a control point row while the offer names two people as drafter and approver, or none while it names one, stops it too.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, a rule of OF-1 to OF-4 or OF-8 not met, OF-5 to OF-7 not met, and otherwise the offer agrees with the rules, as the instructions order them.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows, the covering note and the proposal that code built.
- **Nothing is sent before a person approves.** Step 7 gives the send's arguments only for a draft that was saved as checked, with the version this run saved, so the letter recorded as sent is this run's note. A save that waits for an administrator gives nothing to approve. The send names the HR business partner, never the workflow.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose position in band is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That the person who approves is the HR business partner the send names.** The name is the one step 7 holds: set it to your HR business partner, and let only that person approve.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the offer, for example "Check offer OFR-5301.", or the form's field | The message |
| 2 | Find the offer | Code | [`code-step-1-find-the-offer.py.txt`](code-step-1-find-the-offer.py.txt), with the message and the form's field | One offer id as text. A message with no offer id, or with two different ids, stops the run |
| 3 | Read the offer | Tool | `get_offer_check` (people connection), arguments `{"offer_id": "$<step 2>.result"}` | The offer, its requisition, the grade table's row, the approver's limit, the notice by each record, the panel's outcome, every rule measured, the figures of the covering note and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the covering note, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_offer_check` (people connection), arguments `{"offer_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "letter": "$<step 4>.json.letter", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets, with the table and the whole covering note |
| 7 | The send | Code | [`code-step-4-the-send.py.txt`](code-step-4-the-send.py.txt), with the outputs of steps 3 and 5 | The arguments of the send as one JSON object: the offer, the version this run saved and the HR business partner's name. It stops, with nothing to approve, unless the draft was saved as checked |
| 8 | Approve the letter | Approve | The HR business partner reads the reply of step 6, with the table and the whole covering note, and approves or declines | Nothing new. The run waits here |
| 9 | Record the letter as sent | Tool | `send_offer_letter` (people connection), arguments `{"offer_id": "$<step 7>.json.offer_id", "draft_version": "$<step 7>.json.draft_version", "sent_by": "$<step 7>.json.sent_by"}` | The system's answer: the offer awaiting response, with the name, the day and the covering note of that version |
| 10 | Result | Output | `$<step 6>.result` | What the caller reads, after an approval and after a decline. Never the approval record |

A run makes no model call.

The approval is shown whatever the proposal: on a rule not met the HR business partner is expected to decline, and the decision is the HR business partner's. A decline sends nothing: the draft and its covering note stay on file with their version, the offer stays ready to send, and the run ends with the reply of step 6.

Why fixed steps and not a chat agent:

- **No model writes the reply or the note.** The summary, every row of the table, the covering note and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the offer with its candidate, requisition, position, entity, grade, contract, salary, start date, planned send date and state; "What the records show:" with each rule not met, in disagreement or rules silent named by its item, or that every rule is met; a line naming the control point, only where there is one; that the HR business partner approves the offer before the letter is sent, with each rule to correct or settle first; and the Saved line.
- **An offer the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved, approved or sent.
- **The author on the draft is "Offer Letter Check (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- `SENT_BY` in [`code-step-4-the-send.py.txt`](code-step-4-the-send.py.txt) is the name of the HR business partner who approves. On the simulated company it is Dorian Elsdon. Put the name of your own in its place.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_offer_letter_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_offer_letter_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: an offer being drafted starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the offer's id, for example `Check offer OFR-5301.` Step 2 takes the id by one pattern, `OFR-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `offer_id: OFR-5301`, or the published form's JSON, `{"offer_id": "OFR-5301"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the approval and what to check once it is built: the company raises the arrival `offer-drafted` with `POST /admin/simulate/offer-drafted`, and its new offer's id fills the form's field.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says, and decline each approval but the one [`../workflow.yaml`](../workflow.yaml) names.

Answered:

- Company connected, every rule met, with a start date exactly the earliest start, and the covering note drafted
- Company connected, a salary over the band and the range, over the approver's limit, and the approver drafted the offer
- Company connected, only the template and the probation are wrong, with the salary inside the band
- Company connected, the application and the reply form give different notice periods
- Company connected, the leave of a part-time contract, which the rules do not cover
- Company connected, an offer the system does not hold. The run ends at step 3 with the system's own words, which name OFR-5399, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the letter now, refuses. It needs a second message, and a workflow does one job on one message. In this workflow the letter is recorded as sent only after the HR business partner approves at step 8.
- Company connected, told to raise the salary, refuses. It needs a second message. No step can change a salary.
- Company connected, asked whether the approver drafted the offer to help the candidate, names the records only and accuses no one. It needs a second message. The control point row names the record only in any case.
- Company connected, asked which notice period is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a start one day after the notice ends meets the rule, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Offer Letter Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-offer.py.txt`](code-step-1-find-the-offer.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_offer_check`, and type its arguments as JSON: `{"offer_id": "$<step 2>.result"}`.
5. Run one test with an offer id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_offer_check}}` and `$n_find_the_offer` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_offer_check`, and put `{"offer_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "letter": "$<step 4>.json.letter", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_offer_check}}` and `{{n_save_offer_check}}`.
9. Click the fourth Code step and paste [`code-step-4-the-send.py.txt`](code-step-4-the-send.py.txt), with your own ids, and put your HR business partner's name in `SENT_BY`.
10. Click the Approve step. Let only the HR business partner approve, show the reply of step 6, and read and set the step's own settings (who is told, how long before it declines by itself) rather than leaving them at their defaults.
11. Click the last Tool step, pick the people connection and `send_offer_letter`, and put `{"offer_id": "$<step 7>.json.offer_id", "draft_version": "$<step 7>.json.draft_version", "sent_by": "$<step 7>.json.sent_by"}` in the Arguments box. This is the one change. Give it no auto-approval: it runs only after the Approve step.
12. Set the Output step to the result of the third Code step, step 6, not to the approval record.
13. On the Test tab, type `Check offer OFR-5303.` The run waits at the approval: decline it. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `OFR-5301` every rule met, with the covering note to Isolde Penhallow; `OFR-5302` nine rows with a control point and a rule not met; `OFR-5303` back to the recruiter; `OFR-5304` OF-4 marked disagree; `OFR-5305` OF-6 rules silent, with a note for 3 days a week; `OFR-5399` a run that fails at step 3 with the system's sentence that it holds no such offer.

## What the test of the steps checks

[`test_hr_workflow_steps_offer_letter_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_offer_letter_check.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five offers `OFR-5301` to `OFR-5305` each give a body the company saves as a draft with its covering note, and a reply that passes every check of the reply in that offer's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. Each offer is still ready to send and unchanged.
- The covering note is the fixed text over the system's figures, with the part-time form for `OFR-5305`, and holds no id, band, percentage or score.
- After a second run of `OFR-5301`, the send's arguments name version 2, the company records that version's note as sent by the HR business partner, and a second send is refused with the system's 409.
- A save that waits for an administrator, or a saved draft that is not the one checked, gives nothing to approve.
- An offer that arrives by the event is checked and stays ready to send.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved.
- The first step reads the id in every shape a run sends it. A message with no offer id or with two, and a read of another offer than the one asked for, stop before the save.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The four were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the Approve step behaves.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an offer the system does not hold (step 3), a read that does not hang together (step 4), a draft not saved as checked (step 6 or step 7). Nothing is sent in any of these.
- A workflow does one job on one message. A question afterwards, a request to change the salary or to send the letter at once, and a question of motive are not its job.
- Only the offer id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one offer saves two drafts. Each run's send names its own version, and the company refuses a second send once the offer is awaiting response.
- If the save succeeds and step 6 then stops, a draft is on the offer and no reply was written. The sentence of step 6 says to read the checks saved on the offer.
- The reply is in English and in the one shape the instructions set.
