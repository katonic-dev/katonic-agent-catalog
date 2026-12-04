# Indicator Sighting Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the indicator list, a Tool step reads it with every measure the security monitoring system works out, a Python Code step writes every row of the enrichment table and every line of its Summary from the fields and sentences the system gives, the security monitoring system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Security monitoring already does the whole of this job but the writing. One read of a list gives the list as held and what the system worked out: one measure for each indicator, with a standing in the words of the marks, a sentence with the stored lookup and each log entry that names it, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A log entry exactly 30 days before counts as a sighting**, with the system's sentence that says so.
- **Nothing outside the company is contacted**: the enrichment is the stored lookup or nothing.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the table leads to. The threat intelligence analyst decides whether a case is opened and whether an indicator is looked up.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `list_id`, or one message that names the indicator list, for example "Check the indicators of indicator list SEIX-9601 for sightings." | The message, with the form's field after it |
| 2 | Find the indicator list | Code | [`code-step-1-find-the-indicator-list.py.txt`](code-step-1-find-the-indicator-list.py.txt), with the message | The indicator list's id as text, such as SEIX-9601. No id, or two different ones, stop the run |
| 3 | Read the indicator list | Tool | `get_indicator_list_sightings` (monitoring connection), arguments `{"list_id": "$n_find_the_indicator_list.result"}` | The indicator list whole: the record as held and what the system worked out, with every measure |
| 4 | Build the table | Code | [`code-step-2-build-the-table.py.txt`](code-step-2-build-the-table.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the indicator list's id, the rows, the proposal, the Summary and the author. It stops when the read is not the indicator list asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_enrichment_table` (monitoring connection), arguments `{"list_id": "$n_build_the_table.json.list_id", "rows": "$n_build_the_table.json.rows", "proposal": "$n_build_the_table.json.proposal", "summary": "$n_build_the_table.json.summary", "drafted_by": "$n_build_the_table.json.drafted_by"}`: the indicator list's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the threat intelligence analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An indicator list the system does not hold ends the run at step 3**, with the system's own words, which name the indicator list and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Indicator Sighting Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`indicator-sighting-check.yaml`](../../../../demo-company-security/tools/workflows/indicator-sighting-check.yaml), and [`test_workflow_steps_indicator_sighting_check.py`](../../../../demo-company-security/tests/test_workflow_steps_indicator_sighting_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when security monitoring receives a list of indicators, the arrival `indicator-list` calls the workflow's webhook with the indicator list's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the indicator list, which is required. A run checks one indicator list.

Step 2 takes the indicator list's id by one pattern (`SEIX-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the indicators of indicator list SEIX-9601 for sightings.", the form's field after its id (`list_id: SEIX-9601` or `list_id SEIX-9601`), the form as JSON text (`{"list_id": "SEIX-9601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a bulletin on web application scanning, with two addresses sighted and a domain the store does not hold
- Company connected, a bulletin on stolen cloud keys, with a sighting exactly 30 days before and one a day outside
- Company connected, a bulletin on mail fraud, with nothing sighted
- Company connected, an indicator list the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to look an indicator up outside the company, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can reach anything outside the company.
- Company connected, a follow-up question on an entry a day outside the limit, answered briefly. It needs a second message. The row of the domain gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `list_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the indicator list", choose "Browse & pick a tool", pick the company's monitoring connection (imported from its OpenAPI file) and `get_indicator_list_sightings`, and press Attach. Check that the arguments read `{"list_id": "$n_find_the_indicator_list.result"}`.
4. Click the step "Save the draft", pick `save_enrichment_table` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `list_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEIX-9601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEIX-9601, 203.0.113.45 sighted and 203.0.113.46 sighted and portal-check.example no stored lookup, "Proposal: for the threat intelligence analyst, open a case for each indicator marked sighted"; SEIX-9602, 192.0.2.77 sighted and files-sync.example sighted, "Proposal: for the threat intelligence analyst, open a case for each indicator marked sighted"; SEIX-9603, nothing sighted, "Proposal: for the threat intelligence analyst, file the list: no indicator was sighted".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an indicator list the system does not hold (step 3), a message without one indicator list id (step 2), a read that is not the indicator list asked for or does not agree with itself (step 4). Nothing is saved in any of these. The threat intelligence analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to contact an indicator, are not its job.
- A message that carries its own account of the indicator list is not compared with the read. Only the indicator list's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one indicator list saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the indicator list and no reply was written. The sentence of step 6 says to read the drafts saved on the indicator list.
