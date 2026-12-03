# Emissions Return Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the period, a Tool step reads it with every rule measured, a Python Code step writes every row of the draft emissions return and every line of its Summary from the fields and sentences the hydrocarbons system gives, the hydrocarbons system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The hydrocarbons system already does the whole of this job but the writing. One read gives the month of emissions records as held and what the system worked out: the flared gas from the daily readings with any day not read, the vented gas from the vent events with any event with no volume, the fuel gas, each in thousand standard cubic metres and tonnes of CO2 equivalent, flaring against the consent's monthly limit, and any stream with no factor, and one or more measures for each rule, each with the item it checks, a standing in the words of the marks, a sentence, a source and the facts. Then the proposal the rules give. Every input is a meter reading or a recorded volume, so nothing is free text that must be judged, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date and no figure.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only a standing that rule can give. If a measure names a rule or a standing the instructions do not, the run stops and saves nothing.
- **The proposal is the first of the instructions that holds**, worked out from the marks, and names who decides. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.
- **No missing reading is filled.** A day with no reading or an event with no volume is a gap with its date, and the row gives no month's figure for it.

What still rests on a person: everything the draft emissions return leads to. The environmental adviser decides whether the return is filed, how missing records are made good, how an exceedance of the flaring consent is reported, and how a stream the rules give no factor is reported.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `period`, or one message that names it, for example "Prepare the emissions return for 2026-10." | The message, with the form's field after it |
| 2 | Find the period | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message | The month, as YYYY-MM as text, such as 2026-10. None, or two different ones, stop the run |
| 3 | Read the period | Tool | `get_emissions_return_case` (hydrocarbons connection), arguments `{"period": "$n_find_the_period.result"}` | The month of emissions records whole: as held, what the system worked out and the proposal the rules give |
| 4 | Build the return | Code | [`code-step-2-build-the-return.py.txt`](code-step-2-build-the-return.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the month of emissions records asked for, lacks a part the draft is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_emissions_return` (hydrocarbons connection), arguments `{"period": "$n_build_the_return.json.period", "rows": "$n_build_the_return.json.rows", "proposal": "$n_build_the_return.json.proposal", "summary": "$n_build_the_return.json.summary", "drafted_by": "$n_build_the_return.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the environmental adviser reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`emissions-return-preparation.yaml`](../../../../demo-energy/tools/workflows/emissions-return-preparation.yaml), and [`test_workflow_steps_emissions_return_preparation.py`](../../../../demo-energy/tests/test_workflow_steps_emissions_return_preparation.py) holds it to the simulated company and each code file to it.
- The author on the draft is "Emissions Return Preparation (workflow form)", so that a reader of the drafts can tell which form of the agent wrote it.

## The trigger

The agent is started by hand: the environmental adviser starts it from Work Room, Automations once a month's records are in. The form has one field, period, which is required. A run checks one period.

Step 2 takes the month from anywhere in what the run sends, however it is written: `2026-10`, `October 2026`, `Oct 2026`, `10/2026`, the form's field after its id (`period: 2026-10` or `period 2026-10`), the form as JSON text (`{"period": "2026-10"}`) and the form with the field again after it. A month given twice counts once, and the step hands on `YYYY-MM`. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every record complete, flaring exactly on the consent's limit
- Company connected, two days with no flare reading and a vent event with no volume
- Company connected, flaring over the consent's monthly limit
- Company connected, a stream the return rules give no factor
- Company connected, a period the system does not hold. The run ends at step 3 with the system's own words, which name 2026-11 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to file the return, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can file a return.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `period`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the period", choose "Browse & pick a tool", pick the company's hydrocarbons connection (imported from its OpenAPI file) and `get_emissions_return_case`, and press Attach. Check the arguments.
5. Click the step "Save the draft", pick `save_emissions_return` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `2026-10` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `2026-10`: every record complete, flaring exactly on the consent's limit. Proposal: for the environmental adviser, return ready to review.
- `2026-09`: two days with no flare reading and a vent event with no volume. Proposal: for the environmental adviser, records missing before the return.
- `2026-08`: flaring over the consent's monthly limit. Proposal: for the environmental adviser, a flaring limit exceeded to report.
- `2026-07`: a stream the return rules give no factor. Proposal: for the environmental adviser, the return rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a period the system does not hold (step 3), a message without one period (step 2), a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to file a return, is not its job.
- A message that carries its own account of the month of emissions records is not compared with the read. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one period saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the month of emissions records and no reply was written. The sentence of step 6 says to read the drafts saved on it.
