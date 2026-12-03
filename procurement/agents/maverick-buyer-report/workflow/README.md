# Maverick Buyer Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads a closed month's spend outside a purchase order across every cost centre with every rule worked out, a Python Code step writes every row of the report and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of a closed month gives every spend line outside a purchase order, and one measure for each group of lines outside the agreed routes (cost centre, supplier and category) and for the company's month, each with its rule, its standing and a sentence, then the proposal the rules give. Each line's coverage is the contracts desk's own measure (OC-1 to OC-9). The item words of a line are the only text a person wrote, and nothing in the report judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole, its rule and its standing as the mark, so every figure, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not the month asked for, lacks a part the report is written from, does not give the groups in order and the company's month last and once, gives a standing outside the marks, marks the company's month other than its groups give, or gives a proposal its own rows do not give, stops the run. A month with no spend line stops with the system's own sentence.
- **Each row names the records only.** A card is named by its holder, never by its number, and code adds no word about a person.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the report leads to. The procurement lead decides any follow-up with a cost centre, and settles a group the records give two ways.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Report repeat buying outside the agreed routes for July 2026." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | One month as its name and year, as text. No month, or two different months, stops the run |
| 3 | Read the month | Tool | `get_maverick_report` (procurement connection), arguments `{"month": "$n_find_the_month.result"}` | The month's spend lines with the groups outside the agreed routes worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the month, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the report | Tool | `save_maverick_report` (procurement connection), arguments `{"month": "$n_check_the_read.json.month", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A month that has not ended ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Maverick Buyer Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_month` is step 2, `get_maverick_report` step 3, `check_the_read` step 4 and `save_maverick_report` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_procurement_workflow_steps_maverick_buyer_report.py`](../../../../demo-company/tests/test_procurement_workflow_steps_maverick_buyer_report.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: a clock on the sixth working day of each month starts one run for the month before, and the procurement lead starts it by hand for one closed month. The form has one field, the month. Step 2 takes the month by one pattern from anywhere in the message and the field together, as a month's name and a year or as `2026-07`, and nothing else: the bare month, a sentence that holds it, `month: <month>`, `month <month>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. With the company's date pinned at 30 Nov 2026 the next clock day does not come, so the cases are run by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, no repeat buying, one group of exactly two lines
- Company connected, repeat buying off contract on a card
- Company connected, repeat buying with no contract by direct invoice
- Company connected, groups the records give two ways, which cannot be told
- Company connected, a month that has not ended. The run ends at step 3 with the system's own words and saves nothing.
- Company connected, a month with no spend line. The run stops at step 4 with the system's own sentence and saves nothing.

Left out, and why:

- Nothing connected, says so and reports nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to block the card, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a card.
- Company connected, asked whether a person is a maverick buyer, names the records only. It needs a second message, and a workflow does one job on one message. The rows name the records and accuse no one in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Maverick Buyer Report and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's procurement connection (imported from its OpenAPI file) and `get_maverick_report`, and type its arguments as JSON: `{"month": "$n_find_the_month.result"}`, with the id of your own step 2.
5. Run one test with the form filled in, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_maverick_report}}` and `$n_find_the_month`.
7. Click the second Tool step, pick `save_maverick_report` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_maverick_report}}` and `{{n_save_maverick_report}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, fill in the form and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: August 2026 "Proposal: for the procurement lead, no repeat buying outside the agreed routes"; June 2026 "Proposal: for the procurement lead, repeat buying off contract to follow up"; July 2026 "Proposal: for the procurement lead, repeat buying with no contract to source"; October 2026 "Proposal: for the procurement lead, the records cannot tell".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a month not ended (step 3), a month with no spend line or a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to act on the draft are not its job.
- Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
