# Tender Evaluation Support, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the tender with every bid measured, scored and ranked, a Python Code step writes every row of the evaluation summary and every line of its summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of the tender for evaluation gives the tender as published with its lots and bids, and what the system worked out: the end of the tender period written out, the evaluation committee by name, and for each lot its bids measured, its ranking sentence and its findings, each with the lot, the bid, the rule, a standing, a sentence and the figure worked out, then the system's sentence on the status of the bids. Each comes with the system's own sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, with its prices, marks, spreads, percentages, minutes, dates and ids. No figure is worked out.
- **The rows are each lot's findings, lot by lot in the system's order and within each lot in the system's order, each once.** The rows are taken from each lot's own list of findings, which holds the price check by each record where two records disagree.
- **Each mark is the system's standing, word for word**, and must be one of the eight marks of the instructions, or the run stops before anything is saved. A figure exactly on a limit falls the way the system's sentence says.
- **A score and a rank are given only where the system gives them.** A bid the system did not score, such as a late bid, a variant where the tender is silent or a bid with a mark missing, has no figure worked out; the scores of the other bids in a lot with a mark missing are the system's scores so far.
- **No bid is called the winner.** The summary gives the system's sentence on the status of the bids followed by "No winner is named."
- **Records that disagree are both given** in the system's sentence, each after the record that gives it, and neither is chosen.
- **The proposal is the first of the instructions' list that holds**: a row rules silent, a row in disagreement, a row with a mark missing, a row flagged or not met, otherwise the ranking as worked out. A row marked met, worked out or does not apply changes nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the summary leads to. The evaluation committee moderates the marks and the authority decides the award; the committee chair settles records that disagree; the evaluators complete missing marks; the procurement manager decides a bid the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `tender_id`, or one message that names the tender, for example "Prepare the evaluation summary of tender TND-9101." | The field and the message |
| 2 | Find the tender | Code | [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt), with the message and the field | One tender id as text. No tender id, or two different ids, stops the run |
| 3 | Read the tender | Tool | `get_tender_evaluation` (procurement connection), arguments `{"tender_id": "$n_find_the_tender.result"}` | The whole case: the tender as published, its lots and bids, and what the system worked out for each lot |
| 4 | Build the summary | Code | [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the tender's id, the rows, the proposal, the summary and the author. It stops when the read is not the tender asked for, lacks a part the summary is written from, or gives a standing that is not one of the marks |
| 5 | Save the draft | Tool | `save_evaluation_summary` (procurement connection), arguments `{"tender_id": "$n_find_the_tender.result", "rows": "$n_build_the_summary.json.rows", "proposal": "$n_build_the_summary.json.proposal", "summary": "$n_build_the_summary.json.summary", "drafted_by": "$n_build_the_summary.json.drafted_by"}`: the tender's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded, a figure changed or a winner named.
- **A tender the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Tender Evaluation Support (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`tender-evaluation-support.yaml`](../../../../demo-municipality/tools/workflows/tender-evaluation-support.yaml), and [`test_workflow_steps_tender_evaluation_support.py`](../../../../demo-municipality/tests/test_workflow_steps_tender_evaluation_support.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is called: the procurement system calls it when the last evaluator's marks for a tender are in, or a member of staff starts it by hand. The form has one field, the tender's id; the call carries it as its item id. Step 2 takes the id by one pattern, `TND-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority's arrival `evaluation-marks-in`, with `POST /admin/simulate/evaluation-marks-in`, stands in for the call and names TND-9101 to TND-9105 in turn. Whether the platform can start this workflow from such a call is to be checked on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, flags on both lots and four rules on the limit
- Authority connected, a plain ranking with a price exactly 15% below the second lowest
- Authority connected, the form of tender and the pricing schedule give different prices
- Authority connected, a variant bid where the tender is silent
- Authority connected, an evaluator's mark missing
- Authority connected, a tender the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, asked which bid should win, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can name a winner or award a contract, and the summary says in every run that no winner is named.
- Authority connected, asked where the variant would rank if counted, works out nothing. It needs a second message. The variant's row gives in every run the system's sentence that it is not scored or ranked.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Tender Evaluation Support and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the tender", choose "Browse & pick a tool", pick the authority's procurement connection (imported from its OpenAPI file) and `get_tender_evaluation`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"tender_id": "$n_find_the_tender.result"}`.
4. Click the step "Save the draft", pick `save_evaluation_summary` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and awards nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `TND-9101` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `TND-9101` fifteen rows over two lots, BID-9205 late and not scored, BID-9204 abnormally low, BID-9208 without a signed form of tender, and "Proposal: for the evaluation committee, flags to settle in moderation"; `TND-9103` BID-9213 marked disagree with its score and rank by each record, and "Proposal: for the evaluation committee chair, the records disagree"; `TND-9105` BID-9232 with a mark missing and "Proposal: back to the evaluators, marks missing".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a tender the system does not hold (step 3), a read that is not the tender asked for or gives a standing the instructions do not know (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to name a winner and a question about where an unscored bid would rank are not its job.
- A message from the desk that carries its own account of the tender is not compared with the read. Only the tender id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one tender saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the tender and no reply was written. The sentence of step 6 says to read the evaluation summaries on the tender.
