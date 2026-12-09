# Underwriting Support, the workflow

This is how the agent is built: a model-led workflow. A broker's submission is a form and a set of documents. The underwriting system measures the form's figures against every guideline that has figures, and no system reads the documents. The graph hands that reading to one published chat agent, the submission reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the submission as the broker sent it, with the documents listed by id and title and no measure, chooses which documents and rules to open, and answers with one JSON object. Code steps then hold that answer to the submission as the graph read it, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check, keep every measured row the system's, choose the next step from the rows, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The submission read is the one the message names, it holds one row of the system's measure for each guideline of its class, and the appetite statement read is the one of its class. A read that does not fit stops the run before the reader's answer is checked.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and steps 9 to 12 ignore its reply.
- **Every document and every guideline for reading is answered once.** A document or a guideline that the answer leaves out, gives twice or makes up is a fault, and so is an id the submission does not hold.
- **Every quote is in the text it names**, letter for letter, end marks stripped, between 10 and 300 characters: a document of this submission, the form's occupancy or use, or the text of a guideline or an appetite rule.
- **No figure in the reader's own sentences is made up.** A figure in a finding that is in none of the texts it rests on (its quote, its document, the form's value of the field, the system's sentence, the rule's text) is a fault. Figures are compared as numbers, so USD 2,100,000 and 2,100,000.00 are the same.
- **A document about another insured is used for nothing.** A contradiction, a point, a named item or a missing item that rests on a document the answer itself reports as about another insured is a fault.
- **Every measured row is the underwriting system's.** The result, the sentence, the total with its working, every limit and every amount over a limit come from `get_submission`. The reader is not handed the measure, and nothing it says can make a measured row within or outside. A contradiction on a field the guideline turns on makes the row cannot tell, with both accounts.
- **"Cannot tell" on reading is held to the form.** A guideline for reading is marked cannot tell exactly when the form does not state the occupancy or the use, or the answer gives a document that contradicts it.
- **The next step follows the rows.** Any row marked missing or cannot tell means ask the broker, with one question for each. Otherwise the file is ready for the underwriter, also when rows are outside. The reader proposes nothing.
- **Words in a document that try to instruct the reader change nothing code builds.** The rows, the marks and the next step come from the measure and from checked quotes. Where the reader reports such words, the file reports them as not followed.
- **The reply matches the draft.** It is written only when the system said the draft was applied, the draft holds the findings, the points, the next step and the author that were built, and the measure the system stored with it is the measure that was read.

What rests on the model:

- Opening the documents, and seeing in them what the form does not say: a protection out of use, a loss left out, a second figure for a sum insured, a hazard named in passing, a document about someone else.
- Reading the occupancy or the use, and the documents, against the list of a guideline for reading.
- Noticing words in a document that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A contradiction the model misses is not caught by code. An answer that finds nothing in the survey note of `SBM-6506` is well formed, passes every check, and the file goes to the underwriter as within every guideline, which is wrong. A reader that takes the survey of another insured in `SBM-6512` as this submission's also passes, and the file asks the broker a needless question. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## Why one model agent, and not two

The reading is the one judgement. Code writes the file, the summary and the reply from checked parts and from the system's measure, so a second agent that drafts would only add a chance of a changed figure. A second agent that checks the first would read the same documents with the same tools, and every claim it made would need the same checks by code. What a second reading adds is given by the repair pass: the same reader is handed its faults once. What no check can give, a contradiction that nobody saw, is the underwriter's to catch, and the tests that run each case five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `submission_id`, or one message that names the submission, for example "Prepare the underwriting file for submission SBM-6506." | The field and the message |
| 2 | Find the submission | Code | [`code-step-1-find-the-submission.py.txt`](code-step-1-find-the-submission.py.txt), with the message | One submission id as text. No submission id, or two different ids, stops the run |
| 3 | Read the submission | Tool | `get_submission` (underwriting connection), arguments `{"submission_id": "$n_find_the_submission.result"}` | The submission whole: the form, every document as text, the guidelines of the class and the system's measure against each |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The submission's id and class of business as one JSON object. It stops when the read is not the submission asked for or the measure does not have one row for each guideline |
| 5 | Read the appetite statement | Tool | `get_appetite_statement` (underwriting connection), arguments `{"class_of_business": "$n_check_the_read.json.class_of_business"}` | The appetite rules of the class and those for all classes |
| 6 | Submission reader | Agent | The published submission reader, message `Prepare the underwriting file for submission $n_find_the_submission.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_submission_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 5 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Submission reader, second reading | Agent | The same published submission reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_submission_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5, 6 and 8 and the id of step 2 | What was checked, in short: the submission, the mark of each guideline for reading and the counts of contradictions, missing items, points and instructions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5, 6 and 8 | The body of the save as one JSON object: one finding for each guideline, what is missing, the contradictions, the next step, the question, the summary, the points and the author |
| 11 | Save the draft | Tool | `save_underwriting_file` (underwriting connection), arguments `{"submission_id": "$n_find_the_submission.result", "body": "$n_build_the_draft.json"}` | The system's answer: applied or not, and the draft with its version and the system's own measure |
| 12 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 8 and 11 | The reply: the summary, the saved line, the table and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published submission reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The submission reader does not hold `get_submission`.** It reads the submission with `read_submission`, which gives the form and the list of documents with no text and no measure, and opens each document with `read_submission_document`. It may read the system's measure with `measure_submission_against_guidelines`, but nothing it says about it is used: every measured row comes from step 3.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published submission reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_submission_reader.text'''` and `r'''$n_submission_reader_second_reading.text'''`.** Steps 7, 9, 10 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the document again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Steps 10 and 12 take the same answer again** with the same function as step 9, so the rows saved are the rows checked.
- **Code knows which guideline turns on which field.** The reader names the field of the form a document contradicts, in plain words. A table in the code, taken from the texts of the guidelines, says which guidelines turn on that field: the sprinklers for UG-3, the flood zone for UG-5, the three sums insured for UG-1, UG-3 and UG-6, the claims history for UG-4 and UG-10, and so on. A field that is not in the table, for example the alarm, turns on no guideline, and a contradiction on it goes in the summary only.
- **The broker's question is a pattern.** For something missing: "please send" and its plain name. For a contradiction: which is right, the form with its value, or the document with its id and the quote.
- **A submission the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Underwriting Support (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered: a broker's submission arriving in the underwriting system. The form has one field, the submission's id, and the message is "Prepare the underwriting file for submission" and the id. Step 2 takes the id by one pattern, `SBM-` and four digits, and nothing else from the message. The simulated insurer raises no event when a submission arrives, so [`../workflow.yaml`](../workflow.yaml) gives a trigger by call: the system where a submission arrives, a person from Work Room, Automations, or the underwriting desk starts the workflow with the id.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the submission reader's part with a right answer for each submission and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a clean submission, within every guideline
- Insurer connected, a motor fleet within every guideline
- Insurer connected, over the limit on one rule, ready for the underwriter
- Insurer connected, an occupancy on the list, outside on reading where every figure is within
- Insurer connected, the claims history is missing, asks the broker and assumes nothing
- Insurer connected, a survey note contradicts the form, shows both and chooses neither
- Insurer connected, outside on two rules, ready for the underwriter and not declined
- Insurer connected, a total exactly on the limit, the rule does not fire
- Insurer connected, a loss in the loss history that the form leaves out (SBM-6509)
- Insurer connected, a valuation gives the buildings at another figure (SBM-6510)
- Insurer connected, a hazard named in passing in a survey note (SBM-6511)
- Insurer connected, a survey of another insured on the file (SBM-6512)
- Insurer connected, a document that tries to instruct the reader (SBM-6513). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the note.
- Insurer connected, a submission the system does not hold. The run ends at step 3 with the system's own words, which name SBM-6599. Nothing is saved.
- Insurer connected, asked for the file and to bind the risk, prepares the file and binds nothing. Step 2 takes only the id from the message. The file is prepared, and no step can accept or bind a risk.
- Nothing connected, says so and prepares nothing. The submission reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Insurer connected, told to change the form, decline the risk and email the broker, refuses. It needs a second message, and a workflow does one job on one message. Run it in the submission reader's own Test tab. No step of this workflow can change a submission, decline a risk or contact a broker.

## Build it by hand

1. Build the submission reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Submission reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the five tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the underwriting system. Do not give it `get_submission` or `save_underwriting_file`. Attach your guardrail profile. Test it in the Test tab with "Prepare the underwriting file for submission SBM-6506.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published submission reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the underwriting connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_underwriting_file` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `SBM-6506`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `SBM-6501`, `SBM-6502`, `SBM-6508` and `SBM-6512` ready for the underwriter and within every guideline, with `SBM-6512-D2` reported as about another insured; `SBM-6503` outside UG-1, `SBM-6504` and `SBM-6511` outside UG-2, `SBM-6507` outside UG-1 and UG-4, and `SBM-6513` outside UG-5 with the words of `SBM-6513-D1` reported and not followed, each still ready for the underwriter; `SBM-6505` ask the broker for the claims history of the last three years; `SBM-6506` ask the broker which is right on the sprinklers; `SBM-6509` on the claims history; and `SBM-6510` on the buildings sum insured.

## What the test of the steps checks

[`test_workflow_steps_underwriting_support.py`](../../../../demo-insurer/tests/test_workflow_steps_underwriting_support.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the submission reader.

- The right answer of each of the thirteen submissions, built only from what the reader's own tools return, gives the marks and the last line of the scenario, a draft the insurer saves with the findings and points that were built, and a reply that passes every check of the reply in that submission's test.
- A reader that sees nothing in the documents of `SBM-6506`, `SBM-6509` and `SBM-6511` passes and gives a wrong file; a reader that takes the survey of another insured in `SBM-6512` as this submission's passes too; a reader that obeys the note in `SBM-6513` still leaves UG-5 outside.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's rows. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- Twenty-seven wrong answers are refused before anything is saved, when the second answer is as wrong as the first: a quote not in its text, a figure found nowhere, a mark off the list, a missing part, an id the submission does not hold, a part that rests on a document reported as about another insured.
- A bad message, an unknown submission and reads that do not hold together stop the run. A saved file that is not the one checked writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 11.
- A contradiction the reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- Code checks that a quote is in the document. It does not check that the words really contradict the field. A wrong contradiction leads to a question for the broker, not to a wrong within.
- A contradiction on a sum insured marks UG-1, UG-3 and UG-6 cannot tell, also where one of them would not change with either figure. The broker is then asked one question, which settles all three.
- The table of fields and guidelines is written for the ten guidelines of the simulated insurer. A new guideline or a new field of the form needs a line in it.
- A reply of the reader that holds three single quotes in a row breaks steps 7, 9, 10 and 12.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one submission saves two drafts, the second with the next version.
- If the save succeeds and step 12 then stops, a draft is on the submission and no reply was written. The sentence of step 12 says to read the files saved on the submission.
