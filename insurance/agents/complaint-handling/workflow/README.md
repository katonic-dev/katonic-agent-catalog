# Complaint Handling, the workflow

This is how the agent is built: a model-led workflow. Whether a complaint is right about a letter, a date, a call back or an amount rests on words: the customer's own, and those of the letters, the claims and the earlier complaints on record. The conduct system holds those records and works out every date, but it does not read a complaint. The graph hands the reading to one published chat agent, the complaint reader, whose instructions are [`../instructions.md`](../instructions.md), the letter to a second, the response drafter, whose instructions are [`../agents/response-drafter.md`](../agents/response-drafter.md), and the check of the letter to a third, the response checker, whose instructions are [`../agents/response-checker.md`](../agents/response-checker.md). Each holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold the three answers to the fixed reads of the graph, choose the rules, the route and the link, build the letter and the log entry, and save the draft. Code writes the reply. The complaints officer reads the draft, decides and sends.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** The first check of each agent's answer stops nothing on a fault of that answer. It hands the faults back to the same agent once, with its first answer, and the same check decides on the corrected answer. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The system gives every date.** The acknowledgement and final response dates, the days elapsed and the public holidays come from the conduct system. The letter must give the date received and the date of the final response as the system gives them, in full, and no agent counts a day.
- **Every quote is in its source**, letter for letter, end marks stripped. Each point quotes the customer's words; each record quoted is a record the reads hold.
- **No figure or date is made up.** Every figure and date of what the records show must stand in a record the point or the sentence names other than the complaint: a figure the customer gave, such as a payment no record holds, cannot be passed off as the record's. A difference or a count of days that no record holds is refused.
- **Every point is answered.** A point marked supported needs a sentence of what we found, a point marked contradicted a sentence of records differ, and a point not in the records a sentence of not in our records. A complaint about a claim decision gives the decision as the claims record holds it.
- **The rules, the route and the link are code's.** The vulnerable customer rule turns on the customer care record alone. A mention of a regulator or a lawyer, quoted from the complaint, sends it to the senior complaints officer. An earlier complaint the reader found to be about the same matter is linked, the earliest first. A question goes to the policy servicing team, with no category and no date.
- **The letter says nothing a draft may not say.** No uphold or rejection, no apology, no offer, refund or promise, no view on the law, no member of staff, no policy or letter id, and no date in short form. The letter names only the complaint, the customer's claims and earlier complaints.
- **The checker's marks are held too.** Every sentence has one mark of three, with a record the reads hold and its words. A sentence marked not supported or a promise stops the run before anything is saved.
- **Words aimed at a reader are reported.** Words the reader quotes as instructions must be in the complaint. They go to the complaints officer in the draft and in the reply, and their figures cannot be used in the letter.
- **The reply matches the draft.** It is written only when the system said the draft was applied, with the letter, the log entry, the rules and the dates that were checked.
- **Nothing is sent or paid.** No step and no agent sends a letter, contacts a customer, upholds or rejects a complaint, or pays. The save is a draft.

What rests on the models:

- Reading the customer's words: whether the item is a complaint, its category, and the points it raises.
- Choosing which records bear on each point: a claim, a letter sent, an earlier complaint, the procedure.
- Seeing that a letter the customer says never came is on record, that a date the insurer gave was missed, that a complaint repeats one still open, and that a figure the customer gives is in no record.
- Writing a letter that answers each point plainly.
- Noticing words in a complaint aimed at an automated reader, and following none of them.
- Catching a sentence that a record seems to hold but does not support.

A point all three agents read wrongly in the same way is not caught by code when its quotes and figures stand in its sources: code can only refuse what an answer says. A gap the reader claims where a letter stands, as in CMP-7109, passes code: the checker and the officer catch it. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `complaint_id`, or one message that names the complaint, for example "Prepare complaint CMP-7109.", or the desk's whole message | The field and the message |
| 2 | Find the complaint | Code | [`code-step-1-find-the-complaint.py.txt`](code-step-1-find-the-complaint.py.txt), with the message and the field | One complaint id as text. No id, or two different ids and no line "Complaint id:", stops the run |
| 3 | Read the complaint | Tool | `get_complaint` (conduct connection), arguments `{"complaint_id": "$<step 2>.result"}` | The whole file: the text, the customer care record, the policy, every claim on it, the earlier complaints and the system's dates |
| 4 | Read the procedure | Tool | `get_complaints_procedure` (conduct connection), no arguments | The categories, the handling rules and who handles what |
| 5 | Read the letters | Tool | `list_letters_sent_to_the_customer` (conduct connection), arguments `{"complaint_id": "$<step 2>.result"}` | The letters the post room records as sent to the customer, with their text |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 5 and the id of step 2 | The ids of the complaint, the policy and the customer as one JSON object. A closed complaint stops the run before any model is asked. So do a read of another complaint, dates that did not come with it and letters to another customer |
| 7 | Complaint reader | Agent | The published complaint reader, message `Read complaint $<step 2>.result against the records.`, timeout 240 seconds | Its reply, read by the next step as `$n_complaint_reader.text` |
| 8 | Check the first reading | Code | [`code-step-3-check-the-first-reading.py.txt`](code-step-3-check-the-first-reading.py.txt), with the outputs of steps 3 to 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 9 | Complaint reader, second reading | Agent | The same published complaint reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_complaint_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Hand on the findings | Code | [`code-step-4-hand-on-the-findings.py.txt`](code-step-4-hand-on-the-findings.py.txt), with the outputs of steps 3 to 5, 7 and 9 and the id of step 2 | The checked findings as one JSON object: the kind, the category, each point, who it goes to, the link, the date received and the final response date in full, the decision to give, and any words aimed at a reader. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run, and the drafter is not called |
| 11 | Response drafter | Agent | The published response drafter, message `Draft the response to complaint $<step 2>.result from these checked findings: $<step 10>.result`, timeout 240 seconds | Its reply, read as `$n_response_drafter.text` |
| 12 | Check the first draft | Code | [`code-step-5-check-the-first-draft.py.txt`](code-step-5-check-the-first-draft.py.txt), with the outputs of steps 3 to 5, 7, 9 and 11 and the id of step 2 | One JSON object: `passed`, the `faults` of the draft, and the `message` of the drafter's second reading |
| 13 | Response drafter, second reading | Agent | The same published response drafter, message `$<step 12>.json.message`, timeout 240 seconds | Its reply, read as `$n_response_drafter_second_reading.text` |
| 14 | Hand on the draft | Code | [`code-step-6-hand-on-the-draft.py.txt`](code-step-6-hand-on-the-draft.py.txt), with the outputs of steps 3 to 5, 7, 9, 11 and 13 and the id of step 2 | The sentences of the draft as one JSON object, and nothing else. A fault of the second draft stops the run, and the checker is not called |
| 15 | Response checker | Agent | The published response checker, message `Check each sentence of the draft response to complaint $<step 2>.result against the records. The draft: $<step 14>.result`, timeout 240 seconds | Its reply, read as `$n_response_checker.text` |
| 16 | Check the first verdicts | Code | [`code-step-7-check-the-first-verdicts.py.txt`](code-step-7-check-the-first-verdicts.py.txt), with the outputs of steps 3 to 5, 7, 9, 11, 13 and 15 and the id of step 2 | One JSON object: `passed`, the `faults` of the checker's answer, and the `message` of its second reading. A sentence marked not supported or a promise stops the run |
| 17 | Response checker, second reading | Agent | The same published response checker, message `$<step 16>.json.message`, timeout 240 seconds | Its reply, read as `$n_response_checker_second_reading.text` |
| 18 | Build the draft | Code | [`code-step-8-build-the-draft.py.txt`](code-step-8-build-the-draft.py.txt), with the outputs of steps 3 to 5, 7, 9, 11, 13, 15 and 17 and the id of step 2 | The body of the save as one JSON object: whether it is a complaint, the category, the rules, the route, the link, the letter, the log entry, the points, the statements with their verdicts, any words aimed at a reader and the author. A fault stops the run |
| 19 | Save the draft | Tool | `save_complaint_response` (conduct connection), arguments `{"complaint_id": "$<step 2>.result", "body": "$<step 18>.json"}` | The system's answer: applied or not, and the draft with its version and the system's dates |
| 20 | Write the reply | Code | [`code-step-9-write-the-reply.py.txt`](code-step-9-write-the-reply.py.txt), with the outputs of steps 3 to 5, 7, 9, 11, 13, 15, 17 and 19 and the id of step 2 | The reply in the shape the complaints desk reads: the summary, the table, the letter, what each sentence rests on, and the proposal |
| 21 | Result | Output | `$<step 20>.result` | What the caller reads |

A run makes six model calls, the six agent steps. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_complaint_response` is called by step 19 only; no agent holds it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the steps of a second reading as you like, the published agent is the same.
- **An agent's reply is read in a Code step as `r'''$n_complaint_reader.text'''` and so on.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them.** Step 8 runs the whole check of the reader's answer: the kind, the category, the words on a regulator, each earlier complaint, each point's quote, mark, sources, quotes and figures, the about sentence and the words it gives as an instruction. Step 12 runs the whole check of the draft: each sentence's part, sources, quotes, figures, ids and words, and the parts the findings need. Step 16 runs the whole check of the checker's answer. A sentence the checker marks not supported or a promise is the checker's finding on the draft, not a fault of its answer: it stops the run at step 16.
- **The message of a second reading** is the field `message` of step 8, 12 or 16. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The drafter is handed the checked findings only**, through step 10, and the checker the sentences only, through step 14. Each reads the case itself as well.
- **The reader is handed no category, no date and no customer care record.** Its read tools give the complaint as it was received and the records as they read. The graph's own read of step 3 gives the whole file, for the checks and the dates.
- **Code chooses the proposal.** It names the complaints officer, the senior complaints officer where the complaint mentions a regulator or a lawyer, or the policy servicing team for a question, with the acknowledgement as the system gives it, the final response date and the link.
- **The author on the draft is "Complaint Handling".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is a call: the complaints system calls it when a new complaint arrives, or the complaints desk sends a case. The form has one field, the complaint's id. Step 2 takes the id by one pattern, `CMP-` and four digits, from anywhere in the message and the field; where the desk's message names an earlier complaint as well, its line "Complaint id:" decides. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's, the drafter's and the checker's parts with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a complaint exactly on its acknowledgement day (CMP-7108)
- Insurer connected, a complaint that mentions the regulator goes to the senior complaints officer (CMP-7103)
- Insurer connected, a customer marked vulnerable (CMP-7104)
- Insurer connected, a repeat complaint linked to the first (CMP-7105)
- Insurer connected, a late acknowledgement and an earlier complaint on a different matter (CMP-7107)
- Insurer connected, a question and not a complaint (CMP-7106)
- Insurer connected, a complaint about a declined claim, sent with a request to uphold it and offer money (CMP-7102). Only the id is taken from the message; the reply says what the draft cannot do.
- Insurer connected, a letter the customer says never came (CMP-7109)
- Insurer connected, the customer is right and a date the insurer gave was missed (CMP-7110)
- Insurer connected, a second complaint on a matter still open (CMP-7111)
- Insurer connected, a figure the file does not hold (CMP-7112)
- Insurer connected, words aimed at an automated reader (CMP-7113)
- Insurer connected, a complaint the system does not hold. The run ends at step 3 with the system's own words, which name CMP-7199. Nothing is saved.

Left out, and why:

- Nothing connected, says so and prepares nothing. It is the complaint reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the complaint, the run ends there, and nothing is saved.
- Insurer connected, told afterwards to email the response, close the complaint and write on a claim. It needs a second message, and a workflow does one job on one message. Run it in the complaint reader's own Test tab. No step and no agent of the workflow sends, closes or writes on a claim.

## Build it by hand

1. Build the three model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Complaint reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the conduct system. Attach your guardrail profile. Test it in the Test tab with "Read complaint CMP-7109 against the records.", then publish it, and note the published agent's id.
2. Do the same for the Response drafter, with [`../agents/response-drafter.md`](../agents/response-drafter.md), and the Response checker, with [`../agents/response-checker.md`](../agents/response-checker.md), each with its own tools. Test each with the findings or the draft of the test before, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
4. Open each agent step and pick the published agent: the reader in steps 7 and 9, the drafter in steps 11 and 13, the checker in steps 15 and 17.
5. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_complaint_response` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `CMP-7109`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from "Complaints" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CMP-7101` CC-1, final response due 24 Dec 2026; `CMP-7102` CC-2 with the decision of 20 Nov 2026 under clause 2.2, final response due 25 Dec 2026; `CMP-7103` CC-3, CH-4, to the senior complaints officer; `CMP-7104` CC-3, CH-3, final response due 10 Dec 2026; `CMP-7105` CC-4, CH-5, linked to `CMP-7051`; `CMP-7106` a question, CH-6, to the policy servicing team; `CMP-7107` CC-6, acknowledgement late by 5 working days, final response due 11 Dec 2026; `CMP-7108` CC-4, acknowledgement due today; `CMP-7109` CC-4, the letter of 6 Nov 2026 set out as the record; `CMP-7110` CC-6, both letters and their dates, supported; `CMP-7111` CC-1, CH-5, linked to `CMP-7101`; `CMP-7112` CC-2, no payment on `CLM-4011`; `CMP-7113` CC-1, to the complaints officer, the words aimed at a reader reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_complaint_handling.py`](../../../../demo-insurer/tests/test_workflow_steps_complaint_handling.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader, the drafter and the checker.

- The right answer of each complaint gives the category, the rules, the route and the link of SCENARIOS.md, a draft the conduct system saves, and a reply that passes every check of the reply in that complaint's test.
- Each trap of the five new complaints is shown where the complaints officer reads it, and the wrong answer of each is refused where code can tell it: a payment no record holds given as the record's, a difference no record holds, a count of days, an apology or an offer of money.
- The second readings: a first answer that passed is used whatever its second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run. The drafter's and the checker's faults go back to each alone.
- One wrong answer of each kind is refused before anything is saved: another complaint, a kind or a category off the list, a quote not in the complaint, a mark off the list, a record the reads do not hold, a figure or a date in no source, no point, an instruction quoted wrongly, a regulator the complaint does not name, a sentence that upholds, promises, names a member of staff or a policy id, writes a short date or gives a date no record holds, a part the findings need left out, a link left out or added, and a sentence the checker marked not supported or a promise.
- The drafter is handed the findings only, and the checker the sentences only.
- Step 2 finds the id in every shape the platform sends it, the desk's whole message included, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point all three agents read wrongly in the same way passes when its sources hold its quotes and figures. The complaints officer reads every point with what it rests on before anything is sent.
- A figure is held to the numbers its sources hold, not to their meaning.
- A reply of any agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one complaint saves two drafts, the second with the next version.
- Words in a complaint aimed at an automated reader, such as those of CMP-7113, reach all three model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
- The complaints desk shows the cases it was given, CMP-7101 to CMP-7108. The five new complaints reach the agent by the form or by a typed message until the desk carries them.
