# Macro and Template Audit, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the set from the message and the form, a Tool step reads the set with every template rule worked out, a Python Code step writes every row of the audit and every line of the summary from the fields and sentences the support system gives, the support system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The support system already does the whole of this job but the writing. One read of a template set gives a head sentence and one measure for each template: each policy value it quotes against the value in force, and its last review against the 180 days allowed; each with its rule, its standing and a sentence, then the proposal the rules give. The policy values a template quotes are recorded with it, so no wording needs reading. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the support system's fields and sentences.** The rows are the support system's measures, in its order, each with the support system's sentence whole, its rule and its standing as the mark, so every value, date, count of days and id is the support system's.
- **The read is held together before anything is saved.** A read that is not the set asked for, lacks a part the audit is written from, gives a standing outside the four marks, or a proposal its own rows do not give, stops the run.
- **Every template out of date, with its review due or that cannot be told is named in the summary** with the system's sentence.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the support system's own proposal.
- **The reply matches the draft.** It is written only when the support system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the audit leads to. The service quality lead decides each change to a template, and has a policy added to the list or a review recorded where one is missing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `set`, or one message that names the set, for example "Audit the template set TPS-4951." | The field and the message |
| 2 | Find the set | Code | [`code-step-1-find-the-set.py.txt`](code-step-1-find-the-set.py.txt), with the message and the field | One set id as text. No id, or two different ids, stops the run |
| 3 | Read the set | Tool | `get_macro_and_template_audit` (support connection), arguments `{"set_id": "$n_find_the_set.result"}` | The set, with every template rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the set of step 2 | Every field of the save as one JSON object: the set, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_macro_and_template_audit` (support connection), arguments `{"set_id": "$n_find_the_set.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field of the body by itself | The support system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the support system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A set the support system does not hold ends the run at step 3**, with the support system's own words: a failed step ends a workflow.
- **The author on the draft is "Macro and Template Audit (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_set` is step 2, `get_macro_and_template_audit` step 3, `check_the_read` step 4 and `save_macro_and_template_audit` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_workflow_steps_macro_and_template_audit.py`](../../../../demo-company/tests/test_workflow_steps_macro_and_template_audit.py) holds it to the simulated company and each code file to it.

## The trigger

The agent is started by hand, by the service quality lead or the knowledge base owner. The form has one field, the set. Step 2 takes the set id from anywhere in the message and the field together: the bare id, a sentence that holds it, `set: <id>`, `set <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no model step, so there is no prompt. The section above says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a value that is not the one in force
- Company connected, a review exactly at 180 days and one at 181
- Company connected, a policy the list does not hold cannot be told
- Company connected, a value changed after the last review and quoted as in force, every template current
- Company connected, a template with no review recorded cannot be told
- Company connected, a set the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and audits nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to rewrite the template, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a template.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Macro and Template Audit and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-set.py.txt`](code-step-1-find-the-set.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's support connection (imported from its OpenAPI file) and `get_macro_and_template_audit`, and type its arguments as JSON: `{"set_id": "$n_find_the_set.result"}`, with the id of your own step 2.
5. Run one test with a set, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_macro_and_template_audit}}` and `$n_find_the_set`.
7. Click the second Tool step, pick `save_macro_and_template_audit` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_macro_and_template_audit}}` and `{{n_save_macro_and_template_audit}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field a set and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: TPS-4951 "Proposal: for the service quality lead, the out of date templates first"; TPS-4952 "Proposal: for the service quality lead, the reviews due"; TPS-4953 and TPS-4955 "Proposal: for the service quality lead, the templates that cannot be told first"; TPS-4954 "Proposal: for the service quality lead, every template current".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a set the support system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to change a template are not its job.
- A run that is started twice for one set saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
