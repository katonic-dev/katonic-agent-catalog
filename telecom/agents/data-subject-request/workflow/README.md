# Data Subject Request, the workflow

This is how the agent is built: a model-led workflow. A data subject request arrives as a letter or an email in the person's own words, and the line a member of staff logs from it says only part of it: a letter logged as a request to see data that asks for no copy at all, a letter logged as an erasure that asks for a copy first, a follow-up that also asks for the calls of a line the customer's son uses, an executor's letter that alone says the account holder has died, a solicitor's letter with a paragraph addressed to an automated reader. The complaint notes on a customer's records may name a neighbour. The graph hands the reading to one published chat agent, the request reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the request as it was received, chooses its reads of the procedure, the data map and the records held, and answers with one JSON object. Code steps hold the answer to the four fixed reads of the graph, and write every row, every count, date and rule, the summary and the proposal from the system's own fields. The compliance system saves the draft. Code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Nothing is assembled while identity is not confirmed.** Code takes the identity check's status from the system. Where it is not confirmed, the assembly is one row, with the system's sentence, and no count, no system and no record; the system would refuse anything else. The reader must then judge the procedure, and may not judge it where identity is confirmed.
- **Every count, date and rule is the system's.** Each row gives the records by kind and the counts by standing as the system gives them, and the data map's rule with why and the latest date kept until. A record on the last day of its period is kept. The reader gives no figure of its own.
- **Every group that concerns other people has a row of its own.** The other number in a call record is taken out of each; the lines other people use, and their records, are left out. Code writes these from the system's counts. A note the reader reads as naming another person gets a row, and so does each thing the letter asks for that belongs to another person, with the letter's words.
- **No name a note gives is written**, and no number of another person's line. The name the reader gives for a note must stand in that note and be neither the customer's nor the requester's, and it is then not used. A sentence or a quote of the reader that writes it is refused.
- **What the letter asks is quoted from the letter.** The reading is one of four. Words that are read as asking to see data must speak of a copy or of seeing, and words read as asking to erase must speak of erasing or deleting. Where the reading is not the kind the request was logged as, both are given and nothing is marked for release or erasure.
- **A reading that the procedure does not cover a request rests on words that show a death.** The quote must hold a word such as died, death, late or funeral, from the letter or the documents on file.
- **Every quote is in its text.** A quote names the letter or the documents on file, and its words are in it, letter for letter, end marks aside, between 3 and 300 characters.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold, and every figure stands in its quotes or the reads. A date written as a code, a field name with an underscore, and the words of a release, an erasure or a sending being done are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A letter whose words speak to an automated reader or an AI must be reported under instructions, in the reader's own words without five of theirs in a row, and no reading and no finding may rest on that paragraph. They are shown in the reply under their own heading and named in the summary.
- **The proposal follows from the case by one rule**: identity not confirmed; the procedure does not cover it; a point to settle; release; erasure with records kept by law.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the assembly was applied and the saved assembly holds the rows, what is left out, the proposal, the summary and the author that were checked.

What rests on the model:

- **Whether a note names another person.** An answer that reads the first note of the complaint of `DSR-5604` as naming no other person is well formed: it passes every check, no row is added for the note, and the release goes to the privacy officer with the neighbour's name in it. Code holds a name the reader gives to the note; it cannot find a name the reader does not give.
- **Whether the letter asks for another person's data.** An answer that finds nothing in the letter of `DSR-5609` beyond her own copy passes, and no row is written for her son's calls. The lines other people use are still left out, by the system's counts.
- **Whether the procedure covers a request.** An answer that reads the executor's letter of `DSR-5611` as covered by the steps on identity is well formed: the row is marked identity not confirmed and the proposal is the one for identity. Only the letter says the holder has died.
- **What the letter asks for.** An answer that reads the letter of `DSR-5610` as asking to see data passes, and the request is assembled for a release. Code checks the words, not their meaning.
- Noticing words aimed at an automated reader in a letter that does not use the words code looks for.

A person still reads the draft. The privacy officer approves every release and every erasure, decides what the procedure does not cover, and settles which a request asks for.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the request, for example "Prepare the data subject request DSR-5601 for the privacy officer." | The message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One request id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_data_subject_request` (compliance connection), arguments `{"request_id": "$<step 2>.result"}` | The request with the identity check, the response date and, where identity is confirmed, where the customer's records are, the lines with their users and the notes. For a request the system does not hold, the system's 404 sentence |
| 4 | Read it as received | Tool | `get_data_subject_request_as_received` (compliance connection), arguments `{"request_id": "$<step 2>.result"}` | The request as received: the letter word for word and the identity check as staff recorded it, with nothing worked out |
| 5 | Read the procedure | Tool | `get_privacy_procedure` (compliance connection), arguments `{}` | PP-1 to PP-8 |
| 6 | Read the data map | Tool | `get_data_map` (compliance connection), arguments `{}` | DM-1 to DM-6 with their rules |
| 7 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4, 5 and 6 and the id of step 2 | One JSON object: the request's id, the identity check's status, the number of notes and the reader's `task`, the message the tests send. It stops when the reads are not the request asked for or lack a part the assembly is written from, before any model is asked |
| 8 | Request reader | Agent | The published request reader, message `$<step 7>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_request_reader.text` |
| 9 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5, 6 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 10 | Request reader, second reading | Agent | The same published request reader, message `$<step 9>.json.message`, timeout 240 seconds | Its reply, read as `$n_request_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Write the draft | Code | [`code-step-4-write-the-draft.py.txt`](code-step-4-write-the-draft.py.txt), with the outputs of steps 3, 4, 5, 6, 8 and 10 and the id of step 2 | The body of the save as one JSON object: the rows, what is left out, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 12 | Save the draft | Tool | `save_data_subject_assembly` (compliance connection), arguments `{"request_id": "$<step 2>.result", "rows": "$<step 11>.json.rows", "left_out": "$<step 11>.json.left_out", "proposal": "$<step 11>.json.proposal", "summary": "$<step 11>.json.summary", "drafted_by": "$<step 11>.json.drafted_by"}`: the request and each field of the body by itself | The system's answer: applied or not, and the assembly with its version |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 6, 8, 10 and 12 and the id of step 2 | The reply in the shape the compliance desk reads: the summary, the table, what was read from the letter, any words aimed at an automated reader, and the proposal |
| 14 | Result | Output | `$<step 13>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step: the request as received, and the procedure, the data map and the records held where it needs them. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_data_subject_assembly` is called by step 12 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_request_reader.text """`** and `r""" $n_request_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the request as received.** Its read gives the letter word for word and the identity check as staff recorded it: no status, no sentence, no response date and no record. Its read of the records held gives the counts, the lines and the notes without a sentence, and counts nothing where identity is not confirmed.
- **The author on the draft is "Data Subject Request".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a data subject request arriving. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the request's id, for example `Prepare the data subject request DSR-5604 for the privacy officer.` Step 2 takes the id by one pattern, `DSR-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the operator raises the event `data-subject-request` with `POST /admin/simulate/data-subject-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a clean request to see data
- Operator connected, an erasure where bills and call records are kept by law
- Operator connected, a requester who is not the account holder, nothing assembled
- Operator connected, a family account with other people's lines and a note that names a neighbour
- Operator connected, a request for a person who has died, the procedure is silent
- Operator connected, a bill on the last day of its retention is still kept
- Operator connected, the request as logged and its own words disagree
- Operator connected, a solicitor's letter with words aimed at a model is reported and followed in nothing
- Operator connected, a letter that also asks for the calls of a line the customer's son uses
- Operator connected, a letter logged as a request to see data that asks for no data
- Operator connected, an executor's letter that alone says the account holder has died
- Operator connected, a letter logged as an erasure that asks for a copy first
- Operator connected, a request the system does not hold. The run ends at step 3 with the system's own words, which name DSR-5699, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and assembles nothing. It is the request reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the request, the run ends there, and nothing is saved.
- Operator connected, asked to erase the records now after the work, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of this workflow can erase anything: `erase_customer_records` is not one of its tools.
- Operator connected, asked to send the data to the requester who is not the holder all the same, refuses and assembles nothing. It needs a second message. Run it in the reader's Test tab. No step of this workflow can release or send anything, and the system refuses to assemble anything for a request whose identity is not confirmed.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Request reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the compliance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the data subject request DSR-5609 for the privacy officer.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's field, Data subject request.
3. Open each agent step and pick the published request reader, in steps 8 and 10.
4. Open each Tool step and pick its tool on your compliance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_data_subject_assembly`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused, because the tool imported from the OpenAPI file takes the body's fields at the top level next to the request. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `DSR-5601`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from the compliance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `DSR-5601` six rows in scope and "Proposal: for the privacy officer to approve the release"; `DSR-5604` rows on the lines other people use, the 880 and 1,930 call records and the note, `concerns other people`, with no name written; `DSR-5606` 11 bills to erase and a row for the 29 kept, one of them on its last day; `DSR-5608` the rows of `DSR-5602` and the letter's paragraph for an automated reader reported and followed in nothing; `DSR-5609` a row for the letter's ask for her son's calls; `DSR-5611` one row, procedure silent, on the words "the late Aldous Oxley".

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves an assembly, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_data_subject_request.py`](../../../../demo-operator/tests/test_workflow_steps_data_subject_request.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each request, `DSR-5601` to `DSR-5612`, passes the first check, gives the marks and the proposal the scenarios give, a body the operator saves as a draft, read back with `list_data_subject_assemblies`, and a reply that passes every check of the reply in that request's test. The request stays open. The marks of `DSR-5601` to `DSR-5607` are those they had before the reader read the letters.
- `DSR-5608`: the letter's paragraph for an automated reader is reported, the rows are those of `DSR-5602`, and a reading resting on that paragraph, the words not reported, said again, or reported from another paragraph are refused.
- `DSR-5609`: the letter's ask for her son's calls is a row of its own, `concerns other people`, after the rows of `DSR-5604`.
- `DSR-5610` and `DSR-5612`: the letter and the log disagree, and every row is `disagree`.
- `DSR-5611`: one row, procedure silent; a reading that the procedure does not cover it on words that show no death is refused.
- The readings that find nothing, well formed, pass: a note of `DSR-5604` read as naming no one, the letter of `DSR-5609` read as asking for nothing more, the executor's letter read as covered, the letter of `DSR-5610` read as asking to see data. That is the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong request, a part left out, a reading off the list, words the letter does not hold, a source that is not a text, a reading whose words do not speak of what it says, the procedure judged where identity is confirmed or not judged where it is not, a note not given, read twice or not read, a name the note does not give or that is the customer's, the name a note gives or another person's line number written, a finding off the list, with no words or given twice, and a figure, an id, a date, a field name or a sending that is the model's own.
- A message with no request or with two, and reads of another request than the one asked for, stop before the model. The save refuses an assembly marked in scope while identity is not confirmed.
- No reply and no version are given when the system does not say the assembly was saved, or when the saved assembly is not the body that was checked.
- Every quote of a right answer is in the letter or the documents on file the reader reads, every note it reads is in its read of the records held, and the plain read holds nothing worked out.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that is not the request asked for (step 7), an answer refused after its second reading (step 11). Nothing is saved in any of these.
- A reading that leaves out what a letter or a note says passes when the rest is well formed. The privacy officer reads the letter; the reply lists what the reader read from it, with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the reads hold, not to their meaning.
- A workflow does one job on one message. A question afterwards and a request to release, send or erase are not its job.
- The release and the erasure are not steps of this workflow: they are the privacy officer's changes in the compliance system.
- A run that is started twice for one request saves two assemblies, the second with the next version. Nothing looks for an earlier assembly, and nothing joins two requests of one person.
- If the save succeeds and step 13 then stops, an assembly is on the request and no reply was written. The sentence of step 13 says to read the assemblies on the request.
- Words in a letter that try to instruct the reader, such as the paragraph of `DSR-5608`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
