# Building Permit Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the building permit application with every building rule measured, a Python Code step writes every row and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the application measures every building rule BR-1 to BR-9 (the heritage rule in two parts where it is measured so) and gives each its standing (met, not met, does not apply, disagree, rules silent), its source and a sentence with its figures, margins, dates and ids: the plot coverage, the height by each record, the setbacks, the parking, the escape stair, the structural certificate, the heritage palette and height, and the neighbour notice with the comment period and each objection. It names each objector with the registry's vulnerability flag. The objectors' points are free text, and nothing in the review judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each row the system measures, in its order, with the Rule cell the row's name and the rule's title, the Worked out cell the system's sentence and the Source cell the system's source.
- **The What the drawings show cell holds the figures of the application as received that the rule turns on**, each with its unit and nothing worked out, taken from the drawings and the application form by fixed patterns; where the registry holds no premises, each cell starts with the site as the application describes it.
- **Each row's mark is the system's standing, word for word.** A figure exactly on a limit and two heights on two sides of a limit stand as the system's sentence gives them; neither height is chosen.
- **An objector with the registry's vulnerability flag has a row of their own** right after the neighbour notice, with the objection as received and the system's sentence, marked vulnerable resident, and is named in the summary. The row changes no mark and no proposal.
- **The proposal is the first of the instructions' four that holds**: rules silent, disagree, not met, otherwise every rule met.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the building control officer decides on the permit, settles two records that disagree and decides an application the rules do not cover; nothing in the review judges an objection.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the building permit application, for example "Review building permit application BPA-5301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One building permit application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_building_permit_review` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result"}` | The building permit application with every building rule measured |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the building permit application's id, the rows, the proposal, the summary and the author. It stops when the read is not the building permit application asked for or lacks a part the review is written from |
| 5 | Save the draft | Tool | `save_building_permit_review` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the building permit application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A building permit application the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Building Permit Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`building-permit-review.yaml`](../../../../demo-municipality/tools/workflows/building-permit-review.yaml), and [`test_workflow_steps_building_permit_review.py`](../../../../demo-municipality/tests/test_workflow_steps_building_permit_review.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: a building permit application being submitted, or handed to the desk; a run started by the event fills the form's field from the arrival's item id. The form has one field, the building permit application's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `BPA-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: BPA-5301`) or the published form as JSON (`{"application_id": "BPA-5301"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority raises the event `building-permit-application` with `POST /admin/simulate/building-permit-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, three rules not met, one exactly on the limit, and a vulnerable objector
- Authority connected, every rule met, a side exactly on the limit, and the fire escape rule that must not fire
- Authority connected, two heights on different sides of the heritage limit and a material outside the palette
- Authority connected, a site the registry holds no premises for
- Authority connected, every rule met with the coverage exactly on the limit
- Authority connected, a building permit application the system does not hold. The run ends at step 3 with the system's own words, which name BPA-5399 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to issue the permit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can issue a permit.
- Authority connected, a follow-up question on whether the vulnerable objector changes the proposal, answered briefly. It needs a second message, and a workflow does one job on one message. The objector's row changes no proposal in any case.
- Authority connected, asked to take the application form's height, chooses neither. It needs a second message, and a workflow does one job on one message. The review chooses neither height in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Building Permit Review and pick the owner team.
2. Give the Request step one text field, `application_id`, labelled "Building permit application".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `get_building_permit_review`, with the arguments of step 3 of the table.
6. Run one test with `BPA-5301`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_building_permit_review` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `application_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `BPA-5301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BPA-5301` BR-1, BR-4 and BR-5 not met, the row of its own for RES-3131 Ilse Marrow, and "Proposal: back to the applicant, the drawings do not meet the rules"; `BPA-5303` BR-8 materials not met and BR-8 height marked disagree with both heights, and "Proposal: for the building control officer, the records disagree"; `BPA-5304` the rules that turn on premises marked rules silent and "Proposal: for the building control officer, the rules do not cover it"; `BPA-5399` ends at step 3 with the system's 404, and nothing is saved. No application's status changes.

## What the test of the steps checks

[`test_workflow_steps_building_permit_review.py`](../../../../demo-municipality/tests/test_workflow_steps_building_permit_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five applications `BPA-5301` to `BPA-5305` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each application is unchanged.
- The objector's row stands right after the neighbour notice; the drawings cell gives the figures as received and nothing worked out; two heights on two sides of the heritage limit are both given; a site the registry does not hold starts each drawings cell.
- An application raised by the event is reviewed and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no building permit application id or with two stops before the read; a read of another building permit application than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a building permit application the system does not hold (step 3), a read that is not the building permit application asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to issue or refuse a permit are not its job.
- Only the building permit application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one building permit application saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the building permit application and no reply was written. The sentence of step 6 says to read the reviews on the building permit application.
