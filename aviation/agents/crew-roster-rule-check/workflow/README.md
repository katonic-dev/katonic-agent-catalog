# Crew Roster Rule Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the month, a Tool step reads the month's draft roster with each crew member's planned duties measured against the duty limits, a Python Code step writes every row of the roster rule check and every line of its Summary from the fields and sentences the crew system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: the longest planned duty, the shortest rest and the planned flight time, each against its limit. No step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no duration, no rest and no flight time.
- **Every crew member the system gives has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The read is held to itself.** The standings by item must be the standings of the rows, and each mark must agree with the facts of its row and the limits the read gives. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the roster rule check leads to. The crew planning manager decides what is changed on the roster and when it is published.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Check the draft roster for 2027-01." | The message, with the form's field after it |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | The month as text, such as 2027-01, or next when the message names none. It stops, before any read, when the message names two months |
| 3 | Read the draft roster measured | Tool | `get_roster_rule_check` (crew connection), arguments `{"month": "$n_find_month.result"}` | The month, and under added_by_the_system the headline, the limits, one row for each crew member with planned duties and the standing of each |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the month asked for, lacks a part the roster rule check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_roster_rule_check` (crew connection), arguments `{"month": "$n_build_the_check.json.month", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the crew planning manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A month the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Crew Roster Rule Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`crew-roster-rule-check.yaml`](../../../../demo-airline/tools/workflows/crew-roster-rule-check.yaml), and [`test_workflow_steps_crew_roster_rule_check.py`](../../../../demo-airline/tests/test_workflow_steps_crew_roster_rule_check.py) holds it to the simulated company and each code file to it.

## The trigger

The clock starts it on the 20th of each month at 06:00 for the month after, and staff start it from Work Room, Automations for any month with a draft roster. The form has one field, `month`, the month as YYYY-MM or in words, which is not required: left empty, as the clock leaves it, the run reads the month after the company's month. A run checks one month.

Step 2 takes the month from every shape the platform sends: YYYY-MM alone, in words (Mar 2027 or March 2027), in a sentence, after the form's field id (`month: 2027-03` or `month 2027-03`), the form as JSON (`{"month": "2027-03"}`), and the message with the form's field after it. With no month, as the clock sends it, it gives next. A month given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every crew member within limits, one planned duty a minute under the limit
- Company connected, a rest under the limit and a duty exactly on it, planned duties over a limit to change
- Company connected, a planned duty with no end and a month's flight time exactly on the limit, planned duties to complete
- Company connected, a month the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name 2027-06 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to publish the roster, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on 2026-12 is answered above.
- Company connected, asked whether a crew member may fly the roster, decides nothing. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `month`, not required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the draft roster measured", choose "Browse & pick a tool", pick the company's crew connection (imported from its OpenAPI file) and `get_roster_rule_check`, and press Attach. Check that the arguments read `{"month": "$n_find_month.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_roster_rule_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `month`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `2027-01` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: 2027-01, every crew member within limits; 2026-12, CRM-2102 over a limit, CRM-2104 at the limit, planned duties over a limit to change; 2027-02, CRM-2101 cannot tell, CRM-2103 at the limit, planned duties to complete.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a month the system does not hold (step 3), a message without one month (step 2), a read that is not the month asked for or does not agree with itself (step 4). Nothing is saved in any of these. The crew planning manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to publish or change the roster, is not its job.
- A message that carries its own account of the month is not compared with the read. Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the month and no reply was written. The sentence of step 6 says to read the drafts saved on it.
