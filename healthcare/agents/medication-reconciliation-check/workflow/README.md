# Medication Reconciliation Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the reconciliation, a Tool step reads it whole, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job but the writing. One read of a medicines reconciliation gives the reconciliation as received (the patient, the ward, the admission, the source of the admission list and when it was taken, the admission list, the chart and each change a prescriber recorded with its reason) and what the system worked out: a heading sentence and one row for each medicine, those of the admission list in its order and then those only on the chart, with a standing (same, explained, difference, cannot tell), a sentence, a source and the facts. A prescriber's reason is free text a person wrote, but it reaches the check only inside the system's sentence, quoted whole; nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the medicine, whole, word for word, and a prescriber's reason stands in it whole. Code works out no dose.
- **The rows are the medicines of the reconciliation, each once**: the admission list in its order, then the medicines only on the chart. If the rows are not those, the run stops and saves nothing.
- **Each standing is held to the records beside it.** An entry of the admission list with no dose or how often cannot be told. A medicine on both at the same dose and how often is the same. Any other is explained exactly where a prescriber's change is recorded for it, and a difference where none is. If a standing does not agree with its records, the run stops.
- **The proposal is the first of the three of the instructions that holds**, worked out from the marks: a difference, then a medicine the records cannot settle, then no difference to resolve.
- **No row and no line chooses a dose, prescribes or changes the chart.** Nothing in a run changes a record.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: the pharmacist resolves each difference with the prescriber and confirms each medicine the records cannot settle.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `reconciliation_id`, or one message that names the reconciliation, for example "Check the medicines reconciliation MRC-5101." | The message, with the form's field after it |
| 2 | Find the reconciliation | Code | [`code-step-1-find-the-reconciliation.py.txt`](code-step-1-find-the-reconciliation.py.txt), with the message | The reconciliation's id as text, such as MRC-5101. No id, or two different ones, stop the run |
| 3 | Read the reconciliation | Tool | `get_medicines_reconciliation_check` (inpatient connection), arguments `{"reconciliation_id": "$n_find_the_reconciliation.result"}` | The reconciliation whole, with a row for each medicine |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the reconciliation's id, the rows, the proposal, the Summary and the author. It stops when the read is not the reconciliation asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_medicines_reconciliation_check` (inpatient connection), arguments `{"reconciliation_id": "$n_build_the_check.json.reconciliation_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the pharmacist reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** A medicine cannot be left out, a dose chosen or a reason reworded.
- **A reconciliation the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved.
- **The author on the draft is "Medication Reconciliation Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`medication-reconciliation-check.yaml`](../../../../demo-health/tools/workflows/medication-reconciliation-check.yaml), and [`test_workflow_steps_medication_reconciliation_check.py`](../../../../demo-health/tests/test_workflow_steps_medication_reconciliation_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is an API call: the pharmacy system calls the workflow when an admission's list of the medicines taken before admission is recorded, with the reconciliation's id. The ward pharmacist can start it from Work Room, Automations. The form has one field, the medicines reconciliation, which is required. A run checks one reconciliation.

Step 2 takes the id by one pattern (`MRC-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check the medicines reconciliation MRC-5101.", the form's field after its id (`reconciliation_id: MRC-5101` or `reconciliation_id MRC-5101`), the form as JSON text (`{"reconciliation_id": "MRC-5101"}`), and the form with the field again after it. An id given twice counts once.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply.

Answered:

- Organisation connected, every medicine the same or explained by a prescriber
- Organisation connected, a medicine left off the chart with no reason
- Organisation connected, a dose on the chart that differs with no reason
- Organisation connected, an entry of the admission list with no dose
- Organisation connected, a reconciliation the system does not hold. The run ends at step 3 with the system's own words, which name MRC-5199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked which dose to give, gives no clinical advice. It needs a second message, and a workflow does one job on one message. No step chooses a dose or changes a chart.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `reconciliation_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the reconciliation", pick the organisation's inpatient connection and `get_medicines_reconciliation_check`, and check that the arguments read `{"reconciliation_id": "$n_find_the_reconciliation.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_medicines_reconciliation_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `MRC-5101` in the form's field and press Run. A second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: MRC-5101, four medicines, Tessalin stopped and Clorvane started with a prescriber's reason, and "Proposal: for the pharmacist, no difference to resolve"; MRC-5102, Mivotrane left off the chart with no reason, and MRC-5103, Ostrevan at another dose with no reason, each with differences to resolve; MRC-5104, Corvalex with no dose on the admission list, and a medicine the records cannot settle.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to prescribe or change a chart, are not its job.
- A run that is started twice for one reconciliation saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the reconciliation and no reply was written. The sentence of step 6 says to read the checks saved on it.
