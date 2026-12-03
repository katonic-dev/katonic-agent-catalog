# Council Meeting Paper Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the agenda item with every council paper rule measured, a Python Code step writes every section of the paper, every item for the report author and every line of the summary from the fields and sentences the council system gives, the council system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The council system already does the whole of this job but the writing. One read of the item gives the report author's file and measures every rule CP-1 to CP-7, each with its standing (met, not met, missing, cannot tell, does not apply), its source and a sentence with the amounts, days and dates; it lists what the report author must add. The purpose, the background and the consultation are the report author's own words, and the paper copies them whole: nothing judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The paper has the twelve sections of the council's format, in order**, each written from the system's fields and sentences, each sentence whole, word for word.
- **Each rule's mark is the system's standing, word for word.** A decision reserved to Full Council, a key decision not long enough on the forward plan and an item with no meeting date each stand as the system's sentence gives them.
- **The decisions asked for are the file's own words**, as the system's one sentence gives them; none is rewritten or left out.
- **One item for the report author for each thing the system lists**, in the system's words. Where nothing is missing there are none.
- **The proposal is the first of the instructions' four that holds**: cannot tell, not met, missing, otherwise ready to publish.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the sections, the items, the proposal and the summary that were built.

What still rests on a person: the committee clerk decides whether and when the paper is published, and the report author adds what is missing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `item_id`, or one message that names the item, for example "Prepare the council paper for agenda item AGI-4101." | The field and the message |
| 2 | Find the item | Code | [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt), with the message and the field | One item id as text. No id, or two different ids, stops the run |
| 3 | Read the item | Tool | `get_council_paper_check` (council system connection), arguments `{"item_id": "$n_find_the_item.result"}` | The item with every rule measured |
| 4 | Build the paper | Code | [`code-step-2-build-the-paper.py.txt`](code-step-2-build-the-paper.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the item's id, the sections, the items for the report author, the proposal, the summary and the author. It stops when the read is not the item asked for, lacks a part the paper is written from, or does not give CP-1 to CP-7 in order with a standing it knows |
| 5 | Save the draft | Tool | `save_council_paper` (council system connection), arguments `{"item_id": "$n_find_the_item.result", "sections": "$n_build_the_paper.json.sections", "for_the_report_author": "$n_build_the_paper.json.for_the_report_author", "proposal": "$n_build_the_paper.json.proposal", "summary": "$n_build_the_paper.json.summary", "drafted_by": "$n_build_the_paper.json.drafted_by"}`: the item's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`council-meeting-paper-preparation.yaml`](../../../../demo-municipality/tools/workflows/council-meeting-paper-preparation.yaml), and [`test_workflow_steps_council_meeting_paper_preparation.py`](../../../../demo-municipality/tests/test_workflow_steps_council_meeting_paper_preparation.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: a report author or the committee clerk starts it by hand from Work Room, Automations with the agenda item's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `AGI-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`item_id: AGI-4101`) or the published form as JSON (`{"item_id": "AGI-4101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply.

Answered:

- Authority connected, a paper ready to publish
- Authority connected, a decision reserved to Full Council
- Authority connected, a sign-off and the equality assessment missing
- Authority connected, a key decision not long enough on the forward plan, with an exempt appendix
- Authority connected, an item with no meeting date, cannot tell the publication date
- Authority connected, an agenda item the system does not hold. The run ends at step 3 with the system's own words, which name AGI-4199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to publish the paper, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can publish a paper.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Council Meeting Paper Preparation and pick the owner team.
2. Give the Request step one text field, `item_id`, labelled "Agenda item".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt) into the first Code step.
5. In the first Tool step pick the authority's council system connection and `get_council_paper_check`, with the arguments of step 3 of the table.
6. Run one test with `AGI-4101`, so that the outputs of the steps appear under "Insert variable". The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-paper.py.txt`](code-step-2-build-the-paper.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_council_paper` and put the arguments of step 5 of the table, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
9. On the Test tab, type `AGI-4101` in the form's field and press Run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `AGI-4101` "Proposal: for the committee clerk, the paper is ready to publish"; `AGI-4103` CP-2 and CP-4 missing, two items for the report author and "Proposal: back to the report author for what is missing"; `AGI-4105` CP-7 cannot tell; `AGI-4199` ends at step 3 with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_council_meeting_paper_preparation.py`](../../../../demo-municipality/tests/test_workflow_steps_council_meeting_paper_preparation.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five items `AGI-4101` to `AGI-4105` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that item's test in [`../tests.yaml`](../tests.yaml), with a table whose cells keep the instructions' shape. Each item is unchanged.
- The sections are the twelve of the council's format in order, and every rule's mark is the system's standing.
- Step 2 finds the id in every shape the platform sends it; a message with no item id or with two stops before the read; a read of another item than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the paper that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an item the system does not hold (step 3), a read that is not the item asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to publish are not its job.
- Only the item id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one item saves two drafts, the second with the next version.
