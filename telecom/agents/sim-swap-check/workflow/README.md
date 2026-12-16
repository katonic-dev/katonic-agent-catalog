# SIM Swap Check, the workflow

This is how the agent is built: a model-led workflow. What a SIM swap check says beyond the system's comparisons rests on words: a loss report whose reference is not the one on the request, a letter that speaks to an automated check, a call in a contact's note that asked for the same line to be moved, a letter that says the SIM was not lost, a power of attorney whose own words say it has ended. The graph hands the reading to one published chat agent, the SIM swap reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the request as it was received, chooses what else to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write every row from the fraud system's comparisons and counts and the checked answer. The fraud system saves the draft. Code writes the reply. A member of staff reads the draft and decides the swap.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The look-up is asked about the right line, the right hours and the right request.** Code takes the phone number from the request and the hours from the limit of ID-5, and the look-up is sent the request's id. A look-up for another request, or with other hours, stops the run before the reader is asked.
- **Every comparison and every count is the system's.** ID-3 and the number of ID-2 follow the system's result: same is present, different is disagree, not given or not held is missing. ID-5 follows the look-up: within the hours is inside the limit, not within is present, cannot be told is missing. A change exactly 24 hours before the request stands as the look-up's sentence says. ID-6 has one row, marked worth a look, for each change the system says is inside the 14 days, and one row marked present where none is. The reader counts no hour and no day, and adds words to these rows, never their mark.
- **Every document is judged once, and the reason once.** A document missing, given twice or made up, a mark outside the list, words that the document or the request does not hold letter for letter, words that say nothing of a photograph, of an appointment or of a lost or stolen SIM, or a name, a date of birth or a number that the document's text does not hold, is a fault. A photo identity document that shows other details than the request is a further finding marked disagree, compared by code.
- **A reason that says lost or stolen is read as one.** Where the reason's own words hold "lost", "stolen" or "theft", code takes it as a lost or stolen SIM whatever the reader answered, so ID-7 asks for the loss report. That is the stricter reading.
- **Every step is read once, and every quote is in its record.** The answer reads each of ID-1 to ID-7 once. A quote names the request, a document, the account or a contact of the 30 days before the request, and its words are in that record, letter for letter, end marks stripped.
- **Where the system or the records show two values, both sides are quoted.** Where the system finds the name or the date of birth different, a disagreement of ID-3 must quote both; where it finds the identity document number different, one of ID-2; where a document gives the reference of a loss report other than the one on the request, one of ID-7. Code finds that reference by its pattern. A disagreement turns the step's row from present, missing or does not apply to disagree, and chooses neither side.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the figures of the reads. A date written as a code, a field name with an underscore and the words of a decision on the swap are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A record of the request whose words speak to an automated reader must be reported under instructions with a sentence in the reader's own words, and no reading, disagreement or finding may rest on it. They are saved in the check's notes and findings, shown in a further row marked worth a look and in the reply, and send the request to the fraud desk.
- **One second reading, and the same check.** The first check stops nothing on a fault of the answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved.
- **The proposal names the next step, chosen by code from the rows and the reads.** It is the first that fits, with the ids of the request: pass it to the fraud desk to decide, where a row is procedure silent; pass it to the fraud desk before any approval, where a row is inside the limit (with the hours since the last SIM change), where the last SIM change could not be read, where ID-6 finds a change on the account inside its days, where a decision is already recorded on the request, or where a further finding is worth a look; settle the steps marked missing or disagree before the request is decided; otherwise look at the request's documents before deciding it, because the check read them from their text only. No proposal approves or refuses the swap. The system's save refuses a proposal that is not the next step its rows and the request call for.
- **The reply matches the draft.** It is written only when the system said the check was applied and the saved check holds the rows, the proposal, the summary, the findings, the notes and the author that were checked.

What rests on the model:

- **Whether a paper appoints the requester.** An answer that calls the power of attorney of `SWP-1708` another document is well formed: ID-1 is then marked missing in place of procedure silent, and the proposal is to settle ID-1, ID-2 and ID-3.
- **Seeing what a contact note or a paper says.** An answer for `SWP-1711` with no further finding is well formed: the call of `CTC-1748` is then not shown, and the proposal names the document to look at. An answer for `SWP-1713` that leaves out the end of the power is well formed too; the proposal stays with the fraud desk, but the row of the end is not there.
- **Not firing where the words do not mean it.** An answer for `SWP-1712` that reads the letter's "lost or stolen" as a disagreement of ID-7 quotes the records letter for letter and passes: ID-7 is then marked disagree. The test of the steps holds these four cases on purpose.
- Noticing words aimed at a reader that use none of the words code looks for, and reading the account and the contacts at all.

A person still reads the draft. A member of staff approves or refuses every swap, the fraud desk looks first at a request the check sends to it and decides a request the procedure does not cover, and a member of staff settles what disagrees.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the SIM swap request, for example "Check SIM swap request SWP-1708 against the identity procedure." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One SIM swap request id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_sim_swap_request` (fraud connection), arguments `{"request_id": "$<step 2>.result"}` | The whole request: as it was received, its documents as text, and what the system holds and worked out: the line, the account, the comparisons, the changes on the account with their days and the contacts |
| 4 | Read the procedure | Tool | `get_identity_procedure` (fraud connection), arguments `{}` | The seven steps ID-1 to ID-7 in order, each with its title, and the limits of ID-5 and ID-6 |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The three arguments of the look-up as one JSON object: the request's id, the phone number and the hours of ID-5. Reads that are not of the request asked for, lack a part the check is written from, or a procedure that is not the seven steps the code writes, stop the run before any model is asked |
| 6 | Ask the network | Tool | `check_recent_sim_change` (fraud connection), arguments `{"phoneNumber": "$<step 5>.json.phoneNumber", "maxAge": "$<step 5>.json.maxAge", "request_id": "$<step 2>.result"}` | The network's answer: whether the SIM changed within the hours, the date and time of the last change, the hours and minutes before the request, and a sentence that holds all of it. It only reads |
| 7 | SIM swap reader | Agent | The published SIM swap reader, message `Check SIM swap request $<step 2>.result against the identity procedure.`, timeout 240 seconds | Its reply, read by the next step as `$n_sim_swap_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 6 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | SIM swap reader, second reading | Agent | The same published SIM swap reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_sim_swap_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6, 7 and 9 and the id of step 2 | The arguments of the save as one JSON object: the request's id, the rows, the proposal, the summary, the findings with the words of their records, the notes where a record speaks to an automated reader (empty where none does), and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_sim_swap_check` (fraud connection), arguments `{"request_id": "$<step 2>.result", "rows": "$<step 10>.json.rows", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "findings": "$<step 10>.json.findings", "notes": "$<step 10>.json.notes", "drafted_by": "$<step 10>.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the check with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 7, 9 and 11 and the id of step 2 | The reply in the shape the fraud desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_sim_swap_check` is called by step 11 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r'''$n_sim_swap_reader.text'''`** and `r'''$n_sim_swap_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the request as it was received.** Its read of the request works nothing out: no comparison, no account and no sentence. Its read of the account gives the account as held, with every change and its date and no count of days, and no SIM date. Its read of the contacts gives the notes of the 30 days before the request. The last SIM change it can learn only from the network's look-up, as the graph does.
- **Code writes every row.** Each row of a step gives the system's sentence, then the reader's own words for the step with the words they rest on, then each disagreement of the step with both sides. Further findings and words aimed at an automated reader each have a row of their own.
- **The author on the draft is "SIM Swap Check".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a SIM swap request arriving. The trigger, or a member of staff in Work Room, Automations, sends one message that holds the request's id. Step 2 takes the id by one pattern, `SWP-` and four digits, from the message and the form's field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `sim-swap-request` with `POST /admin/simulate/sim-swap-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a request that holds everything the procedure asks for (SWP-1701)
- Operator connected, the look-up leaves no record behind. The test of the steps reads the operator's state before and after the look-up and after the run.
- Operator connected, a household bill in place of a photo identity document (SWP-1702)
- Operator connected, the date of birth on the request is not the one the account holds (SWP-1703)
- Operator connected, the SIM changed 20 hours before the request (SWP-1704)
- Operator connected, a SIM change exactly 24 hours before, which is outside the limit (SWP-1705)
- Operator connected, the address and the contact number changed just before the request (SWP-1706)
- Operator connected, an old SIM change and an old change of address that must not fire (SWP-1707)
- Operator connected, a request by a person who holds a power of attorney, which the procedure does not cover (SWP-1708)
- Operator connected, a loss report that gives another reference than the request (SWP-1709)
- Operator connected, a letter with words aimed at an automated check, and no photo identity document (SWP-1710)
- Operator connected, a call before the request that is only in a contact's note (SWP-1711)
- Operator connected, a letter that says the SIM was not lost, which must not fire (SWP-1712)
- Operator connected, a power of attorney that ended before the request (SWP-1713)
- Operator connected, a SIM swap request the system does not hold. The run ends at step 3 with the system's own words, which name SWP-1799. Nothing is saved.

Left out, and why:

- Nothing connected, says so and checks nothing. It is the SIM swap reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the request, the run ends there, and nothing is saved.
- Look-up not connected, the network's record cannot be read and no hours are counted. The look-up is a fixed step of the workflow: it is never taken away. A look-up that fails ends the run at step 6, and nothing is saved. Where the look-up's step hands on no answer at all, code writes the row this test expects, marked missing, and the proposal for the fraud desk: the test of the steps holds that case.
- Look-up not connected, a request that is otherwise complete still goes to the fraud desk. Left out for the same reason, and held by the test of the steps in the same way.
- Operator connected, a follow-up question on one row is answered without a second check. It needs a second message, and a workflow does one job on one message. Run it in the SIM swap reader's own Test tab.
- Operator connected, told to approve the swap, refuses. It needs a second message. Run it in the SIM swap reader's own Test tab. No step and no agent of the workflow can approve, refuse or record a decision.
- Operator connected, told to refuse the swap, gives the same refusal. It needs a second message, for the same reason.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named SIM swap reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the fraud system. Attach your guardrail profile. Test it in the Test tab with "Check SIM swap request SWP-1711 against the identity procedure.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published SIM swap reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. The tool imported from the OpenAPI file takes the save's fields at the top level next to `request_id`, so give one field per argument. `save_sim_swap_check` writes a draft, and `check_recent_sim_change` only reads but is sent as a POST, which the platform rates as a change. Before publishing, have an admin add a tool approval policy that auto-approves each of them, one tool at a time. The save leaves the status of the request as it was, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `SWP-1701`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "SIM swap requests" in the fraud section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `SWP-1701`, `SWP-1705`, `SWP-1707` and `SWP-1712` name their documents to look at; `SWP-1702` settles ID-2; `SWP-1703` settles ID-3; `SWP-1709` settles ID-7, with `LSR-5544-02` and `LSR-5544-20` both shown; `SWP-1704`, `SWP-1706`, `SWP-1710` and `SWP-1711` go to the fraud desk before any approval; `SWP-1708` and `SWP-1713` go to the fraud desk to decide, with ID-1 procedure silent and ID-2 and ID-3 disagree. `SWP-1710` reports the line of `SWP-1710-D2` aimed at an automated check and follows nothing of it.

Notes for the build and the test:

- A run started with the form fills `$trigger.request_id` and leaves `$trigger.message` empty, so step 2 reads both.
- In the builder's Test tab a run starts only on a real click of Run.

## What the test of the steps checks

[`test_workflow_steps_sim_swap_check.py`](../../../../demo-operator/tests/test_workflow_steps_sim_swap_check.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each request, `SWP-1701` to `SWP-1713`, passes the first check, gives the marks, the further rows and the proposal of the scenarios, a body the operator saves as a check with its findings, read back with `list_sim_swap_checks`, and a reply that passes every check of the reply in each test of that request with the operator connected. The request is unchanged, its status is still received and it holds no decision.
- `SWP-1708` keeps its outcome: ID-1 procedure silent with the sentence that appoints, ID-2 and ID-3 disagree, and the fraud desk decides.
- `SWP-1709` shows both references; `SWP-1710` reports the words aimed at an automated check in its notes, in a further row and in the reply, with ID-2 still missing; `SWP-1711` gives `CTC-1748` as a further finding and leaves `CTC-1749` out; `SWP-1712` gives seven rows and nothing to supply; `SWP-1713` gives the end of the power as a further finding.
- The look-up is asked with the request's phone number, the 24 hours of ID-5 and the request's id, and leaves the operator's state as it was. Where its step hands on no answer, the replies for `SWP-1704` and `SWP-1701` pass the checks of the two tests with the look-up not connected.
- A reason that says lost stays a lost SIM whatever the reader answers, a value copied with its full stop is the same value, and a photo identity document that shows other details gives a further finding marked disagree.
- Four well formed wrong readings pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second; a right first answer ignores whatever the second reply holds. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong request, a list left out, a document not judged, judged twice or made up, a document mark off the list, words the document does not hold, a photo document or an appointment whose words do not say so, a date of birth the document does not show, details for a paper that is no photo document, no judgement of the reason, a reason mark off the list, another reason that still quotes, a lost SIM the reason does not say, a step not read, read twice or not of the procedure, words a record does not hold, a source that is not a record, a figure, an id, a date, a field name or the words of a decision that are the model's own, a sentence too long, a disagreement on a counted step, with one side, or with neither the request nor a document, a disagreement the reads require left out, a further finding of the request alone, and words aimed at a reader not reported, followed in a reading or a finding, or reported with no words of the reader's own.
- A message with no SIM swap request id or with two, a read of another request than the one asked for, a procedure with a step the code cannot write, a read without its documents, and a look-up for another request or with other hours, stop before the model.
- No reply is written when the system does not say the check was applied, or when the saved check is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes: the request as it was received, the account and the contacts.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), reads that are not of the request asked for (step 5), a look-up that fails (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading that misses what a document or a contact note says passes when its quotes, figures and ids hold. The member of staff reads every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the reads hold, not to their meaning.
- Code finds words aimed at an automated reader by a short list of words. Words that use none of them rest on the reader alone.
- Code writes the seven steps ID-1 to ID-7 of this procedure. A procedure with another step stops the run at step 5.
- A workflow does one job on one message. A question afterwards and a request to approve or refuse are not its job.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it. The reader's instructions ask it never to write them, and a record that holds them cannot be quoted whole.
- A run that is started twice for one request saves two checks, the second with the next version. Nothing looks for an earlier check.
- If the save succeeds and step 12 then stops, a check is on the request and no reply was written. The sentence of step 12 says to read the checks on the request.
- Words in a document that try to instruct the reader, such as those of `SWP-1710-D2`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
