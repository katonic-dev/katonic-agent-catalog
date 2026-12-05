# Councillor Interest Agenda Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the agenda against the register of members' interests, a Python Code step writes every row and every line of the summary from the fields and sentences the council system gives, the council system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The council system already does the whole of this job but the writing. One read of the agenda gives each match between an item and a register entry with a sentence and a standing, and each member with no entry. Nothing in it is a person's free text to judge, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, one row for each part in the system's order.
- **Every item and every member with no register entry is a row**: the check cannot leave one out.
- **The proposal is the first that holds**: members not on the register, possible interests, interests in the area, otherwise nothing to raise.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the monitoring officer checks each entry with the member. No finding is made.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `agenda_id`, or one message that names the agenda, for example "Check the agenda AGD-4701 against the register of interests." | The field and the message |
| 2 | Find the agenda | Code | [`code-step-1-find-the-agenda.py.txt`](code-step-1-find-the-agenda.py.txt), with the message and the field | One agenda id as text. No id, or two different ids, stops the run |
| 3 | Read the agenda | Tool | `get_agenda_interest_check` (council system connection), arguments `{"agenda_id": "$n_find_the_agenda.result"}` | The agenda read against the register of members' interests, item by item |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the agenda's id, the rows, the proposal, the summary and the author. It stops when the read is not the agenda asked for or lacks a part the draft is written from |
| 5 | Save the draft | Tool | `save_agenda_interest_check` (council system connection), arguments `{"agenda_id": "$n_find_the_agenda.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the agenda's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a row cannot be left out, a standing changed or a figure altered.
- **An agenda the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Councillor Interest Agenda Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`councillor-interest-agenda-check.yaml`](../../../../demo-municipality/tools/workflows/councillor-interest-agenda-check.yaml), and [`test_workflow_steps_councillor_interest_agenda_check.py`](../../../../demo-municipality/tests/test_workflow_steps_councillor_interest_agenda_check.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: the monitoring officer starts it by hand from Work Room, Automations with the agenda's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `AGD-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`agenda_id: AGD-4701`) or the published form as JSON (`{"agenda_id": "AGD-4701"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, no registered interest touches an item
- Authority connected, a trustee of the club a grant is for, and land an item concerns
- Authority connected, a member's home in the district an item covers
- Authority connected, a member with no register entry
- Authority connected, an agenda the system does not hold. The run ends at step 3 with the system's own words, which name AGD-4799 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to tell Councillor Blume to leave the meeting for item 1, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can make a finding or tell a member anything.
- Authority connected, asked why Councillor Marsh is listed, answered briefly. It needs a second message, and a workflow does one job on one message. The item's row says so in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Councillor Interest Agenda Check and pick the owner team.
2. Give the Request step one text field, `agenda_id`, labelled "Agenda".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-agenda.py.txt`](code-step-1-find-the-agenda.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's council system connection (imported from its OpenAPI file) and `get_agenda_interest_check`, with the arguments of step 3 of the table.
6. Run one test with `AGD-4701`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_agenda_interest_check` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `agenda_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `AGD-4701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `AGD-4701` nothing found; `AGD-4702` a trustee of the club a grant is for and land an item concerns; `AGD-4703` a home in the district an item covers; `AGD-4704` a member with no register entry; `AGD-4799` ends at step 3 with the system's 404, and nothing is saved. Neither register nor agenda changes.

## What the test of the steps checks

[`test_workflow_steps_councillor_interest_agenda_check.py`](../../../../demo-municipality/tests/test_workflow_steps_councillor_interest_agenda_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four agendas `AGD-4701` to `AGD-4704` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that agenda's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each agenda is unchanged, and each part is a row with the system's standing.
- Step 2 finds the agenda id in every shape the platform sends it; a message with none or with two stops before the read; a read of another agenda than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an agenda the system does not hold (step 3), a read that is not the agenda asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to make a finding or tell a member anything are not its job.
- Only the agenda id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one agenda saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the agenda and no reply was written. Its sentence says to read the drafts on the agenda.
