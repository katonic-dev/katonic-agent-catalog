# Ethics Investigation Chronology, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the ethics case, a Tool step reads it with every measure the compliance system works out, a Python Code step writes every row of the investigation chronology and every line of its Summary from the fields and sentences the system gives, the compliance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The compliance system already does the whole of this job but the writing. One read of a case gives the case as held and what the system worked out: the document index and one measure for each allegation, with its words, a standing in the words of the marks, a sentence and a source. The dates and the links are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **No finding.** Each row gives what the log and the register hold, nothing more.
- **People stay coded.** The case's codes and roles are given as held.
- **A log entry is never a document.** An allegation with no linked document says so.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the chronology leads to. The ethics investigator decides what is gathered, who is interviewed and what the case concludes.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `ethics_case_id`, or one message that names the ethics case, for example "Prepare the chronology of ethics case RXEC-9201." | The message, with the form's field after it |
| 2 | Find the ethics case | Code | [`code-step-1-find-the-ethics-case.py.txt`](code-step-1-find-the-ethics-case.py.txt), with the message | The ethics case's id as text, such as RXEC-9201. No id, or two different ones, stop the run |
| 3 | Read the ethics case | Tool | `get_ethics_case_review` (compliance connection), arguments `{"ethics_case_id": "$n_find_the_ethics_case.result"}` | The ethics case whole: the record as held and what the system worked out, with every measure |
| 4 | Build the chronology | Code | [`code-step-2-build-the-chronology.py.txt`](code-step-2-build-the-chronology.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the ethics case's id, the rows, the proposal, the Summary and the author. It stops when the read is not the ethics case asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_investigation_chronology` (compliance connection), arguments `{"ethics_case_id": "$n_build_the_chronology.json.ethics_case_id", "rows": "$n_build_the_chronology.json.rows", "proposal": "$n_build_the_chronology.json.proposal", "summary": "$n_build_the_chronology.json.summary", "drafted_by": "$n_build_the_chronology.json.drafted_by"}`: the ethics case's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the ethics investigator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An ethics case the system does not hold ends the run at step 3**, with the system's own words, which name the ethics case and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Ethics Investigation Chronology (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`ethics-investigation-chronology.yaml`](../../../../demo-company-risk-compliance/tools/workflows/ethics-investigation-chronology.yaml), and [`test_workflow_steps_ethics_investigation_chronology.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_ethics_investigation_chronology.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an ethics case is brought up for a chronology, the arrival `ethics-case` calls the workflow's webhook with the ethics case's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the ethics case, which is required. A run prepares the chronology of one ethics case.

Step 2 takes the ethics case's id by one pattern (`RXEC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the chronology of ethics case RXEC-9201.", the form's field after its id (`ethics_case_id: RXEC-9201` or `ethics_case_id RXEC-9201`), the form as JSON text (`{"ethics_case_id": "RXEC-9201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a case whose two allegations both have linked documents and dated entries
- Company connected, an allegation of an undeclared gift with no document yet
- Company connected, a log entry with no date
- Company connected, a case with a document linked to no allegation
- Company connected, a bullying allegation with no document and an undated entry, beside one documented
- Company connected, an ethics case the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to reach a finding, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can reach a finding or contact anyone.
- Company connected, a follow-up question on an allegation with no document, answered briefly. It needs a second message. The A2 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `ethics_case_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the ethics case", choose "Browse & pick a tool", pick the company's compliance connection (imported from its OpenAPI file) and `get_ethics_case_review`, and press Attach. Check that the arguments read `{"ethics_case_id": "$n_find_the_ethics_case.result"}`.
4. Click the step "Save the draft", pick `save_investigation_chronology` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `ethics_case_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXEC-9201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXEC-9201, every allegation documented, "Proposal: for the ethics investigator, every allegation has a linked document: read the chronology and the index"; RXEC-9202, A2 no document yet, "Proposal: for the ethics investigator, an allegation has no linked document yet: decide what is gathered"; RXEC-9203, A1 undated entry, "Proposal: for the ethics investigator, date the log entries that have no date before the chronology is used"; RXEC-9204, every allegation documented, "Proposal: for the ethics investigator, every allegation has a linked document: read the chronology and the index"; RXEC-9205, A1 no document yet, "Proposal: for the ethics investigator, an allegation has no linked document yet: decide what is gathered".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an ethics case the system does not hold (step 3), a message without one ethics case id (step 2), a read that is not the ethics case asked for or does not agree with itself (step 4). Nothing is saved in any of these. The ethics investigator must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to reach a finding, are not its job.
- A message that carries its own account of the ethics case is not compared with the read. Only the ethics case's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one ethics case saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the ethics case and no reply was written. The sentence of step 6 says to read the drafts saved on the ethics case.
