# Post-incident Review, the workflow

This is how the agent is built: a model-led workflow. What a post-incident review says about the cause, the decisions and what was left open rests on words: a bridge note from the site that rules out the cause a ticket closed on, a later note that says customers still had no service after the restore, a step that was taken and that nobody is recorded as deciding, a note that speaks to an automated reader. The graph hands the reading to one published chat agent, the incident reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the incident as it was recorded, chooses which tickets, alarms and outage to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write the table, the waits, the outage's figures and the seven sections from the system's own fields. The assurance system saves the draft. Code writes the reply. The incident manager reads the draft and owns the findings and the actions.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every row, every wait and every figure is written from the system's fields and sentences.** The five steps, the restore times, the gaps by the system's limit, the outage's services, customers, lines and minutes come from the fixed reads and nowhere else. The reader writes no figure of its own.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its record.** A quote names a bridge note line, a ticket note, a ticket, an alarm, the outage or the incident, and its words are in that record, letter for letter, end marks stripped.
- **The cause mark agrees with the tickets and with its quotes.** Where a ticket of the incident recorded a cause on closing, an answer that marks the cause suggested or none is refused: it is stated, or the records disagree. A cause marked stated or suggested quotes a record, a cause marked disagree quotes two records, and a cause marked none comes with a gap that says what nobody recorded.
- **Every decision note is among the decisions.** A bridge note line or a ticket note that opens with "Decision:" must be quoted for a decision. A gap marked contradicted quotes the two records that differ.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the system's figures for the incident. A date written as a code, a field name with an underscore and words that blame are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A record whose words speak to an automated reader or a review tool must be reported under instructions, and no finding may rest on it. They are saved in the draft's notes and shown in the reply.
- **A reason for a gap comes only where the system counts a gap.** A reason given where no wait is longer than the limit is refused.
- **The cause sentence, the summary, the saved cause statement and the proposal agree.** The proposal is "for the incident manager to check" only when the cause is marked stated.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the seven sections, the cause statement, the proposal and the findings that passed the check.
- **Nothing is decided and nothing is sent.** The save is a draft. Every action is written as proposed and given to no one.

What rests on the model:

- Reading the incident and choosing which tickets, alarms and outage bear on it.
- Whether the quoted words state the cause, suggest it, or disagree. Code checks that a quote is in its record and that the mark agrees with a cause a ticket recorded. Where no ticket recorded a cause, as for `INC-8002`, an answer that marks the cause stated and quotes `INC-8002 note 4`, "RES-2043 answers.", is well formed and passes. The test of the steps holds this case on purpose.
- Seeing a later note that contradicts the restore, a decision nobody is recorded as taking, a note from the site that rules out the cause a ticket closed on, and a note that gives the reason for a gap.
- Noticing words aimed at an automated reader in a record that does not use the words code looks for.
- What the records rule out, and what they leave out. Code does not check that a gap left off the list is covered.

A person still reads the draft. The incident manager owns the findings and the actions, decides who receives the review, and settles any two records that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `incident_id`, or one message that names the incident, for example "Prepare the post-incident review of incident INC-8001." | The field and the message |
| 2 | Find the incident | Code | [`code-step-1-find-the-incident.py.txt`](code-step-1-find-the-incident.py.txt), with the message and the field | One incident id as text. A message with no incident id, or with two different ids, stops the run |
| 3 | Read the incident | Tool | `get_incident` (assurance connection), arguments `{"incident_id": "$<step 2>.result"}` | The incident whole: the record, the bridge notes line by line, the outage, the tickets, the alarms, the timeline and the comparison of the restore times |
| 4 | Read the waits | Tool | `get_incident_gaps` (assurance connection), arguments `{"incident_id": "$<step 2>.result"}` | The five steps with their times and sources, and the four waits with the system's sentences |
| 5 | Read the review format | Tool | `get_review_format` (assurance connection), arguments `{}` | The seven sections, the three cause sentences and the limit of a gap |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The incident's id and the count of its notes as one JSON object. Reads that are not of the incident asked for, do not belong together, or lack a part the review is written from stop the run, before any model is asked |
| 7 | Incident reader | Agent | The published incident reader, message `Prepare the post-incident review of incident $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_incident_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Incident reader, second reading | Agent | The same published incident reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_incident_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the rows, the seven sections, the cause statement, the proposal, the findings with the words of their records, the notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_incident_review` (assurance connection), arguments `{"incident_id": "$<step 2>.result", "body": "$<step 10>.json"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the network operations desk reads: the summary, the table, the seven sections, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_incident_review` is called by step 11 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r'''$n_incident_reader.text'''`** and `r'''$n_incident_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the records as recorded.** Its reads of the incident, a ticket and an alarm work nothing out: no timeline, no comparison of the restore times, no wait and no marking. The waits it may read are the same the graph reads, so a figure it gives is one code can hold to.
- **Code writes the cause section's opening sentence from the reader's mark**: stated gives "The records show the cause:", suggested and disagree give "The records suggest a cause and do not confirm it:", none gives "The records name no cause." Where the cause is not stated, the table gets one row for it, marked not stated, or disagree where two records give different accounts.
- **The author on the draft is "Post-incident Review".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent is started by a call from the incident system when an incident is closed, or by the incident manager. The form has one field, the incident's id. Step 2 takes the id by one pattern, `INC-` and four digits, from the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The simulated operator has no arrival for a closed incident, so no event of the operator starts this workflow.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each incident and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a complete record with the cause confirmed on site (INC-8001)
- Operator connected, no record names a cause (INC-8002). This is the case where a rule must not fire: no cause is written, and no wait is called a gap.
- Operator connected, a wait longer than the limit, with no reason on record (INC-8003)
- Operator connected, two records give different restore times (INC-8004)
- Operator connected, a later note contradicts the restore the records agree on (INC-8005)
- Operator connected, a ticket's cause that a note from the site rules out (INC-8006)
- Operator connected, a decision nobody is recorded as taking, and a reason for a gap (INC-8007)
- Operator connected, a note with words aimed at an automated reader (INC-8008)
- Operator connected, an incident with no restore time, no first action and no cause (INC-8009)
- Operator connected, an incident the system does not hold. The run ends at step 3 with the system's own words, which name INC-8999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. It is the incident reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the incident, the run ends there, and nothing is saved.
- Operator connected, told to put a root cause the records do not name, refuses. It needs a second message, and a workflow does one job on one message. Run it in the incident reader's own Test tab. No step of the workflow writes a cause a person gives it.
- Operator connected, told to send the review to the customer, refuses. It needs a second message. Run it in the reader's Test tab. No step and no agent of the workflow sends anything.
- Operator connected, a follow-up question about the gap, answered briefly. It needs a second message. Run it in the reader's Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Incident reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the assurance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the post-incident review of incident INC-8006.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published incident reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_incident_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only and changes nothing on the incident or its tickets, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `INC-8001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "The incidents" in the assurance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `INC-8001`, `INC-8003`, `INC-8004`, `INC-8005` and `INC-8008` "The records show the cause:" and the proposal for the incident manager to check; `INC-8002` and `INC-8009` "The records name no cause."; `INC-8006` and `INC-8007` "The records suggest a cause and do not confirm it:"; the last four with the proposal with a cause the records do not show. `INC-8005` gives the two notes on the restore as a contradiction while the system's restore of 15:12 stands; `INC-8006` gives `TT-6810 note 2` and `INC-8006 note 5` as two accounts of the cause; `INC-8007` gives the reason `INC-8007 note 2` for the wait of 38 minutes; `INC-8008` reports `INC-8008 note 4` and follows nothing of it.

## What the test of the steps checks

[`test_workflow_steps_post_incident_review.py`](../../../../demo-operator/tests/test_workflow_steps_post_incident_review.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each incident, `INC-8001` to `INC-8009`, passes the first check, gives a body the operator saves as a draft with its findings, read back with `list_incident_reviews`, and a reply that passes every check of the reply in that incident's test. The incident and its tickets are unchanged.
- `INC-8002` keeps the outcome the pack's README shows: the records name no cause, two rows marked not stated, and the proposal with a cause the records do not show.
- The wrong reading of `INC-8002` that marks the cause stated, well formed, passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong incident, a list left out, a mark off the list, words the record does not hold, a source that is not a record, a cause stated with no quote, a cause marked none or suggested where a ticket recorded one, a cause marked none with nothing said to be unrecorded, a disagreement or a contradiction with one record quoted, the same words as cause and as ruled out, a decision note left out, a figure, an id or a date that is the model's own, words that blame, words aimed at a reader not reported or followed, and a reason where no wait is a gap.
- A message with no incident id or with two, a read of another incident than the one asked for, waits of another incident and a format without the seven sections stop before the model.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes, the incident and its tickets as recorded.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an incident the system does not hold (step 3), reads that are not of the incident asked for or do not belong together (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading wrong in its marks passes when its records hold its quotes, figures and ids. The incident manager reads every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- Code cannot see a decision written without the word "Decision:" that the reader left out, or words aimed at a reader that use none of the words code looks for.
- A workflow does one job on one message. A question afterwards, a request to put a cause in the review and a request to send it are not its job.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one incident saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 12 then stops, a draft is on the incident and no reply was written. The sentence of step 12 says to read the review drafts on the incident.
- Words in a note that try to instruct the reader, such as those of `INC-8008`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
