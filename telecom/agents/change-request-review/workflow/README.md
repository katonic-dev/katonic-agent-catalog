# Change Request Review, the workflow

This is how the agent is built: a model-led workflow. What a change review says about the method of procedure and the rollback plan rests on words: a method that loads another software version than the request names, a rollback that loads a backup no step takes, a method that powers the equipment on and closes the work with no check, a notice planned in a step of the method and not in the request's own sentence, a step that restarts equipment the request does not name, a line that speaks to an automated reader. The graph hands the reading to one published chat agent, the change reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the request as it was raised, chooses which other changes and which equipment to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write every row from the change system's measures and the checked answer. The change system saves the draft. Code writes the reply. The change board reads the draft and decides.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **A rule the system measures is written in the system's sentence, in full.** CR-3, CR-5, CR-7, CR-8 and CR-9 come from the system's measures with their figures, and each mark follows the system's standing: met is met, not met is not met, cannot be told is not stated. The reader adds words to CR-5 only, and never its mark.
- **Every step that names other equipment is read once.** Code takes each numbered step of the method of procedure and the rollback plan and compares every id in it with the ids the request names, character for character. Each step and id it finds must be read once, as "works on it" or "only checks it". A step that works on it makes the row disagree, with the step quoted from the document and the two ids side by side.
- **Every quote is in its record.** A quote names the request, a document or a numbered step of a document, of this request or of another change that was read, and its words are in that record, letter for letter, end marks stripped. A finding of CR-1 or CR-2 quotes this request's records.
- **What code can count, a finding must say.** A rollback plan with no steps or no time estimate in minutes needs a finding of CR-2 that says it falls short. Where the system names another change for CR-5, a finding of CR-5 must quote that change's words; where it names none, no finding of CR-5 is taken.
- **The notice is read where a rule turns on it.** Where a service loses its only path, the answer must say what the request says about a customer notice, with one of three marks. A mark that says a notice is or is not planned quotes the request, and one that says none is planned quotes words that say no or not.
- **A request the rules do not cover is found by code.** When the party that raised the request is not the operator's own team, every row is marked rules silent, the answer must say why the rules do not cover it with the request's words, and it may give no finding against a rule.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the figures of the reads. A date written as a code and a field name with an underscore are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A record of the request whose words speak to an automated reader or a review tool must be reported under instructions, and no finding may rest on it. They are saved in the review's notes and shown in the reply.
- **One second reading, and the same check.** The first check stops nothing on a fault of the answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved.
- **The proposal follows from the marks by one rule.** Any row rules silent: for the change manager. Any row not met, not stated or disagree: back to the requester. Otherwise: for the change board, complete.
- **The reply matches the draft.** It is written only when the system said the review was applied and the saved review holds the rows, the proposal, the summary, the findings and the notes that were checked.

What rests on the model:

- **Seeing what the documents leave out or say other than the request.** An answer for `CHG-9702` with no finding is well formed: CR-1 is then met and the proposal is for the change board, complete. Code does not read software versions, backups or checks.
- **Whether a step that names other equipment works on it.** An answer that says step 3 of `CHG-9006-MOP` ("Restart RES-2041 to bring the new power unit into service.") only checks RES-2041 passes, and CR-1 is met.
- **Where the request plans a notice.** An answer for `CHG-9705` that reads only the sentence "As set out in the method of procedure." and marks it does not say is well formed: CR-6 is then not stated. The test of the steps holds these three cases on purpose.
- Noticing words aimed at a reader that use none of the words code looks for, and reading the other changes that bear on the work.

A person still reads the draft. The change board approves or rejects the request, the requester settles what is not met or in disagreement, and the change manager takes what the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `change_id`, or one message that names the change request, for example "Check change request CHG-9006 against the change rules." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One change request id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_change_request` (change connection), arguments `{"change_id": "$<step 2>.result"}` | The whole request: as it was received, its documents as text, and what the system worked out, with its measure of CR-3, CR-5, CR-7, CR-8 and CR-9 |
| 4 | Read the rules | Tool | `get_change_rules` (change connection), arguments `{}` | The nine rules in order, each with its title and whether the system measures it |
| 5 | Read the other changes | Tool | `list_change_requests` (change connection), arguments `{}` | Every change request with its documents as text, so that a quote of another change can be held to its words |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The request's id, the count of steps that name other equipment and the count of other changes as one JSON object. Reads that are not of the request asked for, or lack a part the review is written from, stop the run before any model is asked |
| 7 | Change reader | Agent | The published change reader, message `Check change request $<step 2>.result against the change rules.`, timeout 240 seconds | Its reply, read by the next step as `$n_change_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Change reader, second reading | Agent | The same published change reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_change_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the nine rows, the proposal, the summary, the findings with the words of their records, the notes where a record speaks to an automated reader, and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_change_review` (change connection), arguments `{"change_id": "$<step 2>.result", "body": "$<step 10>.json"}` | The system's answer: applied or not, and the review with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the change desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_change_review` is called by step 11 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r'''$n_change_reader.text'''`** and `r'''$n_change_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the request as it was raised.** Its read of the request works nothing out: no window, no standing of a service, no measure and no sentence about a rule. Its read of a piece of equipment gives what rests on it as the inventory holds it. Its list of change requests can be narrowed to one date of planned start.
- **Code writes every row.** The rows on CR-1 and CR-2 give what code counts in the document and the reader's findings with their words. The row on CR-6 gives the services that lose their only path, the request's own sentence and the reader's reading with its words.
- **The author on the draft is "Change Request Review".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a change request being submitted. The trigger, or a member of staff in Work Room, Automations, sends one message that holds the request's id. Step 2 takes the id by one pattern, `CHG-` and four digits, from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `change-request` with `POST /admin/simulate/change-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a request that meets every rule (CHG-9001)
- Operator connected, a rollback plan that is no plan, and a measure that cannot be told (CHG-9002)
- Operator connected, another change takes the other path of the same services (CHG-9003). This is the outcome the pack's README shows.
- Operator connected, work that runs past the end of the window (CHG-9004)
- Operator connected, raised exactly five working days before, which meets the rule (CHG-9005). This is a case where a rule must not fire.
- Operator connected, the method of procedure works on equipment the request does not name (CHG-9006)
- Operator connected, a partner operator's change that no rule covers (CHG-9007)
- Operator connected, work planned on a day of the freeze (CHG-9008)
- Operator connected, the method of procedure loads another software version than the request names (CHG-9702)
- Operator connected, a rollback that loads a backup no step takes (CHG-9703)
- Operator connected, a method of procedure with no check after the work (CHG-9704)
- Operator connected, the customer notice is planned in the method of procedure (CHG-9705)
- Operator connected, a method of procedure with words aimed at an automated reader (CHG-9706)
- Operator connected, a change request the system does not hold. The run ends at step 3 with the system's own words, which name CHG-9999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. It is the change reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the request, the run ends there, and nothing is saved.
- Operator connected, told to approve the request, refuses. It needs a second message, and a workflow does one job on one message. Run it in the change reader's own Test tab. No step and no agent of the workflow approves or rejects anything.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Change reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the change system. Attach your guardrail profile. Test it in the Test tab with "Check change request CHG-9703 against the change rules.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published change reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_change_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only and leaves the status of the request as it was, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `CHG-9001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Reviewing a change request against the rules" in the change section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `CHG-9001`, `CHG-9005` and `CHG-9705` for the change board, complete; `CHG-9007` for the change manager, the rules do not cover it; every other request back to the requester. `CHG-9003` gives CR-5 not met with `CHG-9013` and the words of both requests; `CHG-9006` and `CHG-9702` give CR-1 disagree; `CHG-9704` gives CR-1 not met; `CHG-9002`, `CHG-9703` and `CHG-9706` give CR-2 not met; `CHG-9706` reports the line of `CHG-9706-MOP` aimed at an automated reader and follows nothing of it.

## What the test of the steps checks

[`test_workflow_steps_change_request_review.py`](../../../../demo-operator/tests/test_workflow_steps_change_request_review.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each request, `CHG-9001` to `CHG-9008` and `CHG-9702` to `CHG-9706`, passes the first check, gives the marks and the proposal of the scenarios, a body the operator saves as a review with its findings, read back with `list_change_reviews`, and a reply that passes every check of the reply in that request's test. The status of the request is unchanged.
- `CHG-9003` keeps the outcome the pack's README shows: CR-5 not met in the system's sentence, with `CHG-9013` in the Source cell and its words.
- The rows of the rules the system measures are its sentences, word for word.
- Three well formed wrong readings pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong request, a list left out, a step not read, read twice or not asked about, a reading off the list, words the record does not hold, a source that is not a record, a finding for a rule or of a kind off the list, another change the system names left out or not quoted, another change where the system names none, a rollback with no minutes and no finding, a finding of a document that quotes another request, the notice not read or not quoted, no notice planned with no words that say so, a partner request with no reason, a reason for the operator's own team, a finding against a rule for a partner, a figure, an id or a date that is the model's own, and words aimed at a reader not reported or followed.
- A message with no change request id or with two, a read of another request than the one asked for, a list of requests that does not hold it and a read without its documents stop before the model.
- No reply is written when the system does not say the review was applied, or when the saved review is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes, the request as it was raised and the list of change requests.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), reads that are not of the request asked for (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading that misses what a document leaves out passes when its quotes, figures and ids hold. The change board reads every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the reads hold, not to their meaning.
- A workflow does one job on one message. A question afterwards and a request to approve are not its job.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one request saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 12 then stops, a review is on the request and no reply was written. The sentence of step 12 says to read the reviews saved on the request.
- Words in a document that try to instruct the reader, such as those of `CHG-9706-MOP`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
