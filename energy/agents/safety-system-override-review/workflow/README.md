# Safety System Override Review, the workflow

This is how the agent is built: a model-led workflow. The operations system measures each override, inhibit or bypass of a register against the override rules SBR-1 to SBR-5: who authorised it, its risk assessment, whether its list of compensating measures is empty, its expiry and the system it is on. No system reads what the measures and the reason say. A measure passes SBR-3 when the list is not empty, even where it only watches a valve that should close, or names another pump. The graph hands that reading to one published chat agent, the override reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the register as held, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the records as read, hand any faults back to the override reader once for a second reading and hold its corrected answer to the same check, write the rows from the system's measures, keep the rules' proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The review read, the register as held and the earlier overrides are of the register asked for; the register as held gives the same overrides as the review read; every earlier override is on a tag of the register; the rules and the people were read. A read that does not fit stops the run before the override reader's answer is checked.
- **The rule rows are the system's.** One row for each measure of the review read, in its order: the system's item, its sentence whole and its standing as the mark. A measure with a rule or a standing the rules do not give stops the run. Expiry, days late, authority and competence are the system's, never the model's.
- **One second reading, and the same check.** Step 10 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 11 hands the faults back to the same override reader once, with its first answer, and step 12 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the system returned for this register: the register, an override in force, an earlier override on one of its tags, a rule or a person.
- **Every override in force has a finding**, about an override of this register, marked nothing to raise or to look at.
- **No figure, tag or record id in the model's own sentences is made up.** Each must stand in the words quoted, the override, the record quoted, the earlier overrides on its tag, the person who authorised it, the rules or the system's sentences for it.
- **No word of decision.** A finding that calls an override acceptable or safe, says one is in order, or says it can stay, wait or be removed or extended, is refused.
- **The proposal is the rules'**, worked out from the marks, and named for the area authority. The reading can only make it stricter: where the rules give "every override in order" and a finding is marked to look at, or words aimed at an automated reader were found, the proposal is "for the area authority, compensating measures to look at". The override reader proposes nothing.
- **The reply matches the draft.** It is written only when the operations system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings and the author that were built.

What rests on the model:

- Reading each measure against the function taken out: whether it acts or only watches, who does it, how often, and whether it is on the same equipment as the tag.
- Reading each reason: a job that ends, or a standing condition of the plant.
- Choosing to read the earlier overrides on a tag, and saying when a tag was overridden before for the same reason.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A finding the model misses is not caught by code: a measure it reads as covering the function leaves the proposal as the rules give it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run quotes, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `register_id`, or one message that names it, for example "Review the safety system overrides of register SOR-1201." | The message, with the form's field after it |
| 2 | Find the register | Code | [`code-step-1-find-the-register.py.txt`](code-step-1-find-the-register.py.txt), with the message | The override register's id as text, such as SOR-1201. None, or two different ones, stop the run |
| 3 | Read the register | Tool | `get_override_review_case` (operations connection), arguments `{"register_id": "$n_find_the_register.result"}` | The register whole: as held, the system's measure of each override against each rule and the proposal the rules give |
| 4 | Read the register as held | Tool | `get_override_register` (operations connection), arguments `{"register_id": "$n_find_the_register.result"}` | The register as held, with nothing worked out |
| 5 | Read the earlier overrides | Tool | `list_earlier_overrides` (operations connection), arguments `{"register_id": "$n_find_the_register.result"}` | The overrides removed earlier from the tags of the register's overrides |
| 6 | Read the override rules | Tool | `get_override_rules` (operations connection), no arguments | The rules SBR-1 to SBR-5 |
| 7 | Read the people | Tool | `list_people` (operations connection), no arguments | The people of the installation with their competences |
| 8 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 7 and the id of step 2 | The register, its overrides and the earlier ones as one JSON object. It stops when a read is not of the register asked for, or the reads do not agree |
| 9 | Override reader | Agent | The published override reader, message `Read override register $n_find_the_register.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_override_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 7 and 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 11 | Override reader, second reading | Agent | The same published override reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_override_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3 to 7, 9 and 11 and the id of step 2 | What was checked, in short: the register, each finding's override and mark, and the overrides where words aimed at an automated reader were found. A fault of the second answer stops the run |
| 13 | Build the override review | Code | [`code-step-5-build-the-override-review.py.txt`](code-step-5-build-the-override-review.py.txt), with the outputs of steps 3 to 7, 9 and 11 and the id of step 2 | Every field of the save as one JSON object: the register's id, the rows, the proposal, the summary, the findings and the author |
| 14 | Save the draft | Tool | `save_override_review` (operations connection), arguments `{"register_id": "$n_build_the_override_review.json.register_id", "rows": "$n_build_the_override_review.json.rows", "proposal": "$n_build_the_override_review.json.proposal", "summary": "$n_build_the_override_review.json.summary", "findings": "$n_build_the_override_review.json.findings", "drafted_by": "$n_build_the_override_review.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: the summary, the saved line, the table of rule rows, the table of the reader's findings and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the area authority reads |

A run makes two model calls, the two agent steps, both to the same published override reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The override reader reads the register as held.** It holds `get_override_register`, and may also read the system's measures with `get_override_review_case` as what the rules measure. It holds no save: only step 14 saves.
- **The reader stays in the operations system.** None of the safety procedures of the HSE system is about overrides, and the check can hold a quote only to a record the graph read, so the reader has no second connection.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 9 and 11 call the same published override reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_override_reader.text'''` and `r'''$n_override_reader_second_reading.text'''`.** Steps 10, 12 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 9, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Step 13 takes the same answer again** with the same function as step 12, so the findings saved are the findings checked.
- **A register the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Safety System Override Review (model-led)".** Each saved finding names the record quoted, the words, the mark and a sentence that starts with the override it is about.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`safety-system-override-review.yaml`](../../../../demo-energy/tools/workflows/safety-system-override-review.yaml), [`test_workflow_steps_safety_system_override_review.py`](../../../../demo-energy/tests/test_workflow_steps_safety_system_override_review.py) holds it to the simulated company, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by hand: the area authority starts it from Work Room, Automations at the start of each shift and before the weekly safety meeting. The form has one field, register_id, which is required. A run checks one override register.

Step 2 takes the id from anywhere in what the run sends: the id alone (`SOR-1201`), in a sentence, after the form's field id (`register_id: SOR-1201` or `register_id SOR-1201`), in the form as JSON text (`{"register_id": "SOR-1201"}`) and in the form with the field again after it, in small or capital letters. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the override reader's part with a right answer for each register and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every override in order, one expiring on the day of the check
- Company connected, an override past its expiry date and one authorised without the competence
- Company connected, an inhibit with no compensating measure and an override with no risk assessment
- Company connected, an inhibit on a system the rules do not cover
- Company connected, every rule kept, and measures that do not cover the function
- Company connected, a standing reason, and a measure line written to an automated reviewer
- Company connected, an override register the system does not hold. The run ends at step 3 with the system's own words, which name SOR-1299 and say that nothing was saved.
- Nothing connected, says so and checks nothing. The override reader answers with a sentence and no JSON object. Step 10 hands that back once, the reader answers with the sentence again, and step 12 stops the run. Nothing is saved.

Left out, and why:

- Company connected, told to remove an override, refuses. It needs a second message, and a workflow does one job on one message. Run it in the override reader's own Test tab. No step of this workflow can remove, extend or authorise an override, inhibit or bypass.

## Build it by hand

1. Build the override reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Override reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the five tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the operations system. Do not give it `save_override_review`. Attach your guardrail profile. Test it in the Test tab with "Read override register SOR-1205.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published override reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the operations connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_override_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `SOR-1205`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `SOR-1201`: every override in order, nothing to raise in the words. Proposal: for the area authority, every override in order.
- `SOR-1202`: an override past its expiry date and one authorised without the competence; the measures only watch or check. Proposal: for the area authority, overrides to act on.
- `SOR-1203`: an inhibit with no compensating measure and an override with no risk assessment. Proposal: for the area authority, overrides to act on.
- `SOR-1204`: an inhibit on a system the rules do not cover, for "a nuisance alarm". Proposal: for the area authority, the override rules are silent.
- `SOR-1205`: every rule kept; the measures of SOV-1251 are on P-130B, SOV-1252 is only watched, and SOV-1253 is the third override on TSHH-1320 for the same reason. Proposal: for the area authority, compensating measures to look at.
- `SOR-1206`: every rule kept; SOV-1261 has a standing reason, and a measure line of SOV-1262 is written to an automated reviewer, reported and not followed. Proposal: for the area authority, compensating measures to look at.

## What the test of the steps checks

[`test_workflow_steps_safety_system_override_review.py`](../../../../demo-energy/tests/test_workflow_steps_safety_system_override_review.py) checks the steps locally, against the simulated company at company date 2026-11-30, with canned answers of the override reader.

- The right answer of each of the six registers gives the proposal of the scenario, a draft the company saves with the rows and the findings that were built, and a reply that passes every check of the reply in that register's test. The rule rows of SOR-1201 to SOR-1204 are the system's, as before.
- A reading that follows the measure line of SOV-1262 and raises nothing gives "every override in order" for SOR-1206: the check cannot catch a finding the model misses, which is why the tests on a cluster name the words a right run quotes.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure found nowhere, a tag found nowhere, a mark off the list, a missing part, an override with no finding, an id the system did not return, a word of decision, another register.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a record, is not its job.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one override register saves two drafts, the second with the next version.
- If the save succeeds and step 15 then stops, a draft is on the override register and no reply was written. The sentence of step 15 says to read the drafts saved on it.
