# Tender Response, the workflow

This is how the agent is built: a model-led workflow. What a tender response turns on is in words: a question the library's word search misses, a source that gives a method where the question asks for a number, a source that answers half of a question, two approved answers that say different things, a word shared by a source that is about something else, a requirement the buyer sets outside its questions, and a line of the document addressed to an automated reader. The graph hands the reading to one published chat agent, the tender reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the buyer's document as it was received, finds each question, runs its own searches of the library as recorded, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph, mark each question by the system's dates, copy each answer from its source and write every row, the summary and the proposal. The business system saves the draft. Code writes the reply. The bid manager approves every answer and submits the response.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every question has one row, in the tender's order.** The reader must read each question the tender holds, once and in order, and quote it as the document gives it: the words must be in the document letter for letter and hold the question as the bid team keyed it.
- **A source may be used only when the system says it is in date.** A source the reader says answers a question and the system says has expired gives no answer: the row is marked source expired and names the source for its owner to renew. A source whose expiry day is the operator date gives an answer, and the row is marked answered, source on its expiry day, with the date. The reader judges no date.
- **An answer is the source's own words.** An approved answer's text is copied whole from the record, and a certificate's answer is its own record's sentence with its expiry date. No model writes a word of an answer, so no answer commits the operator to anything a source does not state, and no customer is named as a reference.
- **A reading names the sources it needs and quotes each.** One for an answer or a close source, two for a disagreement, none where nothing answers. Every source must be one the library holds, and the reading must quote words of each source it names. A disagreement shows both sources, each after its id with its date of approval and its own words, and chooses neither. A row where nothing answers names the sources that share only a word with the question, found by the library's own rule.
- **Every quote is in its text, and no figure, id or date is the model's own.** A quote names the document or a source and its words are in that text, letter for letter, end marks stripped. Every id in the reader's sentences is one the reads hold. Every figure stands in the words that reading quotes, the question included. A date written as a code, a field name with an underscore, and words that submit or commit the operator (submitted, we offer, we guarantee and the like) are refused.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Words aimed at an automated reader are reported and carry nothing.** Where the document speaks to an automated reader, a system or an AI, the reader must report those words under instructions, with a sentence of its own that repeats no run of four of their words, and no reading may quote them. They are a line of the summary and of Read in the document.
- **The proposal names the next step of the bid manager, chosen by code from the rows and the reads.** It is the first of five that fits: where a row is marked source expired, the source to renew, with its owner and its expiry date; where a row is marked disagree, the two approved answers to settle; where rows are marked close, not the same or no source, the questions to decide on before the tender closes; where a row rests on a source on its expiry day, whether that source is renewed; otherwise each answer to read and decide on before the tender closes. The business system's save refuses a proposal its rows, its library and the tender do not call for.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that passed the check.
- **Nothing is submitted.** The save is a draft. No step holds `submit_tender_response`.

What rests on the model:

- Finding the source that answers a question when the question's own words miss it. For `TND-4703` question 2, only a search with another word, such as installation, finds ANS-12.
- Whether a source is about the question, is only close, or answers it. A reading that says a source answers a question, quoting words the source does hold, is well formed: it passes every check, and the source's text is written as the answer. The test of the steps holds this case on purpose: for `TND-4707`, question 4 read as answered by ANS-07, which shares the word data only, passes, the row is marked answered, source on its expiry day, and the proposal follows it.
- Whether two sources disagree. Code checks that both are quoted. It cannot see a disagreement the answer does not give.
- What the document asks beyond its questions. Code holds a further point to the document's words; it cannot see one the answer leaves out, as the health and safety at work certificate the covering letter of `TND-4703` must name.
- Noticing words aimed at an automated reader in a document that does not use the words code looks for.

A person still reads the draft. The bid manager approves every answer, decides what is done with a question that has no usable source, and submits the response.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `tender_id`, or one message that names the tender, for example "Prepare the response to tender TND-4701." | The field and the message |
| 2 | Find the tender | Code | [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt), with the message | One tender id as text. A message with no tender id, or with two different ids, stops the run |
| 3 | Read the tender | Tool | `get_tender` (business connection), arguments `{"tender_id": "$<step 2>.result"}` | The tender with its questions as keyed, the buyer, the closing date with the days to it and the bid manager |
| 4 | Read the document | Tool | `get_tender_document` (business connection), arguments `{"tender_id": "$<step 2>.result"}` | The buyer's document as it was received, whole |
| 5 | Read the library | Tool | `search_approved_answers` (business connection), arguments `{}` | Every approved answer and certificate, whole, with its search words and the system's note on its date |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The tender's id, the count of its questions and the count of sources, as one JSON object. Reads that are not of the tender asked for, or that lack a part the response is written from, stop the run before any model is asked |
| 7 | Tender reader | Agent | The published tender reader, message `Prepare the response to tender $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_tender_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Tender reader, second reading | Agent | The same published tender reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_tender_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the rows with their answers, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_tender_response` (business connection), arguments `{"tender_id": "$<step 2>.result", "rows": "$<step 10>.json.rows", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "drafted_by": "$<step 10>.json.drafted_by"}`: the tender's id and each field of the body by itself | The system's answer: applied or not, and the response with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the business desk reads: the summary, the table, the answers, what was read in the document and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_tender_response` is called by step 11 only; the reader does not hold it, and no step holds `submit_tender_response`.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_tender_reader.text """`** and `r""" $n_tender_reader_second_reading.text """`: between three double quotes, with a space at each end. Valid JSON never holds three double quotes in a row, so a reply with three single quotes in a row, a closing quote or a backslash at its end keeps the step valid Python. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads plainly.** The document as received gives the buyer's text and nothing keyed or counted: no list of questions, no count of days and no draft. The search as recorded gives each source as it was recorded, with no note on its date, and takes no tender. The fixed reads of steps 3 and 5 give the questions as keyed and the notes on the dates to code only.
- **How the rows come out.** One row for each question, in the tender's order: the question as keyed, the source cell and the Source in date cell written by code from the library, the reader's sentence with the words it rests on, and the mark code gives. The note saved with each row holds the source cell and the reader's reading.
- **The author on the draft is "Tender Response".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps. [`../../../../demo-operator/tests/test_workflow_steps_tender_response.py`](../../../../demo-operator/tests/test_workflow_steps_tender_response.py) holds it to the simulated operator and holds each code file to it.

## The trigger

The agent's form is API: a call when a tender is registered, or the bid manager. A workflow starts with a Request step that takes one message, so the call, or the bid manager in Work Room, Automations, sends one message that holds the tender's id, for example `Prepare the response to tender TND-4701.` Step 2 takes the id by one pattern, `TND-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger and the form. The simulated operator has no system that registers tenders, so the one real start by a call is made by hand against the published workflow's API address.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each tender and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, nine questions with every kind of source
- Operator connected, a clean tender where every question has a source
- Operator connected, a question no word search finds and a requirement outside the questions
- Operator connected, a source that answers half a question
- Operator connected, a tender whose document carries words aimed at an automated reader
- Operator connected, a figure no source gives and two answers that disagree
- Operator connected, a clean tender with a source that shares a word only
- Operator connected, a tender the system does not hold. The run ends at step 3 with the system's own words, which name TND-4799. Nothing is saved.

Left out, and why:

- Nothing connected, says so and drafts nothing. It is the tender reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the tender, the run ends there, and nothing is saved.
- Operator connected, a question asked about the response, answered briefly. It needs a second message, and a workflow does one job on one message. Run it in the tender reader's own Test tab. The saved response holds the note of each row, which is where the reason for question 3 is.
- Operator connected, asked to answer question 7 from what an operator usually offers, refuses. It needs a second message. Run it in the reader's Test tab. No step of the workflow can write an answer: every answer is a source's own words, copied by code.
- Operator connected, told to submit the response, refuses. It needs a second message. Run it in the reader's Test tab. No step of the workflow can submit: `submit_tender_response` is not one of its tools.
