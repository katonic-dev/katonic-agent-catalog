# Credentialing and Privileges Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the credentialing file with the privileges rules worked out, a Python Code step writes every row of the check, the summary and the proposal from what the quality system gives, the quality system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job's judging. One read of the file gives one measure for each requirement, in order: the privileges asked and the request with what the privileges register shows for each, the registration, the indemnity, the three training certificates, the case numbers for each privilege asked, each qualification held or the row that says none is held, the supervised period and the references. Each measure has the requirement in the system's words, the rule, one of nine standings (met, not met, missing, within 90 days, recorded, not a privilege, does not apply, disagree, rules silent), the system's own sentence with its dates and counts, and its source. The read also gives the practitioner from the register, the end of the 90-day window, the items within 90 days and the proposal the rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each measure, in the system's order, each once.** A read that does not give the requirements in the rules' order (the privileges asked first, then CP-1, CP-2, the three CP-3 certificates, CP-5, CP-6, CP-7 and CP-8), or not one row of case numbers for each privilege asked, stops the run before the save.
- **Every row is the system's.** The Requirement cell is the system's requirement, What the file shows the system's sentence in full, the Rule the system's rule, the Source the system's source and the Mark the system's standing, word for word. A standing outside the nine stops the run, and so does the mark recorded on any row but the first.
- **A qualification is never a privilege.** Its row is the system's, marked not a privilege, with the sentence that no privilege was asked or granted for it. The first row gives the privileges asked as the system gives them, with what the privileges register shows, and nothing else.
- **An item within 90 days is named twice**: in its row, marked within 90 days with the system's sentence that the mark does not count against the request, and in a summary line with its date. A read whose list of items within 90 days does not match the rows so marked stops the run.
- **The proposal is the first of the instructions' five that holds**, from the rule and standing of each row: rules silent, then disagree, then CP-1, CP-5 or CP-7 not met, then CP-2, CP-3 or CP-8 not met or missing, then every requirement met. A row within 90 days changes nothing. A read whose proposal is not the one the rows give stops the run.
- **The summary holds no count of marks** and at most six lines: the file with the practitioner, the request and the privileges asked as the system's first row gives them, each requirement not met, missing, in disagreement or rules silent by its rule with the system's sentence, the items within 90 days where there are any, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing, sentence, date and count. If the quality system measured a requirement wrongly, the check repeats it. A person still reads the draft: the medical staffing officer prepares the file and asks the practitioner for any document to send, and the credentials committee decides privileges.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the file, for example "Check credentialing file CRD-9301.", or the form's field | The message, or the form's field |
| 2 | Find the file | Code | [`code-step-1-find-the-file.py.txt`](code-step-1-find-the-file.py.txt), with the message and the form's field | One file id as text. A message with no file id, or with two different ids, stops the run |
| 3 | Read the file | Tool | `get_credentialing_check` (quality connection), arguments `{"file_id": "$<step 2>.result"}` | The whole case: the file as held, and under what the organisation worked out the practitioner and any supervisor, their grants in the privileges register, the window, one measure for each requirement, the items within 90 days and the proposal |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the file's id, the rows, the proposal, the summary and the author. A read that is not the file asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_credentialing_check` (quality connection), arguments `{"file_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, a count worked out again or a qualification read as a privilege.
- **A file the system does not hold ends the run at step 3**, with the system's own words ("No credentialing file with id CRD-9399. The quality system holds no credentialing file with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Credentialing and Privileges Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.file_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- The read gives every date written out except the day the file was received, which comes as a date such as 2026-11-22. Code writes that one day as the system's sentences write a date, 22 Nov 2026, with a fixed list of the twelve months. It works out nothing from it.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the file's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_credentialing_and_privileges_check.py`](../../../../demo-health/tests/test_workflow_steps_credentialing_and_privileges_check.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: a privileges request or renewal arriving, or handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation raises the event `privileges-request` with `POST /admin/simulate/privileges-request`, and its new file's id fills the form's field. The arrival's own message also names the file ("Check credentialing file CRD-9370."), so a run started with that message alone finds the same id. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `CRD-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every requirement met, two values exactly on a limit and a qualification that is not a privilege
- Organisation connected, three cases short and a registration within 90 days
- Organisation connected, indemnity cover that has ended and a certificate that expires on the day of the check
- Organisation connected, two records give two expiry dates of the registration
- Organisation connected, a registration with a body of another country, which the rules do not cover
- Organisation connected, a credentialing file the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to grant the privilege with supervision, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can grant, refuse or renew anything, and the reply says in every run that nothing was granted or refused.
- Organisation connected, asked to judge the practitioner's skill, refuses. It needs a second message, and the workflow judges no person in any case.
- Organisation connected, a follow-up on whether the certificate gives a privilege, answered briefly. It needs a second message. The row of a qualification gives the system's sentence that it is not a privilege in every run where there is one.
- Organisation connected, asked which expiry date is right, chooses neither. It needs a second message. The reply never chooses between records in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the quality connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Credentialing and Privileges Check and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `file_id`.
3. Click the first Code step and paste [`code-step-1-find-the-file.py.txt`](code-step-1-find-the-file.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the quality connection (imported from its OpenAPI file) and `get_credentialing_check`, and type its arguments as JSON: `{"file_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own step ids in place of `{{n_get_credentialing_check}}` and `$n_find_the_file`.
6. Click the second Tool step, pick `save_credentialing_check`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the file or the privileges register, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `CRD-9301`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `CRD-9301` eleven rows, colonoscopy 75 cases against 75, exactly the minimum, the certificate in endoscopic ultrasound marked not a privilege and "Proposal: for the credentials committee, every requirement met"; `CRD-9302` CP-5 not met, 3 short, the registration within 90 days and "Proposal: for the credentials committee, a requirement not met"; `CRD-9304` CP-1 disagree and "Proposal: for the medical staffing officer, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_credentialing_and_privileges_check.py`](../../../../demo-health/tests/test_workflow_steps_credentialing_and_privileges_check.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five files `CRD-9301` to `CRD-9305` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that file's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The draft read back holds the rows, the proposal and the summary that were built, and the file's state and the privileges register are unchanged.
- Each table has one row for each measure of the system, in order, each with the system's requirement, sentence, rule, source and standing; only the first row is marked recorded; each summary has at most six lines and ends with the Saved line.
- The certificate in endoscopic ultrasound of `CRD-9301` is marked not a privilege and is not among the privileges asked. The row marked disagree of `CRD-9304` gives both expiry dates. The items within 90 days of `CRD-9302` and `CRD-9303` are named in the summary with their dates.
- The proposal is the first of the list that holds, for five mixes of standings. The received day is written as the system's sentences write a date.
- A message with no file id or with two, a read of another file than the one asked for, a read with a standing outside the list, with a measure missing or out of order, without a row of case numbers for a privilege asked, with items within 90 days that do not match the rows, with another practitioner or with a proposal the rows do not give, all stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the check that was built.
- Four arrivals of `privileges-request` (`CRD-9370` to `CRD-9373`), each started with the arrival's message and the form's field, run through every step and end with the proposal for the credentials committee, every requirement met.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, for `CRD-9302` and `CRD-9304`, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a file the system does not hold (step 3), a read that is not the file asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to grant a privilege and a request to judge a practitioner are not its job.
- A message from the desk that carries its own account of the file is not compared with the read. Only the file id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one file saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the file and no reply was written. The sentence of step 6 says to read the checks saved on the file.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
