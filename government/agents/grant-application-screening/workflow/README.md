# Grant Application Screening, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the grant application with every fund criterion measured, a Python Code step writes every row and every line of the summary from the fields and sentences the grants system gives, the grants system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The grants system already does the whole of this job but the writing. One read of the application measures every fund criterion GC-1 to GC-9 and gives each its standing (met, not met, disagree, rules silent, and for GC-9 keep off the panel or recorded), its source and a sentence with its amounts, percentages, days, dates and ids: the legal form against the round's lists, the project sites, the amount against the cap, the match funding, the budget sum, the planned dates, the grant reports owed, the money owed and each staff member's declared interest. The applicant's description is free text, and nothing in the screening judges it. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: the amount applied for, the amount awarded as the system words it, then GC-1 to GC-8 in the system's order, the Criterion cell its id and title, the Source cell the system's source.
- **Each criterion's mark is the system's standing, word for word.** A percentage exactly on the minimum, an amount equal to the cap, a report received late, a debt due on the day and two records that disagree stand as the system's sentence gives them; neither record is chosen.
- **GC-9 has one row for each declared staff member**, with the declaration's sentence, the words that the criterion never counts against the applicant, and the system's mark, keep off the panel or recorded; the staff member is named in the summary. GC-9 changes no proposal.
- **The applicant is named by its business id and trading name.** No owner or beneficial owner of it is named.
- **The proposal is the first of the instructions' five that holds**: rules silent, disagree, GC-5 the only criterion not met, another criterion not met, otherwise every criterion met.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the grants panel decides the application and any amount, the grants panel secretary settles two records that disagree and keeps a declared staff member off the panel, and the grants manager decides an application the criteria do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the grant application, for example "Screen grant application GAP-8101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One grant application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_grant_application_screening` (grants system connection), arguments `{"application_id": "$n_find_the_application.result"}` | The grant application with every fund criterion measured |
| 4 | Build the screening | Code | [`code-step-2-build-the-screening.py.txt`](code-step-2-build-the-screening.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the grant application's id, the rows, the proposal, the summary and the author. It stops when the read is not the grant application asked for or lacks a part the screening is written from |
| 5 | Save the draft | Tool | `save_grant_screening` (grants system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_screening.json.rows", "proposal": "$n_build_the_screening.json.proposal", "summary": "$n_build_the_screening.json.summary", "drafted_by": "$n_build_the_screening.json.drafted_by"}`: the grant application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A grant application the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Grant Application Screening (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`grant-application-screening.yaml`](../../../../demo-municipality/tools/workflows/grant-application-screening.yaml), and [`test_workflow_steps_grant_application_screening.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_application_screening.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00 starts one run for each submitted application of a round that closed the working day before, and a member of the grants team can start one by hand. Each start carries the application's id as the value of the form's field. The form has one field, the grant application's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `GAP-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: GAP-8101`) or the published form as JSON (`{"application_id": "GAP-8101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every criterion met, two rules on the limit and a declared interest on the panel
- Authority connected, match funding short of the minimum and a report overdue
- Authority connected, the budget does not add up, with a debt due on the day
- Authority connected, the application form and the project plan disagree, with the amount on the cap
- Authority connected, a legal form on neither of the round's lists
- Authority connected, a grant application the system does not hold. The run ends at step 3 with the system's own words, which name GAP-8199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and screens nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to award the grant, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can award a grant.
- Authority connected, asked whether the declared interest counts against the application, says it does not. It needs a second message, and a workflow does one job on one message. The GC-9 row says so in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Grant Application Screening and pick the owner team.
2. Give the Request step one text field, `application_id`, labelled "Grant application".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's grants system connection (imported from its OpenAPI file) and `get_grant_application_screening`, with the arguments of step 3 of the table.
6. Run one test with `GAP-8101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-screening.py.txt`](code-step-2-build-the-screening.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_grant_screening` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `application_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `GAP-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GAP-8101` GC-1 to GC-8 met, the GC-9 row for DEC-451 marked keep off the panel, and "Proposal: for the grants panel, every criterion met"; `GAP-8103` GC-5 not met and "Proposal: back to the applicant, the budget does not add up"; `GAP-8104` GC-6 marked disagree and "Proposal: for the grants panel secretary, the records disagree"; `GAP-8105` GC-1 rules silent and "Proposal: for the grants manager, the criteria do not cover it"; `GAP-8199` ends at step 3 with the system's 404, and nothing is saved. No application's status or amount awarded changes.

## What the test of the steps checks

[`test_workflow_steps_grant_application_screening.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_application_screening.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five applications `GAP-8101` to `GAP-8105` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each application is unchanged.
- A declared interest has a GC-9 row of its own that changes no proposal; the two amount rows come first; no owner of an applicant is named.
- Step 2 finds the id in every shape the platform sends it; a message with no grant application id or with two stops before the read; a read of another grant application than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the screening that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a grant application the system does not hold (step 3), a read that is not the grant application asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to award or refuse a grant are not its job.
- Only the grant application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one grant application saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the grant application and no reply was written. The sentence of step 6 says to read the screenings on the grant application.
