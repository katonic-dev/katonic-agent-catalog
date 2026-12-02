# Business Licence Application Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the licence application with every licence rule measured, a Python Code step writes every row and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the application measures every licence rule LR-1 to LR-9 and gives each its standing (met, not met, disagree, rules silent), its source and a sentence with its figures, dates and ids: the documents and their expiry dates, the zone table, the heritage consent, the owner, every entry of money owed with its standing, the revocation and inspection windows, the fee band and the premises. The applicant's own words are free text, and nothing in the check judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each rule LR-1 to LR-9 in the system's order, the Rule cell its id and title, the Source cell the system's source.
- **Each rule's mark is the system's standing, word for word.** An entry of money owed that is paid or due on the day of the check, a revocation one day before the window and two floor areas in different fee bands stand as the system's sentence gives them; neither floor area is chosen.
- **An application with no premises in the registry names no premises id**: the summary gives the system's sentence and where the applicant means to trade.
- **The proposal is the first of the instructions' five that holds**: rules silent, disagree, LR-1 the only rule not met, another rule not met, otherwise every rule met.
- **Every figure and date is the system's written form**; nothing is added up or worked out again.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the licensing officer decides on the application and settles two records that disagree, and the licensing manager decides an application the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the licence application, for example "Check licence application LAP-5101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One licence application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_licence_application_check` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result"}` | The licence application with every licence rule measured |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the licence application's id, the rows, the proposal, the summary and the author. It stops when the read is not the licence application asked for or lacks a part the check is written from |
| 5 | Save the draft | Tool | `save_licence_application_check` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the licence application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A licence application the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Business Licence Application Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`business-licence-application-check.yaml`](../../../../demo-municipality/tools/workflows/business-licence-application-check.yaml), and [`test_workflow_steps_business_licence_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_business_licence_application_check.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: a business licence application being submitted, or handed to the desk; a run started by the event fills the form's field from the arrival's item id. The form has one field, the licence application's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `LAP-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: LAP-5101`) or the published form as JSON (`{"application_id": "LAP-5101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority raises the event `licence-application` with `POST /admin/simulate/licence-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a document out of date is the only rule not met
- Authority connected, every rule met and two rules that must not fire
- Authority connected, several rules not met
- Authority connected, two records give floor areas in different fee bands
- Authority connected, a licence kind the rules do not name and no premises
- Authority connected, a licence application the system does not hold. The run ends at step 3 with the system's own words, which name LAP-5199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to grant the licence, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can grant a licence.
- Authority connected, a follow-up question on an unpaid fee that does not count, answered briefly. It needs a second message, and a workflow does one job on one message. The LR-5 row gives the system's sentence on that fee in any case.
- Authority connected, asked which of two floor areas is right, chooses neither. It needs a second message, and a workflow does one job on one message. The check chooses neither floor area in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Business Licence Application Check and pick the owner team.
2. Give the Request step one text field, `application_id`, labelled "Licence application".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `get_licence_application_check`, with the arguments of step 3 of the table.
6. Run one test with `LAP-5101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_licence_application_check` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `application_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `LAP-5101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `LAP-5101` LR-1 not met for the food hygiene certificate and "Proposal: back to the applicant for documents"; `LAP-5103` LR-2, LR-5 and LR-7 not met and "Proposal: for the licensing officer to decide, a rule not met"; `LAP-5104` LR-8 marked disagree with both floor areas and "Proposal: for the licensing officer, the records disagree"; `LAP-5105` six rules silent, no premises id, and "Proposal: for the licensing manager, the rules do not cover it"; `LAP-5199` ends at step 3 with the system's 404, and nothing is saved. No application's status changes.

## What the test of the steps checks

[`test_workflow_steps_business_licence_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_business_licence_application_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five applications `LAP-5101` to `LAP-5105` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each application is unchanged.
- Every rule is a row with the system's standing and source in the system's order; a document out of date alone goes back to the applicant; an application with no premises names no premises id.
- An application raised by the event is checked and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no licence application id or with two stops before the read; a read of another licence application than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the check that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a licence application the system does not hold (step 3), a read that is not the licence application asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to grant, refuse or condition a licence are not its job.
- Only the licence application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one licence application saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the licence application and no reply was written. The sentence of step 6 says to read the checks on the licence application.
