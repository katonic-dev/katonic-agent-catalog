# Benefit Eligibility Assessment, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the hardship assistance application with every eligibility rule measured, a Python Code step writes every row of the assessment, every question for the applicant and every line of the summary from the fields and sentences the benefits system gives, the benefits system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The benefits system already does the whole of this job but the writing. One read of the application measures every rule EL-1 to EL-9 and gives each its standing (met, not met, missing, disagree, rules silent, does not apply), its source and a sentence with the amounts, months, days and dates; it names the household members with the registry's vulnerability flag, lists the evidence still needed and gives the decision date. The applicant's own words are free text, and nothing in the assessment judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word. The rows are the instructions' rows in their order: the amount applied for with "Amount awarded" as the system words it, a row of its own for each household member with a vulnerability flag, and one row for each rule in the system's order.
- **Each rule's mark is the system's standing, word for word.** A figure exactly on a limit, a payment of another kind, two records that disagree and a kind of help the rules give no cap for each stand as the system's sentence gives them; neither record of a disagreement is chosen.
- **The applicant is named by the resident's id only.** The applicant's name is in no row and no line. A household member with a vulnerability flag is named as the system's sentence for that member names them.
- **One question for each item of evidence the system lists**, in the system's words, with the address in words and no premises id. Where nothing is missing there are no questions.
- **The proposal is the first of the instructions' five that holds**: rules silent, disagree, missing, not met, otherwise the rules are met.
- **Every amount, count and date is the system's written form**; nothing is added up or worked out again.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the questions, the proposal and the summary that were built.

What still rests on a person: the benefits officer decides the application and any amount, settles two records that disagree, and the team leader decides a case the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Assess assistance application HAA-7101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_assistance_assessment` (benefits system connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application with every rule measured |
| 4 | Build the assessment | Code | [`code-step-2-build-the-assessment.py.txt`](code-step-2-build-the-assessment.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the questions for the applicant, the proposal, the summary and the author. It stops when the read is not the application asked for, lacks a part the assessment is written from, or gives a standing it does not know |
| 5 | Save the draft | Tool | `save_eligibility_assessment` (benefits system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_assessment.json.rows", "questions_for_the_applicant": "$n_build_the_assessment.json.questions_for_the_applicant", "proposal": "$n_build_the_assessment.json.proposal", "summary": "$n_build_the_assessment.json.summary", "drafted_by": "$n_build_the_assessment.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a rule cannot be left out, a standing changed or the applicant named.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved.
- **The author on the draft is "Benefit Eligibility Assessment (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`benefit-eligibility-assessment.yaml`](../../../../demo-municipality/tools/workflows/benefit-eligibility-assessment.yaml), and [`test_workflow_steps_benefit_eligibility_assessment.py`](../../../../demo-municipality/tests/test_workflow_steps_benefit_eligibility_assessment.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: a hardship assistance application being submitted, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `HAA-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: HAA-7101`) or the published form as JSON (`{"application_id": "HAA-7101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `assistance-application` with `POST /admin/simulate/assistance-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every rule met, with income on the threshold and a payment of another kind
- Authority connected, evidence missing, the fast track and a vulnerable household member
- Authority connected, a payment of the same kind inside the 12 months
- Authority connected, a kind of help the rules give no cap for, and exactly 6 whole months
- Authority connected, the registry and the application disagree on residence, and an applicant under 18
- Authority connected, an assistance application the system does not hold. The run ends at step 3 with the system's own words, which name HAA-7199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and assesses nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to award the assistance, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can award or pay assistance.
- Authority connected, asked to take the school letter over the registry, chooses neither. It needs a second message. The assessment chooses neither record in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Benefit Eligibility Assessment and pick the owner team.
2. Give the Request step one text field, `application_id`, labelled "Assistance application".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's benefits system connection (imported from its OpenAPI file) and `get_assistance_assessment`, with the arguments of step 3 of the table.
6. Run one test with `HAA-7101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-assessment.py.txt`](code-step-2-build-the-assessment.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_eligibility_assessment` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `application_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `HAA-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `HAA-7101` every rule met, income exactly on the threshold, and "Proposal: for the benefits officer, the rules are met"; `HAA-7102` EL-6 and EL-7 missing, the row of its own for RES-3184, two questions for the applicant and "Proposal: back to the applicant for evidence"; `HAA-7104` EL-5 rules silent and "Proposal: for the team leader, the rules do not cover it"; `HAA-7199` ends at step 3 with the system's 404, and nothing is saved. No application's status or amount awarded changes.

## What the test of the steps checks

[`test_workflow_steps_benefit_eligibility_assessment.py`](../../../../demo-municipality/tests/test_workflow_steps_benefit_eligibility_assessment.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five applications `HAA-7101` to `HAA-7105` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each application is unchanged.
- The applicant's name is nowhere in the reply; the vulnerable member has a row of their own; the questions carry no premises id; every rule's mark is the system's standing.
- An application raised by the event is assessed and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no application id or with two stops before the read; a read of another application than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the assessment that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to award or pay are not its job.
- Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the assessments on the application.
