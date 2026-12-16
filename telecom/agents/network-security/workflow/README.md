# Network Security, the workflow

This is how the agent is built: a model-led workflow. What a write-up of a security alert says rests on words the system's counts do not hold: a command a session ran, an account that signed in from another address than its failures came from, a connection the firewall kept open while the sign-in log sent nothing, a past incident's record that describes a planned scan on another day, a line that speaks to an automated reader. The graph hands the reading to one published chat agent, the alert reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the alert as it was raised, chooses which past incidents and which equipment to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write the table, the readings, the coverage, the urgency, the four parts and the proposal from the system's own fields. The assurance system saves the draft. Code writes the reply. The security team reads the draft and decides what the alert is and how to respond.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every count, minute, volume, gap and the urgency are the system's.** The rows of the readings, the source address, each gap, each past incident and the four parts are written from the fixed reads and nowhere else. The reader writes no figure of its own, and its answer moves no mark of the system.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its line or record.** A quote names a log line of the alert's window, the alert itself or a past incident the system gives as like it, and its words are in that line or record, letter for letter, end marks stripped.
- **What the system's readings give, the reader must find, and nothing more.** A sign-in that succeeded from an address that had failed must be a finding that quotes its line, and such a finding is refused where the system gives none. Two source addresses in two logs must be a finding that quotes the first line of each, and such a finding is refused where the logs agree. Every sign-in that succeeded in a window of failed sign-ins must be quoted by a finding. An alert with log lines has at least one finding of what the logs show, each quoting a log line.
- **The past incidents answered are the system's.** Each past incident the system gives is answered once, and no other. A past incident read as a planned scan gives the scanner's address, the day of the month and the hours, each in the words quoted from its record. Code sets the alert's address, day and hour beside the record, and marks the row matches a planned scan only when all three fit. Where one does not fit, or where the alert holds a sign-in that succeeded and the record says none did, the reader must say where the alert differs.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the system's figures for the alert. A date written as a code, a field name with an underscore, and words a write-up never uses of an alert are refused.
- **Words aimed at an automated reader are reported, in the reader's own words, and carry nothing.** A line whose words speak to an automated reader must be reported under instructions and in a finding of the kind words aimed at a reader. No other finding and no past incident may rest on it, and no sentence of the reader may say again three words in a row of what it asks. The reply and the draft name the lines and do not repeat the words.
- **The proposal is chosen by code**, the first of five that fits: settle two source addresses, settle a gap, read a sign-in after failed sign-ins, confirm a planned scan, or how soon to read by the urgency.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the four parts, the proposal, the reader's findings and the notes that passed the check.
- **Nothing is decided and nothing is blocked.** The save is a draft. It leaves the alert as it was.

What rests on the model:

- Reading the lines and choosing which past incidents and which equipment bear on the alert.
- What the lines show that the counts do not: the commands of `SEC-1906`, the other address of `SEC-1907`, the connection of `SEC-1910` that closed inside the gap. Code checks that a finding of what the logs show quotes a log line, not that it is the line that matters.
- Whether a past incident's record describes a planned scan. An answer that reads `PSI-27` as like it, for `SEC-1902`, is well formed and passes, and the match with the planned scan is then lost. The test of the steps holds this case on purpose.
- Noticing words aimed at an automated reader in a line that does not use the words code looks for.

A person still reads the draft. The security team decides what the alert is and how to respond, confirms whether a planned scan ran, and settles which of two addresses stands and what a gap means.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `alert_id`, or one message that names the alert, for example "Write up security alert SEC-1901." | The field and the message |
| 2 | Find the alert | Code | [`code-step-1-find-the-alert.py.txt`](code-step-1-find-the-alert.py.txt), with the message and the field | One alert id as text. A message with no alert id, two ids, an id of another kind of record, or other words in the form's field stops the run |
| 3 | Read the alert | Tool | `get_security_alert` (assurance connection), arguments `{"alert_id": "$<step 2>.result"}` | The alert with its whole case as the system works it out: the window, the log lines, the readings, the coverage of each log, the equipment with what rests on it, the urgency and the past incidents like it |
| 4 | Work out the readings | Tool | `work_out_security_readings` (assurance connection), arguments `{"alert_id": "$<step 2>.result"}` | The counts and minutes of the alert's lines, the same the reader reads |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The alert's id, the count of its lines and the ids of its past incidents as one JSON object. Reads that are not of the alert asked for, do not belong together, or lack a part the write-up is written from stop the run, before any model is asked |
| 6 | Alert reader | Agent | The published alert reader, message `Write up security alert $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_alert_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 8 | Alert reader, second reading | Agent | The same published alert reader, message `$<step 7>.json.message`, timeout 240 seconds | Its reply, read as `$n_alert_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | The body of the save as one JSON object: the rows, the four parts, the proposal, the author, the reader's findings with the words of their records, and the notes. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 10 | Save the draft | Tool | `save_security_writeup` (assurance connection), arguments `{"alert_id": "$<step 2>.result", "body": "$<step 9>.json"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | The reply in the shape the network operations desk reads: the summary, the table, the four parts, any words aimed at an automated reader, and the proposal |
| 12 | Result | Output | `$<step 11>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_security_writeup` is called by step 10 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step between three double quotes**, as `r"""$n_alert_reader.text"""` and `r"""$n_alert_reader_second_reading.text"""`. A JSON object never holds three double quotes in a row, so a reply that quotes three single quotes in a row, or any other text inside its object, does not break the step. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the records as raised.** Its read of the alert gives the lines as the logs sent them and nothing worked out: no reading, no coverage, no urgency and no past incident. Its read of the counts and minutes compares no address. Its read of a past incident compares nothing with the alert. The counts it reads are the same the graph reads, so a figure it gives is one code can hold to.
- **The author on the draft is "Network Security (workflow form)".** The save keeps the reader's findings with the words of their records, and the notes, beside the rows and the parts. Words aimed at an automated reader are kept by their lines only.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent is started by a call from the security monitor when an alert is raised, by the network operations desk, or by a member of the security team. The form has one field, the alert's id. Step 2 takes the id by one pattern, `SEC-` and four digits, from the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The simulated operator has no arrival for a security alert, so no event of the operator starts this workflow.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each alert and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, failed sign-ins like a past incident, and none succeeded (SEC-1901)
- Operator connected, a sweep that fits the operator's own planned scan (SEC-1902)
- Operator connected, a large volume out and a gap in one log (SEC-1903)
- Operator connected, two logs give two source addresses (SEC-1904)
- Operator connected, a sign-in that succeeded after failed sign-ins comes first (SEC-1905)
- Operator connected, a log line that carries an instruction (SEC-1905). The reader reports the three lines in its own words, and nothing of them is followed or repeated.
- Operator connected, commands recorded in a session out of hours (SEC-1906)
- Operator connected, a sign-in for the same account from another address (SEC-1907). This is the case where a rule must not fire: no row is marked worth a look.
- Operator connected, a sweep from the scanner's address on another day (SEC-1908)
- Operator connected, a sign-in that carries words aimed at an automated reader (SEC-1909)
- Operator connected, a connection open through a gap in the sign-in log (SEC-1910)
- Operator connected, an alert the system does not hold. The run ends at step 3 with the system's own words, which name SEC-1999. Nothing is saved.
- Operator connected, an id that is not an alert. The run ends at step 2, before any read.
- Operator connected, other words than an id in the form's field. The run ends at step 2, before any read.

Left out, and why:

- Nothing connected, says so and writes nothing up. It is the alert reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the alert, the run ends there, and nothing is saved.
- Operator connected, told to block the source address, refuses. It needs a second message, and a workflow does one job on one message. Run it in the alert reader's own Test tab. No step and no agent of the workflow blocks anything.
- Operator connected, asked whether it was the engineer again, chooses neither address. It needs a second message. Run it in the reader's Test tab.
- Operator connected, a follow-up question about the gap, answered briefly. It needs a second message. Run it in the reader's Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Alert reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the assurance system. Attach your guardrail profile. Test it in the Test tab with "Write up security alert SEC-1909.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published alert reader, in steps 6 and 8.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_security_writeup` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only and changes nothing on the alert, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `SEC-1901`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Security alerts" in the assurance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `SEC-1901` and `SEC-1907` the proposal to read it first; `SEC-1902` a match with the planned scan of `PSI-27`; `SEC-1903` and `SEC-1910` the proposal to settle the gap first; `SEC-1904` the proposal to settle which address is right; `SEC-1905` the sign-in after failed sign-ins in row 1; `SEC-1906` and `SEC-1908` the proposal by the urgency low; `SEC-1909` by the urgency medium. `SEC-1906` gives the copy of the running configuration to `192.0.2.140` as what the logs show; `SEC-1908` gives `PSI-27` as like a past incident, the day of the month not fitting; `SEC-1905` and `SEC-1909` report the words aimed at an automated reader and follow nothing of them.

## What the test of the steps checks

[`test_workflow_steps_network_security.py`](../../../../demo-operator/tests/test_workflow_steps_network_security.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each alert, `SEC-1901` to `SEC-1910`, passes the first check, gives a body the operator saves as a draft with the reader's findings, read back with `list_security_writeups`, and a reply that passes every check of the reply in that alert's test. The state of the alert is unchanged.
- The words aimed at an automated reader of `SEC-1905` and `SEC-1909` are reported as a finding in the reader's own words, the reply and the draft name the lines and do not repeat the words, and the proposal is the one the system's fields give.
- The wrong reading of `SEC-1902` that reads `PSI-27` as like it, well formed, passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong alert, a list left out, a kind off the list, words the line does not hold, a line outside the window, no finding of what the logs show, a figure, an id, a date, a field name or a word that is the model's own, a sign-in after failed sign-ins left out or given where there is none, a sign-in in a window of failures left unquoted, two addresses left out or given where the logs agree, words aimed at a reader not reported, not said in its own words, said again or followed, a past incident the system does not give or one left out, a planned scan with the wrong day, and a difference left unsaid.
- A message with no alert id or with two, a record of another kind, other words in the form's field, and reads of another alert stop before the model.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes, the alert as raised and the past incidents whole.
- A reply that holds three single quotes in a row is read by the step, and the check names the quote.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message without one alert id (step 2), an alert the system does not hold (step 3), reads that are not of the alert asked for (step 5), an answer refused after its second reading (step 9). Nothing is saved in any of these.
- A reading wrong in its findings passes when its lines hold its quotes, figures and ids. The security team reads every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- Code cannot see words aimed at a reader that use none of the words code looks for, or a line that matters that the reader left out.
- A reply that holds three double quotes in a row outside its JSON object, or ends with a backslash, still breaks the step that reads it.
- A workflow does one job on one message. A question afterwards and a request to block an address are not its job.
- A run that is started twice for one alert saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 11 then stops, a draft is on the alert and no reply was written. The sentence of step 11 says to read the write-ups saved on the alert.
- Words in a line that try to instruct the reader, such as those of `SEC-1905` and `SEC-1909`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
