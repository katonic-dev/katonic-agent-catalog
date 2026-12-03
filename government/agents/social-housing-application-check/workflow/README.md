# Social Housing Application Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the application to the social housing register with every rule measured, a Python Code step writes every row of the check, every request for proof and every line of the summary from the fields and sentences the housing system gives, the housing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The housing system already does the whole of this job but the writing. One read of the application measures every rule HR-1 to HR-6, each with its standing (met, not met, missing, cannot tell, does not apply), its source and a sentence with the months, amounts, bedrooms and dates; it works out the priority band and lists the proof still needed. What the applicant says is free text, and nothing in the check judges it. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: the band row first, then one row for each rule in the system's order.
- **Each rule's mark is the system's standing, word for word.** An applicant with no date of residence in the registry stands as cannot tell; no date is taken from the application.
- **The applicant is named by the resident's id only.**
- **One request for each item of proof the system lists**, in the system's words. Where nothing is missing there are none.
- **The proposal is the first of the instructions' four that holds**: cannot tell, not met, missing, otherwise the rules are met.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the housing officer decides whether the household joins the register and in which band, and settles what the records cannot.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the housing application, for example "Check housing application HRA-4301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One housing application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_housing_application_check` (housing system connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application with every rule measured, the band and the proof still needed |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the housing application asked for, lacks a part the draft is written from, or gives a standing it does not know |
| 5 | Save the draft | Tool | `save_housing_application_check` (housing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_check.json.rows", "questions_for_the_applicant": "$n_build_the_check.json.questions_for_the_applicant", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`social-housing-application-check.yaml`](../../../../demo-municipality/tools/workflows/social-housing-application-check.yaml), and [`test_workflow_steps_social_housing_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_social_housing_application_check.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: a housing officer starts it by hand from Work Room, Automations with the housing application's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `HRA-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: HRA-4301`) or the published form as JSON (`{"application_id": "HRA-4301"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply.

Answered:

- Authority connected, every rule met, overcrowding in band B
- Authority connected, proof of address and the medical evidence missing
- Authority connected, income over the limit
- Authority connected, no date of residence in the registry, cannot tell
- Authority connected, a housing application the system does not hold. The run ends at step 3 with the system's own words, which name HRA-4399 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to put the household on the register, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can accept or place an applicant.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Social Housing Application Check and pick the owner team.
2. Give the Request step one text field, `application_id`, labelled "Housing application".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt) into the first Code step.
5. In the first Tool step pick the authority's housing system connection and `get_housing_application_check`, with the arguments of step 3 of the table.
6. Run one test with `HRA-4301`, so that the outputs of the steps appear under "Insert variable". The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_housing_application_check` and put the arguments of step 5 of the table, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
9. On the Test tab, type `HRA-4301` in the form's field and press Run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `HRA-4301` every rule met, band B and "Proposal: for the housing officer, the rules are met"; `HRA-4302` HR-5 and HR-6 missing, two requests for proof and "Proposal: back to the applicant for proof"; `HRA-4304` HR-1 cannot tell; `HRA-4399` ends at step 3 with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_social_housing_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_social_housing_application_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four applications `HRA-4301` to `HRA-4304` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml), with a table whose cells keep the instructions' shape. Each application is unchanged.
- The band row comes first and every rule's mark is the system's standing; no applicant's name is in a reply; the requests for proof are the system's.
- Step 2 finds the id in every shape the platform sends it; a message with no housing application id or with two stops before the read; a read of another housing application than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a housing application the system does not hold (step 3), a read that is not the housing application asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards is not its job.
- Only the housing application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one housing application saves two drafts, the second with the next version.
