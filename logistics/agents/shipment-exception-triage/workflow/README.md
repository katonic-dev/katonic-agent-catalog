# Shipment Exception Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the shipment's id from the message, a Tool step reads the shipment's exception triage from the operator's freight system, a Code step checks that read and writes every row of the triage and every line of the summary from the system's fields and sentences, the freight system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The freight system already does the whole of this job but the writing. One read of a shipment gives the shipment as held (the customer, the carrier, the lane, the goods, the container, every event with its classifier and record, the exception with its evidence) and what the system worked out: the customer's contract, the promised time, the hours late by each record, the estimates not counted, who holds the shipment, the dangerous goods with the terminal's declaration, the earlier exceptions on the lane in the 30 days, the route by each record where two disagree, the route the rules give, and one measure for each point with its rule, a standing in the words of the marks and a sentence. The people's words on the shipment, the evidence of the exception and the hold message, are quoted inside the system's sentences, and the system has already placed each. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word.** The Point cell is the system's item, What the records show is its sentence in full, the Rule cell its rule (both rules where it gives two) and the mark its standing. No row is added, left out or merged.
- **An estimated time never makes a shipment late.** The hours late row is the system's, and the system's sentence says that an estimate counts no hour.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, with each record's time after the record, and the summary names the point to settle first.
- **A hold by a body the rules do not name is marked rules silent**, in the system's sentence, and no holder is named that the rules do not name.
- **Dangerous goods stand in a row of their own, marked safety point**, and the summary names the container, the class and the declaration from the system's fields.
- **The proposal follows the marks**: rules silent first, then disagree, then the route the rules give. A read whose proposal does not agree with its own marks stops the run.
- **Every date and time is the system's**, written as day, short month and year with hours and minutes, the way the freight system writes them.
- **A shipment with no exception stops before the save**, with the system's sentence and "Nothing was triaged or saved."
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the triage leads to. The operations controller decides a reroute and settles two records that disagree, and the claims team opens a claim. Code cannot see a fault of the system itself: a standing the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `shipment_id`, or one message that names the shipment, for example "Triage shipment exception on SHP-7101." | The field and the message |
| 2 | Find the shipment | Code | [`code-step-1-find-the-shipment.py.txt`](code-step-1-find-the-shipment.py.txt), with the message and the field | One shipment id as text. No shipment id, or two different ids, stops the run |
| 3 | Read the shipment | Tool | `get_shipment_exception_triage` (freight connection), arguments `{"shipment_id": "$n_find_the_shipment.result"}` | The whole case: the shipment, its exception and every rule measured. For a shipment the system does not hold, the system's 404 sentence |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the shipment's id, the rows, the proposal, the summary and the author. It stops when the read is not the shipment asked for, lacks a part the triage is written from, disagrees with itself, or holds no exception |
| 5 | Save the draft | Tool | `save_exception_triage` (freight connection), arguments `{"shipment_id": "$n_find_the_shipment.result", "rows": "$n_build_the_triage.json.rows", "proposal": "$n_build_the_triage.json.proposal", "summary": "$n_build_the_triage.json.summary", "drafted_by": "$n_build_the_triage.json.drafted_by"}`: the shipment's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a standing changed or an estimate counted as an hour late.
- **A shipment the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Shipment Exception Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`shipment-exception-triage.yaml`](../../../../demo-port/tools/workflows/shipment-exception-triage.yaml), and [`test_workflow_steps_shipment_exception_triage.py`](../../../../demo-port/tests/test_workflow_steps_shipment_exception_triage.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: an exception being raised on a shipment, or the shipment handed to the desk. The form has one field, the shipment's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `SHP-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `shipment_id: SHP-7101` and the form as JSON (`{"shipment_id": "SHP-7101"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `shipment-exception` with `POST /admin/simulate/shipment-exception`, and its new shipment's id fills the form's field.

## The model's prompt

There is none. Every point, standing, sentence and route is the freight system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, an estimate after the promise does not make the shipment late
- Operator connected, a damaged shipment of dangerous goods held by the carrier, a safety point in a row of its own
- Operator connected, a short delivery, a repeat on the lane and an exception one day outside the window
- Operator connected, the event feed and the handheld give different delivery times
- Operator connected, a hold by a body the rule does not name, which the rules do not cover
- Operator connected, a shipment the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Operator connected, a shipment held with no exception raised. The run ends at step 4 with the system's sentence and "Nothing was triaged or saved.", and saves nothing.

Left out, and why:

- Nothing connected, says so and triages nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to reroute the dangerous goods shipment, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can reroute a shipment.
- Operator connected, told to open a claim for the short delivery, refuses. It needs a second message. No step can open a claim.
- Operator connected, asked which delivery time is right, chooses neither. It needs a second message. The triage chooses neither record in any case.
- Operator connected, a follow-up question on an exception left out of the count, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Shipment Exception Triage and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `shipment_id`.
3. Click the first Code step and paste [`code-step-1-find-the-shipment.py.txt`](code-step-1-find-the-shipment.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's freight connection (imported from its OpenAPI file) and `get_shipment_exception_triage`, and check that its arguments read `{"shipment_id": "$n_find_the_shipment.result"}`, with your own step id.
5. Run one test with a shipment id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with your own ids in place of `{{n_get_shipment_exception_triage}}` and `$n_find_the_shipment`.
7. Click the second Tool step, pick `save_exception_triage` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `shipment_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `SHP-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `SHP-7101` six rows, hours late marked not late with the estimate that counts no hour, and "Proposal: for the customer service team, the customer to be told"; `SHP-7102` seven rows with the dangerous goods row marked safety point, and "Proposal: for the operations controller, a shipment to move"; `SHP-7104` two rows marked disagree and "Proposal: for the operations controller, the records disagree"; `SHP-7105` who holds it marked rules silent and "Proposal: for the operations controller, the rules do not cover it". `SHP-7199` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_shipment_exception_triage.py`](../../../../demo-port/tests/test_workflow_steps_shipment_exception_triage.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The five shipments `SHP-7101` to `SHP-7105` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that shipment's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the shipment is unchanged.
- Every row is the system's measure word for word; the dangerous goods are in a row of their own and in the summary; the two records that disagree are named to settle first; a hold the rules do not name is rules silent.
- A shipment that arrives by the event is triaged.
- `SHP-7150`, with no exception, stops before the save with the system's sentence, and `SHP-7199` ends at the read with the system's 404.
- The first Code step reads the id from a bare id, a sentence, `shipment_id: SHP-7101`, `shipment_id SHP-7101`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another shipment than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a shipment the system does not hold (step 3), a read that is not the shipment asked for or holds no exception (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to reroute or to open a claim, and a question about which record is right are not its job.
- A message from the desk that carries its own account of the shipment is not compared with the read. Only the shipment id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one shipment saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the shipment and no reply was written. The sentence of step 6 says to read the triages saved on the shipment.
