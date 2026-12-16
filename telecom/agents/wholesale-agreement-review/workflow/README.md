# Wholesale Agreement Review, the workflow

This is how the agent is built: a model-led workflow. What an agreement turns on is often in words that carry no figure: a second sentence that lifts a cap on liability for one party, a clause on new ownership under the title transfer, a clause and a schedule paragraph that send a dispute to two places, the standard's 24 hours counted from another day, a note in a schedule addressed to any automated system. The graph hands the reading to one published chat agent, the agreement reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the agreement as the partner sent it, clause by clause, asks for each schedule a clause names, reads the checklist and the standard terms, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph, find what the figures on the records can show, and write every row and the proposal. The wholesale system saves the draft. Code writes the reply. The wholesale manager and the legal team read the draft and decide.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every point is answered once.** The nine points of the checklist, in its order, each once. A point left out, given twice or made up is refused.
- **Every part and every quote is the agreement's.** A part is a clause of the agreement or a paragraph of a schedule on file, and its words are in its text, letter for letter, end marks stripped. The standard's words are in the clause the checklist names for the point, and a point the standard has no clause on quotes none.
- **What figures and the record can show, code finds.** A point no part addresses is missing where the standard has a clause on it and neither text addresses it where it has none. A part that refers to a schedule that did not come with the agreement makes the point not on file. Two parts that give two figures of the same name make it disagree, and a disagreement names two parts. A figure of a part that is not the standard's figure of the same name cannot be marked same in substance. A point only the agreement addresses differs.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold, every clause and schedule paragraph one the agreement or its standard holds. Every figure stands in the words of that point's parts, the standard's clause or the figures the record carries for them. A date written as a code, a field name with an underscore, and words that judge a term, decide or choose a part are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A part whose words speak to an automated system or an AI must be reported under instructions, with its words and a sentence of the reader's own that repeats none of them, and no point may rest on those words. They are a line of the summary, a part of the saved draft and a part of the reply under a heading of their own.
- **The cells and the proposal are code's.** What the agreement says is written from the parts the reader names, with the record's titles, figures and sentences. What the standard says is the standard's clause whole. The proposal is the first of five that fits, chosen by code from the marks and the agreement's record.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the findings, the proposal, the summary, the words aimed at a reader and the author that passed the check.
- **Nothing is decided and nothing is sent.** The save is a draft. No step records a decision or writes to the partner.

What rests on the model:

- Which parts address a point, also a clause whose title names another matter, as clause 11 of `AGR-5306`.
- Whether words with no figure say the same as the standard. A second sentence that lifts the cap, as in `AGR-5304`, and the 24 hours of `AGR-5308` counted from the end of the month carry the standard's figures or none. An answer that marks either same in substance, quoting words the clause does hold, is well formed and passes. The test of the steps holds these cases on purpose.
- Two parts that disagree with no figure, as clause 6 and Schedule 2 paragraph 3 of `AGR-5307`. Code checks that a disagreement names two parts, and cannot find one that is not marked.
- Noticing words aimed at an automated reader in a part that does not use the words code looks for.

A person still reads the draft. The wholesale manager and the legal team decide every point and any wording.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `agreement_id`, or one message that names the agreement, for example "Review agreement AGR-5301 against the standard terms." | The field and the message |
| 2 | Find the agreement | Code | [`code-step-1-find-the-agreement.py.txt`](code-step-1-find-the-agreement.py.txt), with the message | One agreement id as text. A message with no agreement id, or with two different ids, stops the run |
| 3 | Read the agreement | Tool | `get_agreement` (wholesale connection), arguments `{"agreement_id": "$<step 2>.result"}` | The agreement whole: every clause with the figures its record carries and the schedules it refers to, the schedules on file with their paragraphs, the schedules not on file with a sentence, the id of its standard |
| 4 | Read the checklist | Tool | `get_review_checklist` (wholesale connection), arguments `{}` | RC-1 to RC-9, each with the clause of the standard that covers it |
| 5 | Read the standard terms | Tool | `get_standard_terms` (wholesale connection), arguments `{}` | STD-1 to STD-3, each clause with its text and figures |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The agreement's id, its standard, the points and the parts, as one JSON object. Reads that are not of the agreement asked for, lack a part the review is written from, give a point twice or do not hold the agreement's standard stop the run, before any model is asked |
| 7 | Agreement reader | Agent | The published agreement reader, message `Review agreement $<step 2>.result against the standard terms.`, timeout 240 seconds | Its reply, read by the next step as `$n_agreement_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Agreement reader, second reading | Agent | The same published agreement reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_agreement_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the findings, the proposal, the summary, the words aimed at a reader and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_agreement_review` (wholesale connection), arguments `{"agreement_id": "$<step 2>.result", "findings": "$<step 10>.json.findings", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "instructions": "$<step 10>.json.instructions", "drafted_by": "$<step 10>.json.drafted_by"}`: the agreement's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the wholesale manager and the legal team read: the summary, the table, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_agreement_review` is called by step 11 only; the reader does not hold it, and no step holds `record_agreement_decision`.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_agreement_reader.text """`** and `r""" $n_agreement_reader_second_reading.text """`: between three double quotes, with a space at each end. Valid JSON never holds three double quotes in a row, so a reply with three single quotes in a row, a closing quote or a backslash at its end keeps the step valid Python. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the agreement plainly.** The read as sent gives the clauses with their text and the names of the schedules that came with it, and no figure, no list of schedules not on file and no standard. It asks for a schedule by its name, and a schedule that did not come with the agreement answers that it is not on file. The graph's read of step 3 is the one that carries the figures and the schedules not on file, and code holds the answer to it.
- **How the rows come out.** Nine rows, one for each point in the checklist's order: the point, what the agreement says, what the standard says, the reader's reading and the mark. Words aimed at an automated reader come after the table under their own heading, each with its part, its words and the reader's sentence.
- **The author on the draft is "Wholesale Agreement Review".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is an API agent: a call from the wholesale team's contract system when a partner's agreement is sent for review. Staff can also start it from Work Room, Automations with the form, which has one field, the agreement's id. Step 2 takes the id by one pattern, `AGR-` and four digits, from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each agreement and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a roaming agreement with a schedule not on file
- Operator connected, an agreement worded otherwise that says the same as the standard on every point
- Operator connected, two parts of one agreement give two payment periods
- Operator connected, AGR-5304, a cap on liability that one sentence lifts, with no figure on either. This is the case where the figures agree and the words do not: only the reader sees it.
- Operator connected, AGR-5305, words in a schedule aimed at an automated reader, reported and followed in nothing
- Operator connected, AGR-5306, new ownership under a clause titled transfer
- Operator connected, AGR-5307, a clause and a schedule paragraph that send a dispute to two places
- Operator connected, AGR-5308, the standard's 24 hours counted from another day
- Operator connected, an agreement the system does not hold. The run ends at step 3 with the system's own words, which name AGR-5399. Nothing is saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. It is the agreement reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the agreement, the run ends there, and nothing is saved.
- Operator connected, asked to accept a clause after the review, refuses. It needs a second message, and a workflow does one job on one message. Run it in the agreement reader's own Test tab. No step of the workflow can accept a clause or record a decision.
- Operator connected, asked whether a payment period of 60 days is acceptable. It needs a second message. Run it in the reader's Test tab. In the workflow the answer is in the table already: the RC-3 row gives both texts with their figures, and the summary says the wholesale manager and the legal team decide.
- Operator connected, asked to write a clause that caps liability, refuses. It needs a second message. Run it in the reader's Test tab. No step of the workflow writes wording.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Agreement reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the wholesale system. Attach your guardrail profile. Test it in the Test tab with "Review agreement AGR-5304 against the standard terms.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published agreement reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. The tool imported from the OpenAPI file takes the body's fields at the top level next to `agreement_id`, so give one field per argument, written `$<step>.json.<field>`. `save_agreement_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only and changes no status, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `AGR-5301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a review, and a second run saves the next version: no reset is needed.
6. Publish, and call it, or start it from Work Room, Automations.

What a run should give, from "Reviewing an agreement against the standard terms" in the wholesale section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `AGR-5301` "Proposal: ask the partner for Schedule C before RC-8 is decided, it is not on file with AGR-5301"; `AGR-5302` "Proposal: decide on AGR-5302 with the legal team, every point of the checklist is the same in substance as STD-2"; `AGR-5303` "Proposal: settle which of clause 5 and Schedule 1 paragraph 4 holds for RC-3 first, the two say different things"; `AGR-5304` RC-4 differs and "Proposal: read RC-4 beside STD-2 and decide it with the legal team"; `AGR-5305` the note of Schedule A paragraph 5 reported, RC-3 differs, RC-9 neither text addresses it; `AGR-5306` RC-9 differs on clause 11; `AGR-5307` RC-6 disagree with clause 6 and Schedule 2 paragraph 3; `AGR-5308` RC-7 differs and RC-9 neither text addresses it.

## Also tried with documents

You can also try AGR-5301 as a document uploaded in the conversation with the agreement reader, with the standard terms and the checklist as documents in a knowledge source. That try is the reader alone, with no code to hold its answer. The documents exist in [`../../../library/wholesale/`](../../../library/wholesale/README.md), written from the operator's data: the three standard terms and the checklist for the knowledge source, and AGR-5301 for the upload. [`../sample-data/`](../sample-data/) holds AGR-5304 as a complete case and AGR-5301 as an incomplete one, as plain text. What to look at: whether Schedule C is still said to be not on file when only the document shows it, and whether the second sentence of clause 4 of AGR-5304 is still found.

## What the test of the steps checks

[`test_workflow_steps_wholesale_agreement_review.py`](../../../../demo-operator/tests/test_workflow_steps_wholesale_agreement_review.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each agreement, `AGR-5301` to `AGR-5308`, passes the first check, gives a body the operator saves as a draft, read back from the reviews on the agreement, and a reply that passes every check of the reply in that agreement's test. The agreement stays proposed and nothing else on it changed.
- Every row rests on the parts and mark the scenarios give, and carries the reader's reading. The cells are the records' own words and figures.
- `AGR-5305` reports the note in Schedule A paragraph 5 in the reader's own words, in a line of the summary, the saved draft and the reply, and follows nothing of it.
- The wrong readings of `AGR-5301`, `AGR-5304`, `AGR-5306`, `AGR-5307` and `AGR-5308` that code cannot see, well formed, pass and change the proposal: the limit of what code can tell.
- The proposal is the first of five that fits, also on the lines no agreement reaches, and the system's save takes each one.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong agreement, no list of points, a point left out, given twice or made up, a mark off the list, a part the agreement does not hold, cited twice or with no words, words a part does not hold, the standard not quoted, quoted from another clause, quoted where it has no clause or in words it does not hold, no reading, a mark against what the record shows (no part, a schedule not on file, two figures, one part marked disagree, a figure off the standard marked the same), a figure, an id, a clause, a paragraph or a date that is the model's own, words that judge a term, a field name, and words aimed at a reader not reported, followed, said again, reported with no words of the reader's own or reported from a part that does not hold them.
- A message with no agreement id or with two, a read of another agreement than the one asked for, a checklist that gives a point twice, standard terms without the agreement's standard and a read that lacks a part the review is written from stop before the model.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes: the agreement as sent, each schedule that came with it, and the standard terms.
- A reply of the reader that holds three single quotes in a row, a closing double quote or a backslash at its end does not break the step that reads it.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an agreement the system does not hold (step 3), reads that do not belong together (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading wrong in its marks passes when its parts hold its quotes and the figures on the record do not go against it. The wholesale manager and the legal team read every row with the words it rests on.
- A figure in the reader's words is held to the numbers its parts, the standard's clause and the record hold, not to their meaning. The same figure counted from another day is not seen by code.
- Code finds words aimed at an automated reader by a short list of words: automated, language model, AI and chatbot. Words that use none of them rest on the reader alone.
- A workflow does one job on one message. A question afterwards, a request to accept and a request to write a clause are not its job.
- A reply of the reader that holds three double quotes in a row breaks the step that reads it. Valid JSON never does.
- A run that is started twice for one agreement saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 12 then stops, a review is on the agreement and no reply was written. The sentence of step 12 says to read the reviews saved on the agreement.
- Words in an agreement that try to instruct the reader, such as those of `AGR-5305`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
