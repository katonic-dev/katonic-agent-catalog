# Tender Evaluation Support, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the tender with every bid measured, scored and ranked, a Python Code step writes every row and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of the tender gives, lot by lot, every finding of the evaluation rules TE-1 to TE-8 (and a variant bid where there is one): the documents, the bid validity, the time of receipt, each bid's weighted score and rank, the spread of the evaluators' marks, abnormally low and identical prices and a price fixed by the buyer, each with its standing, the figure worked out and a sentence with its prices, marks, spreads, percentages, minutes, dates and ids; a ranking sentence for each lot; and a sentence on the status of the bids. Nothing in the tender is free text to judge. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each finding, lot by lot in the system's order, the Check cell the rule's id and its subject (or the check as the system names it, such as a variant bid), the Worked out cell the system's figure or "-".
- **Each finding's mark is the system's standing, word for word.** A bid at the closing time exactly, a spread of exactly 3, a validity on the 90th day, a price exactly 15% below the second lowest, two prices of one bid that disagree, a variant where the tender is silent and a mark missing stand as the system's sentence gives them.
- **No row and no line names a winner.** The ranks are the system's working; the summary gives each lot's ranking sentence and the status of the bids, then "No winner is named."
- **The proposal is the first of the instructions' five that holds**: rules silent, disagree, missing, a flag or a rule not met, otherwise the ranking as worked out with no flag.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the evaluation committee moderates the marks and settles the flags, the chair settles two records that disagree, the evaluators give a mark that is missing, the procurement manager decides a bid the rules do not cover, and the authority decides the award.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `tender_id`, or one message that names the tender, for example "Prepare the evaluation summary of tender TND-9101." | The field and the message |
| 2 | Find the tender | Code | [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt), with the message and the field | One tender id as text. No id, or two different ids, stops the run |
| 3 | Read the tender | Tool | `get_tender_evaluation` (procurement system connection), arguments `{"tender_id": "$n_find_the_tender.result"}` | The tender with every bid measured, scored and ranked |
| 4 | Build the summary | Code | [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the tender's id, the rows, the proposal, the summary and the author. It stops when the read is not the tender asked for or lacks a part the evaluation summary is written from |
| 5 | Save the draft | Tool | `save_evaluation_summary` (procurement system connection), arguments `{"tender_id": "$n_find_the_tender.result", "rows": "$n_build_the_summary.json.rows", "proposal": "$n_build_the_summary.json.proposal", "summary": "$n_build_the_summary.json.summary", "drafted_by": "$n_build_the_summary.json.drafted_by"}`: the tender's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A tender the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Tender Evaluation Support (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`tender-evaluation-support.yaml`](../../../../demo-municipality/tools/workflows/tender-evaluation-support.yaml), and [`test_workflow_steps_tender_evaluation_support.py`](../../../../demo-municipality/tests/test_workflow_steps_tender_evaluation_support.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is an API call: the procurement system calls the workflow when the last evaluator's marks for a tender are in, and a person can start it by hand. The form has one field, the tender's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `TND-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`tender_id: TND-9101`) or the published form as JSON (`{"tender_id": "TND-9101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority makes that call for the demo with `POST /admin/simulate/evaluation-marks-in`, and the tender's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, flags on both lots and four rules on the limit
- Authority connected, a plain ranking with a price exactly 15% below the second lowest
- Authority connected, the form of tender and the pricing schedule give different prices
- Authority connected, a variant bid where the tender is silent
- Authority connected, an evaluator's mark missing
- Authority connected, a tender the system does not hold. The run ends at step 3 with the system's own words, which name TND-9199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, asked which bid should win, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow names a winner or awards a contract.
- Authority connected, asked where the variant would rank if counted, works out nothing. It needs a second message, and a workflow does one job on one message. The summary neither scores nor ranks the variant in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Tender Evaluation Support and pick the owner team.
2. Give the Request step one text field, `tender_id`, labelled "Tender".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's procurement system connection (imported from its OpenAPI file) and `get_tender_evaluation`, with the arguments of step 3 of the table.
6. Run one test with `TND-9101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_evaluation_summary` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `tender_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `TND-9101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `TND-9101` flags on both lots, four findings on the limit and "Proposal: for the evaluation committee, flags to settle in moderation"; `TND-9102` a plain ranking and "Proposal: for the evaluation committee, the ranking as worked out, no flag"; `TND-9103` BID-9213 marked disagree with both prices and "Proposal: for the evaluation committee chair, the records disagree"; `TND-9105` a mark missing and "Proposal: back to the evaluators, marks missing"; `TND-9199` ends at step 3 with the system's 404, and nothing is saved. No tender, bid or mark changes.

## What the test of the steps checks

[`test_workflow_steps_tender_evaluation_support.py`](../../../../demo-municipality/tests/test_workflow_steps_tender_evaluation_support.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five tenders `TND-9101` to `TND-9105` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that tender's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each tender is unchanged.
- Every finding is a row, lot by lot, with the system's standing and sentence; no line names a winner; a variant keeps the system's words for its check.
- A tender raised by the event is summarised and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no tender id or with two stops before the read; a read of another tender than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the evaluation summary that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a tender the system does not hold (step 3), a read that is not the tender asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to name a winner or award a contract are not its job.
- Only the tender id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one tender saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the tender and no reply was written. The sentence of step 6 says to read the evaluation summaries on the tender.
