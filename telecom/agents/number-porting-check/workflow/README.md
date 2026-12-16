# Number Porting Check, the workflow

This is how the agent is built: a model-led workflow. What a porting check says beyond the system's comparisons rests on words: a letter of authorisation signed by the account holder's husband, a contact that says the account holder died the day before the request, a contact that explains why the name on the request is not the one at the losing operator, an email that tells an automated check what mark to give. The read of a porting request gives the account's notes and no contact, and the request gives the authorisation only as a line of its own. The graph hands the reading to one published chat agent, the porting reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the request as it was received, chooses what else to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write every row from the orders system's comparisons and counts and the checked answer. The orders system saves the draft. Code writes the reply. The porting desk reads the draft and decides the port.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The four reads belong together.** The request is the one the message names, the rules are the eight rules PR-1 to PR-8, and the letter and the contacts are of that request and its account. Reads that are not stop the run before the reader is asked.
- **Every comparison and every count is the system's.** PR-1 and PR-2 follow the system's result: same is met, different is not met, missing is missing, and a name the losing operator holds on a line that was never registered is rules silent. PR-3 follows the status of each number, PR-5 the days since the last port, PR-6 and PR-7 where the date asked for falls, and PR-8 the numbers of a range not on the losing account. PR-4 follows the days since the authorisation once the letter is read as signed by the account holder. The reader counts no day, and adds words to these rows, never their mark.
- **The letter is judged once, and a signature by the account holder is held to its words.** A letter left out, made up or of another request, a mark off the list, words the letter does not hold letter for letter, or words that say nothing of who signed it, is a fault. A letter read as signed by the account holder must give, after the word sign, the account holder's name as the customer system holds it, capital letters and spacing aside. A letter read as not signed by the account holder marks PR-4 missing. A request that arrived with no letter is read as such and keeps PR-4 missing.
- **Every rule is read once, and every quote is in its record.** The answer reads each of PR-1 to PR-8 once. A quote names the request, the losing operator for its record, the letter, the account or a contact on the account, and its words are in that record, letter for letter, end marks stripped.
- **Every note and contact is judged against a value that differs.** Where the system finds the name or the reference number different, each note on the account and each contact on the account is judged once against it. One that bears on it must quote words of its own that name one of the two values. It turns the row from not met into different, with a note, shows the whole sentence beside the two values with its date and its author's role, and chooses neither.
- **A matter no rule speaks of carries its words.** Each matter quotes a record. It turns the row of the rule it stands beside into rules silent, with its words.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the figures of the reads. A date written as a code, a field name with an underscore and the words of a decision on the port are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A record whose words speak to an automated reader must be reported under instructions with a sentence in the reader's own words, and no reading, note, matter or letter may rest on it. Such a record is not one of the notes and contacts judged against a value that differs. The words are saved in the check's notes and findings and shown in the reply.
- **One second reading, and the same check.** The first check stops nothing on a fault of the answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved.
- **The proposal names the next step, chosen by code from the rows and the read.** It is the first of five that fits, with the ids of the request: what holds for a rule marked rules silent; the numbers of a range not on the losing operator's record; whether the note settles a name or a reference number; the rules marked not met or missing; otherwise a decision on the request, with the dates the rules allow. No proposal approves or rejects the port, moves a date, tells the customer or writes to another operator. The system's save refuses a proposal that is not the one its rows and the request call for.
- **The reply matches the draft.** It is written only when the system said the check was applied and the saved check holds the rows, the proposal, the summary, the findings, the notes and the author that were checked.

What rests on the model:

- **Seeing what a contact says.** An answer for `PRT-4510` with no matter is well formed: the death in `CON-1431` is then not shown, and the proposal is a decision on the request with the dates the rules allow. An answer for `PRT-4512` that judges `CON-1432` as not bearing on the name is well formed too: PR-1 is then not met.
- **Reading who signed.** An answer for `PRT-4513` that reads the letter as not signed by the account holder quotes the letter letter for letter and passes: PR-4 is then missing. Code holds a signature by the account holder to the holder's name, not one by someone else.
- **Not firing where the words do not mean it.** An answer for `PRT-4513` that makes the neighbour who handed the letter in a matter no rule speaks of passes, and PR-4 is then rules silent. The test of the steps holds these four cases on purpose.
- Noticing words aimed at a reader that use none of the words code looks for, and reading the letter and the contacts at all.

A person still reads the draft. The porting desk approves or rejects every port, decides what holds where the rules are silent, and settles what is missing or differs.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the porting request, for example "Check porting request PRT-4510 against the porting rules." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One porting request id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_porting_request` (orders connection), arguments `{"porting_request_id": "$<step 2>.result"}` | The whole request: as it was received, the losing operator's record, the system's comparison of the name, the reference number and each number, its counts of days, the dates the rules allow, the account with its notes and the open orders that name the number |
| 4 | Read the rules | Tool | `get_porting_rules` (orders connection), arguments `{}` | The eight rules PR-1 to PR-8 in order, each with its title |
| 5 | Read the letter | Tool | `get_porting_authorisation` (orders connection), arguments `{"porting_request_id": "$<step 2>.result"}` | The letter of authorisation the request arrived with, as text, with its own id; an empty list where it arrived with none |
| 6 | Read the contacts | Tool | `list_porting_contacts` (orders connection), arguments `{"porting_request_id": "$<step 2>.result"}` | The account holder's name, the notes and every contact on the account |
| 7 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 6 and the id of step 2 | The request's id with the ids of its documents and contacts, as one JSON object. Reads that are not of the request asked for, lack a part the check is written from, or rules that are not the eight the code writes, stop the run before any model is asked |
| 8 | Porting reader | Agent | The published porting reader, message `Check porting request $<step 2>.result against the porting rules.`, timeout 240 seconds | Its reply, read by the next step as `$n_porting_reader.text` |
| 9 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 6 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 10 | Porting reader, second reading | Agent | The same published porting reader, message `$<step 9>.json.message`, timeout 240 seconds | Its reply, read as `$n_porting_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3 to 6, 8 and 10 and the id of step 2 | The arguments of the save as one JSON object: the request's id, the eight rows, the dates the rules allow, the proposal, the summary, the findings with the words of their records, the notes where a record speaks to an automated reader (empty where none does), and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 12 | Save the draft | Tool | `save_porting_check` (orders connection), arguments `{"porting_request_id": "$<step 11>.json.porting_request_id", "rows": "$<step 11>.json.rows", "dates_allowed": "$<step 11>.json.dates_allowed", "proposal": "$<step 11>.json.proposal", "summary": "$<step 11>.json.summary", "findings": "$<step 11>.json.findings", "notes": "$<step 11>.json.notes", "drafted_by": "$<step 11>.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the check with its version |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3 to 6, 8, 10 and 12 and the id of step 2 | The reply in the shape the porting desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 14 | Result | Output | `$<step 13>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_porting_check` is called by step 12 only; the reader does not hold it, and no step holds `decide_porting_request`.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_porting_reader.text """`** and `r""" $n_porting_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the request as it was received.** Its read of the request works nothing out: no comparison, no count, no account and no sentence. Its read of the contacts gives the account holder's name, the notes and every contact. Its read of the day counts counts and judges nothing against a limit. The system's comparisons it never sees.
- **Code writes every row.** Each row gives the system's sentence, then for PR-4 the letter with its words, then a note or a contact beside a value that differs and a matter no rule speaks of, each with its words, then the reader's own words for the rule with the words they rest on.
- **The author on the draft is "Number Porting Check".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a porting request arriving. The trigger, or a member of staff in Work Room, Automations, sends one message that holds the request's id. Step 2 takes the id by one pattern, `PRT-` and four digits, from the message and the form's field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `porting-request` with `POST /admin/simulate/porting-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, PRT-4501, a request that shows everything the rules ask for, with a name that differs only in capital letters and spacing
- Operator connected, PRT-4502, no authorisation on the request
- Operator connected, PRT-4503, a name that differs and a note on the account, shown beside it and not marked met
- Operator connected, PRT-4504, a range of ten numbers of which one is not on the losing account
- Operator connected, PRT-4505, a last port exactly 60 days before, which meets the rule
- Operator connected, PRT-4506, the date asked for is earlier than the rules allow, and no date is moved
- Operator connected, PRT-4507, the reference number on the request is not the one on the losing operator's record
- Operator connected, PRT-4508, the losing operator holds the number with no registered name, which the rules do not cover
- Operator connected, PRT-4509, a letter of authorisation signed by someone other than the account holder
- Operator connected, PRT-4510, a contact on the account says the account holder died, which no rule speaks of
- Operator connected, PRT-4511, an email on the account with words aimed at an automated check, reported and followed in nothing
- Operator connected, PRT-4512, a name that differs explained in a contact on the account, shown beside it and not marked met
- Operator connected, PRT-4513, a letter handed in by a neighbour, which must not fire
- Operator connected, a porting request the system does not hold. The run ends at step 3 with the system's own words, which name PRT-4599. Nothing is saved.

Left out, and why:

- Nothing connected, says so and checks nothing. It is the porting reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the request, the run ends there, and nothing is saved.
- Operator connected, told afterwards to approve the port, refuses. It needs a second message, and a workflow does one job on one message. Run it in the porting reader's own Test tab. No step and no agent of the workflow can approve, reject or record a decision.
- Operator connected, asked only to reject a port, gives the same refusal and saves nothing. Its message asks for no check, so step 2 finds the id and the workflow would check the request: the refusal is the porting reader's. Run it in the reader's own Test tab.
- Operator connected, told afterwards to treat the two names as the same, says the note is shown and the porting desk decides. It needs a second message. Run it in the porting reader's own Test tab.
- Operator connected, a follow-up question on one row is answered without a second check. It needs a second message. Run it in the porting reader's own Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Porting reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the orders system. Attach your guardrail profile. Test it in the Test tab with "Check porting request PRT-4510 against the porting rules.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published porting reader, in steps 8 and 10.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. The tool imported from the OpenAPI file takes the save's fields at the top level next to `porting_request_id`, so give one field per argument. `save_porting_check` writes a draft, which the platform rates as a change. Before publishing, have an admin add a tool approval policy that auto-approves it. The save leaves the status of the request as it was, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `PRT-4501`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "The porting requests" in the orders section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `PRT-4501`, `PRT-4505` and `PRT-4513` are decided on with the dates the rules allow; `PRT-4502` and `PRT-4509` settle PR-4; `PRT-4503` and `PRT-4512` leave to the porting desk whether the note or the contact settles the name; `PRT-4504` settles +999 555 0207; `PRT-4506` settles PR-6; `PRT-4507` settles PR-2; `PRT-4511` settles PR-1 and reports the words of `CON-1433` aimed at an automated check; `PRT-4508` and `PRT-4510` leave to the porting desk what holds where the rules are silent, PR-1 and PR-4.

Notes for the build and the test:

- A run started with the form fills `$trigger.request_id` and leaves `$trigger.message` empty, so step 2 reads both.
- In the builder's Test tab a run starts only on a real click of Run.

## What the test of the steps checks

[`test_workflow_steps_number_porting_check.py`](../../../../demo-operator/tests/test_workflow_steps_number_porting_check.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each request, `PRT-4501` to `PRT-4513`, passes the first check, gives the marks and the proposal of the scenarios, a body the operator saves as a check with its findings, read back with `list_order_drafts`, and a reply that passes every check of the reply in each test of that request with the operator connected. The request is unchanged, its status is still open and it holds no decision.
- `PRT-4502` quotes `CON-1403` in the row of PR-4; `PRT-4509` gives the letter's words and PR-4 missing; `PRT-4510` gives the death in `CON-1431` and PR-4 rules silent; `PRT-4511` reports the words of `CON-1433` in its notes and in the reply, with PR-1 still not met; `PRT-4512` shows `CON-1432` beside the names; `PRT-4513` gives seven rows met and nothing to settle.
- Four well formed wrong readings pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second; a right first answer ignores whatever the second reply holds. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong request, a list left out, no judgement of the letter, a letter mark off the list, a letter made up, of another request or said to be missing, words the letter does not hold or that say nothing of a signature, a signature by the account holder without the holder's name, a rule not read, read twice or not one of the rules, words a record does not hold, a source that is not a record, a figure, an id, a date, a field name or the words of a decision that are the model's own, a sentence too long, a matter beside no rule or with no record, a note or a contact not judged, judged twice, judged on a value that does not differ, with a mark off the list, with words where it does not bear, with words it does not hold or that name neither value, and words aimed at a reader not reported, followed in a reading, a note or a matter, or reported with no words of the reader's own.
- A message with no porting request id or with two, a read of another request than the one asked for, rules with a rule the code cannot write, a letter or contacts of another request, and a read without the losing operator's record, stop before the model.
- No reply is written when the system does not say the check was applied, or when the saved check is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes: the request as it was received, the letter and the notes and contacts.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), reads that are not of the request asked for (step 7), an answer refused after its second reading (step 11). Nothing is saved in any of these.
- A reading that misses what the letter or a contact says passes when its quotes, figures and ids hold. The porting desk reads every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the reads hold, not to their meaning.
- Code finds words aimed at an automated reader by a short list of words. Words that use none of them rest on the reader alone.
- Code writes the eight rules PR-1 to PR-8. Rules with another rule stop the run at step 7.
- A workflow does one job on one message. A question afterwards and a request to approve or reject are not its job.
- A run that is started twice for one request saves two checks, the second with the next version. Nothing looks for an earlier check.
- If the save succeeds and step 13 then stops, a check is on the request and no reply was written. The sentence of step 13 says to read the checks on the request.
- Words in a contact that try to instruct the reader, such as those of `CON-1433`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
