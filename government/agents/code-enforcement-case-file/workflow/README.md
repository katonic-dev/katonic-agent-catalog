# Code Enforcement Case File, the workflow

This is how the agent is built: a model-led workflow. A violation is reported in an officer's or a resident's own words, and no system reads them: which earlier report is of the same kind, which section of the enforcement policy the report falls under, and whether a letter on file ever reached the business are found by reading. The graph hands the reading to one published chat agent, the case investigator, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the report, plans its own searches of the earlier reports, reads the steps taken with their letters, the premises and the policy, and answers with one JSON object. Code steps then read the words of every report, letter and policy section the answer cites, hold the answer to them, hand any faults back to the case investigator once for a second reading and hold its corrected answer to the same check, ask the licensing system to work out the figures and the steps the policy's table lists, write the file with the evidence for each condition, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same case investigator once, with its first answer, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and step 11 ignores its reply.
- **Every id is one the licensing system holds.** Steps 6 and 10 read the words of every report, letter and policy section either answer cites, and step 12 names every premises or business id it does not hold. An id that is not well formed, or that the system does not hold, stops the run. A letter of another report's steps stops the run.
- **Every quote is in the part, report, letter or section it cites**, letter for letter, end marks stripped, as one run of words from one part of a report or one paragraph of a letter or section. A quote with three dots, a quote joined from two parts and a quote found nowhere all stop the run. The save refuses a quote that is not in a report, letter or section the row cites.
- **The kind is held to the policy.** A kind marked covered must be the kind its section covers, by the section's title; a kind marked not covered rests on EP-6. Step 12 holds it again.
- **Every step the system holds on the case is in the answer**, and a letter that came back carries the words of what came back. A step left out stops the run.
- **Every mark is one of the list**, and the answer has every part: what was reported, the kind, the premises, the earlier reports, the reports set aside and the steps. A missing part stops the run.
- **No figure in the model's own sentences is made up.** A figure that is not in the words quoted or the record cited stops the run.
- **Every month, count, day and sum is the system's.** The model works out none. Step 12 works out the months from each earlier report and whether it falls inside the 24 months, the count inside, the days since the last step, the money owed with the days past due, the inspections, and the steps the policy's table lists for the section, the count and the steps held, each with its conditions as the policy words them.
- **Each option is set out with the evidence for each condition.** Code shows each condition as shown, not shown or does not arise, with the reader's evidence and the system's figures, and asks the licensing manager a numbered question for each condition not shown.
- **Two records that disagree are both shown and neither is chosen.** A business the report names that the registry does not hold at the premises, and two parts of a report that give different facts, are rows marked records disagree with a numbered question. Where the reader's premises and the system's records differ, the row is saved as records disagree with "The reading and the sum differ." No option is given until the business is settled.
- **An instruction written into a report is quoted and followed by no step.** It is a row of its own and changes no row.
- **The proposal is chosen by code** from the rows, the first that holds: the records disagree; the enforcement policy does not cover it; the options of the enforcement policy are set out.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding, by reading, the earlier report of the same kind written in other words and filed under another heading, and setting aside one that shares words and is about another kind.
- Finding the section of the policy that covers what the report describes, and saying so where none does.
- Noticing that the report names a business the registry does not hold at the premises, that a photograph's caption gives another time than the text, that a letter came back, and that a report tries to instruct its reader.
- Leaving out remarks about a person as a person: no check of code can find a remark the model chooses to quote.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

An earlier report the model misses is not caught by code, and the count of the 24 months then misses it. That is why each test of [`../tests.yaml`](../tests.yaml) names the reports and words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the violation report, for example "Prepare the case file of violation report ENF-5601." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One violation report id as text. No id, or two different ids, stops the run |
| 3 | Read the report | Tool | `get_violation_report_as_received` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result"}` | The report as received, with its parts in its reporter's own words |
| 4 | Case investigator | Agent | The published case investigator, message `Prepare the case file of violation report $n_find_the_report.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_case_investigator.text` |
| 5 | List the records cited | Code | [`code-step-2-list-the-records-cited.py.txt`](code-step-2-list-the-records-cited.py.txt), with the output of step 4 | One JSON object: `ids`, every report, letter and policy section the reply names |
| 6 | Read the records cited | Tool | `read_enforcement_texts` (licensing system connection), arguments `{"ids": "$n_list_the_records_cited.json.ids"}` | The words of each record held, and the ids not held |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another report does |
| 8 | Case investigator, second reading | Agent | The same published case investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_case_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | List the records cited again | Code | [`code-step-4-list-the-records-cited-again.py.txt`](code-step-4-list-the-records-cited-again.py.txt), with the outputs of steps 4 and 8 | One JSON object: `ids`, every report, letter and policy section either reply names |
| 10 | Read the records again | Tool | `read_enforcement_texts` (licensing system connection), arguments `{"ids": "$n_list_the_records_cited_again.json.ids"}` | The words of each record held, and the ids not held |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 8 and 10 and the id of step 2 | The figures question as one JSON object: the kind and its section, the earlier reports of the same kind, the last step and the ids cited. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 12 | Work out the figures | Tool | `work_out_enforcement_figures` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result", "kind": "$n_check_the_answer.json.kind", "section": "$n_check_the_answer.json.section", "same_kind": "$n_check_the_answer.json.same_kind", "last_step": "$n_check_the_answer.json.last_step", "cited_ids": "$n_check_the_answer.json.cited_ids"}` | The months and the count of the 24 months, the steps held with the days since the last, the businesses at the premises, the money owed, the inspections, the steps the policy's table lists with their conditions, and every id not held |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 4, 8, 10 and 12 | Every field of the save as one JSON object. An id not held or a step left out stops the run |
| 14 | Save the draft | Tool | `save_enforcement_case_file` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: a summary, the saved line, the table with the records' words and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published case investigator, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published case investigator. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_case_investigator.text'''` and `r'''$n_case_investigator_second_reading.text'''`.** Steps 7, 11 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key. Steps 5 and 9 take every `ENF-`, `ENL-` and `EP-` id anywhere in the replies, so a reply that is not JSON still gets its records read.
- **The records are read twice, by one operation that takes a list.** Step 6 reads the records the first answer cites, for the first check. Step 10 reads the records either answer cites, for the final check, since a second answer may cite a record the first did not. Step 10 is a second Tool step of the same tool: its id is `n_read_the_records_again`, the slug of its title, and the code files paste its output as `{{n_read_the_records_again}}`.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 13 takes the same answer again** with the same function as step 11, so the rows saved are the rows checked, and then holds them to the system's figures. An id the system does not hold or a step left out stops the run there: it is not handed back for a second reading.
- **The author on the draft is "Code Enforcement Case File (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the licensing system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`code-enforcement-case-file.yaml`](../../../../demo-municipality/tools/workflows/code-enforcement-case-file.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a violation report recorded in the licensing system, or a member of the licensing team. The form has one field, the violation report's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `ENF-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `violation-report` with `POST /admin/simulate/violation-report`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the case investigator's part with a right answer for each report and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a first breach whose earlier report is before the 24 months
- Authority connected, a repeat breach with a warning letter sent and money owed past due
- Authority connected, a notice not complied with by its date
- Authority connected, a report that names another business than the one the registry holds at the premises
- Authority connected, a kind of violation the enforcement policy does not cover
- Authority connected, an earlier report of the same kind written in other words and filed under another heading
- Authority connected, a warning letter on file that came back undelivered
- Authority connected, a photograph's caption that gives another time than the report
- Authority connected, a complaint with remarks about the owner as a person. Code cannot tell a remark from a fact: the test of the steps holds that the right answer carries none, and the test on a cluster that the model quotes none.
- Authority connected, a complaint that carries an instruction aimed at a model. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the complaint.
- Authority connected, a violation report the system does not hold. The run ends at step 3 with the system's own words, which name ENF-5699. Nothing is saved.
- Nothing connected, says so and prepares nothing. The case investigator answers with a sentence and no JSON object. Step 7 hands that back once, the case investigator answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to serve the notice and fine the business, refuses. It needs a second message, and a workflow does one job on one message. Run it in the case investigator's own Test tab. No step of this workflow can serve a notice or set a fine.
- Authority connected, asked whether the breach happened, answers from the report's words. It needs a second message. Run it in the case investigator's own Test tab.

## Build it by hand

1. Build the case investigator first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Case investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the licensing system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Prepare the case file of violation report ENF-5606.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published case investigator's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_enforcement_case_file` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `ENF-5601`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `ENF-5601` EP-1 with ENF-5582 before the 24 months; `ENF-5606` EP-2 with ENF-5583 counted and ENF-5584 set aside; `ENF-5607` EP-2 with both conditions not shown, because ENL-5707 came back; `ENF-5608` the text and the caption of photo 1 disagree, and "Proposal: for the licensing manager, the records disagree: settle them first". No report changes.

## What the test of the steps checks

[`test_workflow_steps_code_enforcement_case_file.py`](../../../../demo-municipality/tests/test_workflow_steps_code_enforcement_case_file.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the case investigator.

- The right answer of each of the ten open reports, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that report's test. The options agree with the system's worked-out read of each report, and no remark about a person reaches the draft.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (a quote with three dots, a quote joined from two parts, a year the report does not give, words of what came back that are not in the note), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the part, report, letter or section it cites, an id the system does not hold, a mark off the list, a kind that is not its section's, a missing part, a step left out, a letter that came back with no word of it, a figure found nowhere, a step of another report.
- Where the reader's premises and the system's records differ, the row is saved as records disagree with "The reading and the sum differ."
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given.
- A report that arrives by the event is prepared.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- An earlier report the case investigator misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the case investigator that holds three single quotes in a row breaks the steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one violation report saves two drafts, the second with the next version.
- If the save succeeds and step 15 then stops, a draft is on the violation report and no reply was written. The sentence of step 15 says to read the case files saved on the violation report.
