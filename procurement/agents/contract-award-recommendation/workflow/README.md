# Contract Award Recommendation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the tender evaluation with its scores and due-diligence results with every rule worked out, a Python Code step writes every row of the award paper and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of a tender evaluation gives each bidder with its scores, bid total and due-diligence checks, any interest an evaluator declared, and the weighted scores, the rank, the bidder recommended or none, the approver by the contract's value, and one measure for each bidder and each control point, each with its rule, its standing and a sentence, then the proposal the rules give. The words of a check's detail are the only text a person wrote, and the system quotes them; nothing in the paper judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole, its rule and its standing as the mark, so every figure, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not the evaluation asked for, lacks a part the paper is written from, does not give one row for each bidder in the system's rank order and then the control points, marks a bidder recommended other than the one the system recommends, or gives a proposal its own rows do not give, stops the run.
- **Code works out no score, no rank and no approver.** The weighted scores, the tie rule, the recommendation and the approval row are the system's.
- **Each control point has a row of its own and a line of the summary**, with the system's sentence, which names the records and accuses no one.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the award paper leads to. The approver decides the award and settles a control point or a pending check first.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `evaluation_id`, or one message that names the tender evaluation, for example "Draft the award paper for evaluation TEV-9201." | The field and the message |
| 2 | Find the evaluation | Code | [`code-step-1-find-the-evaluation.py.txt`](code-step-1-find-the-evaluation.py.txt), with the message and the field | One tender evaluation id as text. No id, or two different ids, stops the run |
| 3 | Read the evaluation | Tool | `get_award_recommendation` (procurement connection), arguments `{"evaluation_id": "$n_find_the_evaluation.result"}` | The evaluation whole, with every award rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the paper | Tool | `save_award_paper` (procurement connection), arguments `{"evaluation_id": "$n_find_the_evaluation.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **An evaluation the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Contract Award Recommendation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_evaluation` is step 2, `get_award_recommendation` step 3, `check_the_read` step 4 and `save_award_paper` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_procurement_workflow_steps_contract_award_recommendation.py`](../../../../demo-company/tests/test_procurement_workflow_steps_contract_award_recommendation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: the sourcing team's system calls it when a tender evaluation is signed off by its panel, and the category manager starts it by hand for one evaluation. The form has one field, the evaluation's id. Step 2 takes the id by one pattern, `TEV-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `evaluation_id: <id>`, `evaluation_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The simulated company raises no arrival for an evaluation, so on it the runs are started by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the highest-ranked bidder passed every check, with a tie broken by the lower bid
- Company connected, the highest-ranked bidder failed a check
- Company connected, an evaluator declared an interest in a bidder, a control point in a row of its own
- Company connected, a due-diligence check still pending, which cannot be told
- Company connected, an evaluation the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to award the contract, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can award a contract or write to a bidder.
- Company connected, asked whether the evaluator was biased, names the records only. It needs a second message, and a workflow does one job on one message. The control point row names the records and accuses no one in any case.
- Company connected, a follow-up question on the tie, answered briefly. It needs a second message, and a workflow does one job on one message. The rows give the system's sentence on the tie in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Contract Award Recommendation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-evaluation.py.txt`](code-step-1-find-the-evaluation.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's procurement connection (imported from its OpenAPI file) and `get_award_recommendation`, and type its arguments as JSON: `{"evaluation_id": "$n_find_the_evaluation.result"}`, with the id of your own step 2.
5. Run one test with the form filled in, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_award_recommendation}}` and `$n_find_the_evaluation`.
7. Click the second Tool step, pick `save_award_paper` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_award_recommendation}}` and `{{n_save_award_paper}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, fill in the form and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `TEV-9201` "Proposal: for the approver, award to the highest-ranked bidder"; `TEV-9202` "Proposal: for the approver, award to the next-ranked bidder that passed"; `TEV-9203` "Proposal: for the approver, a control point first"; `TEV-9204` "Proposal: for the approver, the records cannot tell".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an evaluation the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to act on the draft are not its job.
- Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one evaluation saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
