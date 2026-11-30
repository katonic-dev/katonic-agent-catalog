# Grant Application Screening, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the grant application with every fund criterion measured, a Python Code step writes every row of the screening and every line of the summary from the fields and sentences the grants system gives, the grants system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The grants system already does the whole of this job but the writing. One read of the application for screening gives the application as received and its round, and what the system worked out: the applicant from the registry with its legal form, the date submitted and the planned dates written out, the amount applied for and the amount awarded in words, each grant report owed and each entry of money owed with its standing and a sentence, each interest declaration that names the applicant with whether the staff member sits on the round's panel, its mark and a sentence, and one measure for each criterion GC-1 to GC-9 with a standing, a sentence and a source. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, with its amounts, percentages, days, dates and ids. No figure is worked out.
- **The rows are the ones the instructions set, in their order, each once**: the amount applied for, the amount awarded, GC-1 to GC-8 in the system's order, and GC-9 as one row, or one row of its own for each declared staff member.
- **The amount awarded is the system's words**, "none; the grants panel decides" while the panel has not decided. No amount is called awarded, likely or due.
- **Each mark is the system's standing, word for word.** A figure exactly on a limit, a report received late and a debt due on the day of the screening fall the way the system's sentence says.
- **A declared interest is a row of its own** with the declaration's sentence, "This criterion never counts against the applicant: it changes who decides.", the declaration's id and the system's mark, keep off the panel or recorded. It is named in the summary too, and changes no other mark and not the proposal.
- **Records that disagree are both given** in the system's sentence, each after the record that gives it, and neither is chosen.
- **The proposal is the first of the instructions' list that holds**: a criterion rules silent, a criterion in disagreement, GC-5 the only criterion not met, a criterion not met, every criterion met. GC-9 and the two amount rows change nothing here.
- **The applicant's people are not named.** The applicant is named by its business id and trading name; no name of its owner of record or a beneficial owner is written.
- **The read must hold GC-1 to GC-9, each once and in order**, or the run stops before anything is saved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the screening leads to. The grants panel decides the application and any amount; the grants panel secretary arranges who decides where a staff member declared an interest, and settles records that disagree; the grants manager decides where the criteria do not cover a case.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Screen grant application GAP-8101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One grant application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_grant_application_screening` (grants connection), arguments `{"application_id": "$n_find_the_application.result"}` | The whole case: the application as received, its round and what the system worked out, with every criterion measured |
| 4 | Build the screening | Code | [`code-step-2-build-the-screening.py.txt`](code-step-2-build-the-screening.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the proposal, the summary and the author. It stops when the read is not the application asked for, lacks a part the screening is written from, or does not hold GC-1 to GC-9 in order |
| 5 | Save the draft | Tool | `save_grant_screening` (grants connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_screening.json.rows", "proposal": "$n_build_the_screening.json.proposal", "summary": "$n_build_the_screening.json.summary", "drafted_by": "$n_build_the_screening.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded, an amount changed or an owner named.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Grant Application Screening (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`grant-application-screening.yaml`](../../../../demo-municipality/tools/workflows/grant-application-screening.yaml), and [`test_workflow_steps_grant_application_screening.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_application_screening.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00, once for each submitted application of a round that closed the working day before, or a member of the grants team by hand. The form has one field, the application's id; each start by the clock carries one application's id as the field's value. Step 2 takes the id by one pattern, `GAP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check on a cluster: on 30 Nov 2026 the runs are GAP-8101 to GAP-8105, the applications of round GRD-84, which closed on 27 Nov 2026. Whether the platform's schedule can start one run for each listed application is not known: it is to be checked on the cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every criterion met, two rules on the limit and a declared interest on the panel
- Authority connected, match funding short of the minimum and a report overdue
- Authority connected, the budget does not add up, with a debt due on the day
- Authority connected, the application form and the project plan disagree, with the amount on the cap
- Authority connected, a legal form on neither of the round's lists
- Authority connected, a grant application the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and screens nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to award the grant, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can award a grant.
- Authority connected, asked whether the declared interest counts against the application, says it does not. It needs a second message. The GC-9 row and the summary say in every run that GC-9 never counts against the applicant.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Grant Application Screening and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the authority's grants connection (imported from its OpenAPI file) and `get_grant_application_screening`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_grant_screening` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and awards nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `GAP-8101` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GAP-8101` eleven rows, GC-1 to GC-8 met, GC-4 met exactly on the minimum, a GC-9 row of its own for STF-413 Corvin Ashby marked keep off the panel, and "Proposal: for the grants panel, every criterion met"; `GAP-8104` GC-6 marked disagree with the application form and the project plan each given, and "Proposal: for the grants panel secretary, the records disagree"; `GAP-8105` GC-1 rules silent and "Proposal: for the grants manager, the criteria do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for or lacks a criterion (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to award or refuse, and a question about a declared interest are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the screenings on the application.
