# Service Level Breach Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the day from the message and the form, a Tool step reads the open queue the ticketing system recorded at the close of that day with every service level rule worked out, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the support system gives, the support system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The support system already does the whole of this job but the writing. One read of a day gives a head sentence and one measure for each ticket open at the close of the day: its first response and its resolution against their targets at its priority, with its rule, its standing (within, about to breach, breached, cannot tell) and a sentence that gives the reason, then the proposal the rules give. No text a person wrote needs judging. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the support system's fields and sentences.** The rows are the support system's measures, in its order, each with the support system's sentence whole, its rule and its standing as the mark, so every time, date and id is the support system's.
- **The read is held together before anything is saved.** A read that is not the day asked for, lacks a part the review is written from, gives a standing outside the four marks, or a proposal its own rows do not give, stops the run.
- **Every ticket breached, about to breach or with no priority is named in the summary** with the system's sentence, which gives the reason.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the support system's own proposal.
- **The reply matches the draft.** It is written only when the support system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The team leader decides what to do about each ticket, and has a priority recorded where a ticket has none.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `day`, or one message that names the day, for example "Review the service levels at the close of 25 Nov 2026." | The field and the message |
| 2 | Find the day | Code | [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt), with the message and the field | One day as text, written 2026-11-25. No day, or two different days, stops the run |
| 3 | Read the queue | Tool | `get_service_level_breach_review` (support connection), arguments `{"day": "$n_find_the_day.result"}` | The day's end-of-day queue, with every service level rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the day of step 2 | Every field of the save as one JSON object: the day, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_service_level_breach_review` (support connection), arguments `{"day": "$n_find_the_day.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field of the body by itself | The support system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the support system's fields, so code writes it, and a row cannot be left out, a standing judged again or a time changed.
- **A day the support system holds no queue for ends the run at step 3**, with the support system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Service Level Breach Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_day` is step 2, `get_service_level_breach_review` step 3, `check_the_read` step 4 and `save_service_level_breach_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_workflow_steps_service_level_breach_review.py`](../../../../demo-company/tests/test_workflow_steps_service_level_breach_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent is started by hand, by the team leader. The form has one field, the day. Step 2 takes the day from anywhere in the message and the field together, written 2026-11-25 or 25 Nov 2026 (or 25 November 2026): the bare day, a sentence that holds it, `day: <day>`, `day <day>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no model step, so there is no prompt. The section above says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every ticket within its targets, a resolution due two days later does not fire
- Company connected, two first responses breached, one never given and one given late
- Company connected, a resolution breached and one about to breach the next day
- Company connected, a first response due on the day reviewed is about to breach, not breached
- Company connected, a ticket with no priority cannot be told
- Company connected, a day the system holds no queue for. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to escalate the breached tickets, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can escalate or assign a ticket.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Service Level Breach Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's support connection (imported from its OpenAPI file) and `get_service_level_breach_review`, and type its arguments as JSON: `{"day": "$n_find_the_day.result"}`, with the id of your own step 2.
5. Run one test with a day, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_service_level_breach_review}}` and `$n_find_the_day`.
7. Click the second Tool step, pick `save_service_level_breach_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_service_level_breach_review}}` and `{{n_save_service_level_breach_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field a day and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: 23 Nov 2026 "Proposal: for the team leader, every ticket within its targets"; 24 Nov 2026 two tickets breached and "Proposal: for the team leader, the breached tickets first"; 25 Nov 2026 one breached and one about to breach, the same proposal; 26 Nov 2026 "Proposal: for the team leader, the tickets about to breach first"; 27 Nov 2026 a ticket with no priority and "Proposal: for the team leader, the tickets with no priority first".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a day the support system holds no queue for (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to escalate or assign a ticket are not its job.
- A run that is started twice for one day saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
