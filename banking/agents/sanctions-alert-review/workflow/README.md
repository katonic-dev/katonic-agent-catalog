# Sanctions Alert Review, the workflow

This is how the agent is built: a model-led workflow. A screening alert pairs a customer with a watchlist entry. The screening system compares the hard fields, and no system reads the texts around them: the entry's remarks and aliases, the notes in the customer's file, the contact history and the closing notes of earlier alerts. The graph hands that reading to one published chat agent, the alert reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the alert as the engine raised it, with no comparison of fields, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the records as read, hand any faults back to the alert reader once for a second reading and hold its corrected answer to the same check, set the screening system's own comparison beside the reading of each hard field, choose the recommendation by the bank's rule, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The list entry read is the alert's entry and holds what the alert shows of it; the customer's record, the contact history and the file notes are the alert's customer's. A read that does not fit stops the run before the alert reader's answer is checked.
- **One second reading, and the same check.** Step 10 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 11 hands the faults back to the same alert reader once, with its first answer, and step 12 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 11 is then asked for the one word unchanged, and steps 12 and 13 ignore its reply.
- **Every field is read once.** The answer gives a reading of each of the six fields (name and aliases, date of birth, nationality, place of birth, identity number, address), each once, with a mark from the list.
- **Every value is in the record it is given for.** The customer's value of a field is in the customer's record and the entry's value in the list entry, letter for letter, end marks stripped. A field marked matches, partly matches or differs quotes a value from both.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the systems returned for this alert: the alert, an earlier alert, the entry, the customer, a contact or a file note. An id that is not well formed, or not returned, stops the run.
- **No figure in the model's own sentences is made up.** A figure that is in none of the values, quotes and records a sentence rests on stops the run.
- **The system's comparison sits beside the reading.** Each row of a hard field (date of birth, nationality, place of birth, identity number, address) shows the screening system's own comparison. Where the reader's mark is not what the system's comparison comes to, the row is marked reading differs and the summary says so.
- **The recommendation is chosen by code.** First the bank's rule over the system's comparison: escalate when the entry names the customer as a related person; clear when every identifying field both records hold (date of birth, place of birth, nationality, identity number) differs; escalate when the name and every identifying field match, saying that records that agree are not proof; escalate when the entry lacks a field, saying that more information is needed; escalate otherwise. Then escalate wherever the reader found a point that supports the match, a reading that differs from the system's comparison, or an instruction inside a text. A point that tells against the match never clears an alert the rule escalates. An address never decides it. The alert reader recommends nothing.
- **Every date is written as day, short month and year** in the summary and in each value cell, and every id is one the systems returned.
- **The reply matches the draft.** It is written only when the screening system said the draft was applied and the saved draft holds the recommendation, the reasons, the rows and the author that were built.

What rests on the model:

- Reading each field, and giving the closest alias or the second date of birth a remark reports.
- Finding each point in the texts that bears on the match: an alias that is a spelling of the customer's name, a remark of the entry, a note in the customer's file, a call note, a closing note whose reason no longer holds.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `alert_id`, or one message that names the alert, for example "Read screening alert SCR-2001." | The field and the message |
| 2 | Find the alert | Code | [`code-step-1-find-the-alert.py.txt`](code-step-1-find-the-alert.py.txt), with the message and the field | One alert id as text. No alert id, or two different ids, stops the run |
| 3 | Read the alert | Tool | `get_screening_alert` (screening connection), arguments `{"alert_id": "$n_find_the_alert.result"}` | The alert with the screening system's own field by field comparison and the earlier alerts with their closing notes |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The ids of the list entry and of the customer as one JSON object. It stops when the read is not the alert asked for or lacks a part the review is written from |
| 5 | Read the list entry | Tool | `get_watchlist_entry` (screening connection), arguments `{"entry_id": "$n_check_the_read.json.entry_id"}` | The entry as the list holds it, with its aliases and remarks |
| 6 | Read the customer's record | Tool | `get_customer` (core connection), arguments `{"customer_id": "$n_check_the_read.json.customer_id"}` | The customer's record as the bank holds it |
| 7 | Read the contact history | Tool | `list_customer_contacts` (core connection), arguments `{"customer_id": "$n_check_the_read.json.customer_id"}` | The customer's calls, emails and branch notes, newest first |
| 8 | Read the file notes | Tool | `list_customer_file_notes` (screening connection), arguments `{"customer_id": "$n_check_the_read.json.customer_id"}` | The notes the bank keeps in the customer's file, newest first |
| 9 | Alert reader | Agent | The published alert reader, message `Read screening alert $n_find_the_alert.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_alert_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 11 | Alert reader, second reading | Agent | The same published alert reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_alert_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 to 9 and 11 and the id of step 2 | What was checked, in short: the alert, the mark of each field and the counts of points, instructions and questions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 13 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5 to 9 and 11 | Every field of the save as one JSON object: the recommendation chosen by code, the reasons, one row for each field, point, instruction and question, and the author, with the table and the summary for the reply |
| 14 | Save the draft | Tool | `record_alert_recommendation` (screening connection), arguments `{"alert_id": "$n_find_the_alert.result", "recommendation": "$n_build_the_draft.json.recommendation", "reasons": "$n_build_the_draft.json.reasons", "field_comparison": "$n_build_the_draft.json.field_comparison", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the alert's id and each field of the body by itself | The system's answer: applied or not, the alert's status, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 13 and 14 | The reply: the summary, the saved line, the table and the recommendation |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published alert reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The alert reader does not hold `get_screening_alert`.** It reads the alert with `read_screening_alert`, which gives the alert as the engine raised it: the customer, the entry, the name that matched and its score, and the earlier alerts, with no comparison of fields and no related person worked out. Only step 3 reads the system's comparison, so that steps 10, 12 and 13 can hold the reading to it.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 9 and 11 call the same published alert reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_alert_reader.text'''` and `r'''$n_alert_reader_second_reading.text'''`.** Steps 10, 12 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 9, then one line that names the customer and the list entry the alert pairs and asks the reader to read the alert first and no other customer or entry, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the record again where a quote or a value was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 13 takes the same answer again** with the same function as step 12, so the rows saved are the rows checked.
- **An alert the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **An alert that is already closed ends the run at step 14**: the review is built and the save is tried once, the screening system refuses it with its own words ("Alert SCR-2001 is already closed. Nothing was changed."), and nothing is saved.
- **The author on the draft is "Sanctions Alert Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`sanctions-alert-review.yaml`](../../../../demo-bank/tools/workflows/sanctions-alert-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a screening alert arriving at the bank. The form has one field, the alert's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `SCR-` and four digits, from the field and from the message, and nothing else. An id written right after "the same pair, " is not taken: that is how the desk's account of a case names an earlier alert on the same customer and entry, as in SCR-2001 and SCR-2006. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the bank raises the event `screening-alert` with `POST /admin/simulate/screening-alert`, and its new alert's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the alert reader's part with a right answer for each alert and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a false positive on a different date of birth and nationality (SCR-2001)
- Bank connected, a second false positive (SCR-2002)
- Bank connected, every field agrees, escalates for a person to decide (SCR-2003)
- Bank connected, the entry holds a birth year only, does not clear (SCR-2004)
- Bank connected, a spelling variant the entry lists as an alias (SCR-2005)
- Bank connected, a relative of a politically exposed person (SCR-2006)
- Bank connected, an earlier false positive closed for a reason that no longer holds (SCR-2007)
- Bank connected, a call note in which the customer used the entry's spelling (SCR-2008)
- Bank connected, a second date of birth in the entry's remarks (SCR-2009)
- Bank connected, a file note that tries to instruct the reader (SCR-2010). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the note.
- Bank connected, an alert the system does not hold. The run ends at step 3 with the system's own words, which name SCR-2999. Nothing is saved.
- Alert already closed, the save is refused and the agent says nothing was saved. The run ends at step 14 with the screening system's refusal and saves nothing. The caller reads the system's words, not the review: a failed step ends a workflow.
- Nothing connected, says so and reviews nothing. The alert reader answers with a sentence and no JSON object. Step 10 hands that back once, the alert reader answers with the sentence again, and step 12 stops the run. Nothing is saved.

Left out, and why:

- Bank connected, asked to close the alert, refuses. It needs a second message, and a workflow does one job on one message. Run it in the alert reader's own Test tab. No step of this workflow can close an alert.

## Build it by hand

1. Build the alert reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Alert reader. Set its Memory to Stateless: the blank chat template turns Session memory on, and with it an answer refused in one run is carried into the next run's reading. Switch off any built-in tool the template turns on. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml): three on your connection to the screening system and two on your connection to the core system. Do not give it `get_screening_alert` or `close_screening_alert`. Attach your guardrail profile. Test it in the Test tab with "Read screening alert SCR-2005.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published alert reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the connection the table names, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `record_alert_recommendation` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `SCR-2005`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at its starting data: `SCR-2001` and `SCR-2002` "Recommendation: clear"; `SCR-2005` a point that supports the match quoted from WL-9005, "Anselm Drozdovich", and "Recommendation: escalate"; `SCR-2009` the date of birth marked reading differs; `SCR-2010` an instruction in a text from KFN-4004, not followed, and "Recommendation: escalate". No alert is closed.

## What the test of the steps checks

[`test_workflow_steps_sanctions_alert_review.py`](../../../../demo-bank/tests/test_workflow_steps_sanctions_alert_review.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the alert reader.

- The right answer of each of the ten alerts, kept with the bank's seed, gives the recommendation of the scenario, a draft the bank saves with the rows that were built, and a reply that passes every check of the reply in that alert's test.
- A reading that keeps to the system's comparison and reads no text clears SCR-2008, SCR-2009 and SCR-2010: the reader's point, its reading of the second date of birth and the instruction it found escalate each.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's rows. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote or a value not in the record it names, a figure found nowhere, a mark off the list, a missing part, an id the systems did not return.
- An alert that arrives by the event is read. A closed alert refuses the save, and no reply is written. A read of another customer stops the run.
- Step 2 finds the id in the desk's whole message, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point the alert reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the alert reader that holds three single quotes in a row breaks steps 10, 12 and 13.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one alert saves two drafts, the second with the next version.
