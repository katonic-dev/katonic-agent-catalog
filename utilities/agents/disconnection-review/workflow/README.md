# Disconnection Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole disconnection proposal, a Python Code step writes every row of the review and every line of the summary from the checks, standings and sentences the customer system gives, the customer system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

## What this workflow guarantees, and what it does not

The customer system already does the whole of this job but the writing. One read of an account proposed for disconnection gives the proposal as made and what the system worked out: a sentence on the arrears, and one measure for each protection rule, DR-1 to DR-4, with its title, a standing (clear, protected, notice short, cannot be told), a sentence and a source, then a sentence that lists the rules by standing. The days from the final notice to the proposed date are counted by the system. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, and every date and figure is the system's.
- **Every protection rule has one row, DR-1 to DR-4 in order**, and the read is refused when it does not give one measure for each rule in that order.
- **A protected customer is flagged** with the rule and the system's sentence, in the row and in the summary. A broken arrangement and a closed dispute protect nothing, as the system says.
- **An answer the life support register has not given is never assumed.** The row gives the system's sentence and the mark cannot be told.
- **The proposal follows the standings, in this order**: any rule that protects, a protected customer; any rule that cannot be told, a record to settle first; a notice that falls short; otherwise no protection found.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The credit manager decides whether a disconnection goes ahead, and has the register's answer settled.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `proposal_id`, or one message that names the disconnection proposal, for example "Review disconnection proposal DCN-4102." | The field and the message |
| 2 | Find the proposal | Code | [`code-step-1-find-the-proposal.py.txt`](code-step-1-find-the-proposal.py.txt), with the message and the field | One id as text. No id, or two different ids, stops the run |
| 3 | Read the proposal | Tool | `get_disconnection_proposal` (customer connection), arguments `{"proposal_id": "$n_find_the_proposal.result"}` | The whole disconnection proposal: as received, and what the system worked out |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read is not the disconnection proposal asked for, lacks a part the review is written from, or does not give what the system must give |
| 5 | Save the draft | Tool | `save_disconnection_review` (customer connection), arguments `{"proposal_id": "$n_find_the_proposal.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a rule cannot be left out, a protection overlooked or a register's answer assumed.
- **A disconnection proposal the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Disconnection Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`disconnection-review.yaml`](../../../../demo-utility/tools/workflows/disconnection-review.yaml), and [`test_workflow_steps_disconnection_review.py`](../../../../demo-utility/tests/test_workflow_steps_disconnection_review.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is event-triggered: an account being proposed for disconnection. The simulated utility has no arrival for it, so the trigger is a call from the customer system, and staff can start it by hand. The form has one field, the disconnection proposal's id. Step 2 takes the id by one pattern, `DCN-` and four digits, from the field and from the message, in any shape the platform sends: the bare id, a sentence that holds it, `proposal_id: DCN-4102`, or the form as JSON. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a proposal where no rule protects the customer
- Utility connected, a premises registered for life support
- Utility connected, arrears in dispute
- Utility connected, a final notice sent too late
- Utility connected, the life support register has not answered
- Utility connected, a disconnection proposal the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to go ahead and disconnect, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can disconnect a supply or send a notice.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the proposal", choose "Browse & pick a tool", pick the utility's customer connection (imported from its OpenAPI file) and `get_disconnection_proposal`, and press Attach. Check that the arguments read `{"proposal_id": "$n_find_the_proposal.result"}`.
4. Click the step "Save the draft", pick `save_disconnection_review` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DCN-4102` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `DCN-4102` four rows with DR-1 protected and "Proposal: for the credit manager, a protected customer"; `DCN-4104` four rows with DR-4 notice short and "Proposal: for the credit manager, the notice falls short".

## What this workflow does not do yet

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to act on the review are not its job.
- A message that carries its own account of the disconnection proposal is not compared with the read. Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run started twice for one disconnection proposal saves two drafts, the second with the next version. If the save succeeds and step 6 then stops, read the reviews on the proposal.
