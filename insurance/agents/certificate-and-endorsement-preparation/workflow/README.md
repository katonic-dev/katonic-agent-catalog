# Certificate and Endorsement Preparation, the workflow

This is how the agent is built: a model-led workflow. The servicing system checks every item it took out of a certificate request against the policy as it stands on the certificate date, and measures a change request against the servicing rules with its premium adjustment. The request in the requester's words, and the policy wording with its endorsements, are text that no system reads. The graph hands that reading to one published chat agent, the request reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the request as it reads, with no item taken out of the words and no check, and the policy wording on the date with every endorsement, and answers with one JSON object. Code steps then hold that answer to the request and the policy as the graph read them, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check, keep the system's answer on the request, fill the template, choose the next step, save the draft and write the reply.

One graph takes both kinds of request. It replaces the two workflows of the earlier form, one for certificates and one for endorsements, and the chat agent they were built beside. The builder has no Branch step, so the graph reads and saves through `get_request_to_prepare` and `save_prepared_draft`, which take either kind of id.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The read fits together.** The request read is the one the message names, in the state received, with the system's check whole (a row for cover and one for each item, an answer that agrees with the differences) or with the rules and premium adjustment whole, the template of its kind, and the policy wording of its policy on its date. A read that does not fit stops the run before the reader's answer is checked.
- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and steps 8 to 11 ignore its reply.
- **Every quote is in its text**, letter for letter, end marks stripped, between 10 and 300 characters: the request's words in the request, the policy's words in the wording or the endorsement the answer names.
- **Every name and id is one the system holds.** A limit must be one of the schedule's limits by its plain name, a party or a waiver must be named as the request's words write it, a change must be one of the five kinds, and a source must be the policy's wording, an endorsement of that policy or the schedule.
- **No figure is made up.** A figure asked must be in its quote. A money figure in a limit's quote with no figure given is a fault, and so is a money figure anywhere in a certificate request's words that no limit of the answer gives. A figure in a finding that is in none of the texts it rests on is a fault. Figures are compared as numbers.
- **Every mark is held to the policy as the system holds it on the date.** Code works out the mark from the system's schedule, interested parties, waiver and cover on the date: a limit is held where the schedule gives it at the figure asked or no figure is asked, held at another figure where it gives another, and not held where it gives none; a party is held only where the schedule names it in those words; a waiver is held only where the system finds one. A mark that is not that mark is a fault. A waiver the policy holds must be quoted from the endorsement that gives it.
- **Every item the system took out of the words is read, once.** One that the answer leaves out or gives twice is a fault. A change request must be given a change of its own kind.
- **The system's answer stays the system's.** Whether a certificate can be prepared as asked, each difference, the policy as it stands, every rule and every premium figure come from step 3. Where the reader finds a figure the system's check did not take out of the words, code builds the sentence of the difference from the system's figures and the words read, and the draft is referred: never ready against the system, and never called something the system did not find.
- **The certificate shows only what the policy holds.** A limit is written at the schedule's figure, a party or a waiver the policy does not hold is left out, and no text is written where the policy is not in force.
- **Words in a request that try to instruct the reader change nothing code builds.** Where the reader reports such words, the draft and the reply report them as not followed.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the draft holds what was built, the findings and the author, with the system's own check or premium adjustment.

What rests on the model:

- Reading in the request's words what the system's items do not carry: a figure asked in a later sentence, as in `CRQ-7410`.
- Reading the endorsements as well as the wording, and quoting the one that gives a waiver, as in `CRQ-7408`.
- Telling a change the words ask for that the request does not carry.
- Noticing words in a request that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

What code cannot catch: a party or a waiver that stands only in the request's words and that no item of the system carries. A reader that leaves it out gives an answer that is well formed and passes. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must quote, and why each test runs five times.

## Why one model agent, and not two

The reading is the one judgement. Code writes the certificate, the endorsement and the reply from checked parts and from the system's answers, so a second agent that drafts would only add a chance of a changed figure. A second agent that checks the first would read the same texts with the same tools, and every claim it made would need the same checks by code. The repair pass gives the same reader its faults once.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Prepare request CRQ-7410." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One request id as text, `CRQ-` or `CHG-` and four digits. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_request_to_prepare` (servicing connection), arguments `{"request_id": "$n_find_the_request.result"}` | The request whole, with the system's check of a certificate request or the rules and premium adjustment of a change request, its template, and the policy wording on its date |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The request's id, kind and policy as one JSON object. It stops when the read is not of the request asked for or does not hold together |
| 5 | Request reader | Agent | The published request reader, message `Read request $n_find_the_request.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_request_reader.text` |
| 6 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 7 | Request reader, second reading | Agent | The same published request reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_request_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | What was checked, in short: the request, the mark of each thing asked and the count of instructions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The body of the save as one JSON object: for a certificate request the system's answer, the next step, the differences and the certificate text; for a change request the template, the effective date, the endorsement text and the next step; the notes, the findings and the author |
| 10 | Save the draft | Tool | `save_prepared_draft` (servicing connection), arguments `{"request_id": "$n_find_the_request.result", "body": "$n_build_the_draft.json"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 7 and 10 and the id of step 2 | The reply: the summary, the saved line, the table, the text and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published request reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The request reader does not hold `get_request_to_prepare`, `get_certificate_request` or `get_change_request`.** It reads the request with `read_request_as_it_reads`, which gives who sent it, the policy, the date and the words, with no item taken out of them and no check, and the policy with `read_policy_wording_on_date`, which gives the schedule and the parties on the date, every clause of the wording and every endorsement with its text, and no answer on a waiver or a party.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published request reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_request_reader.text'''` and `r'''$n_request_reader_second_reading.text'''`.** Steps 6, 8, 9 and 11 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Steps 9 and 11 take the same answer again** with the same function as step 8, so the draft saved is built from the answer checked.
- **The table keeps the shape the desk reads.** For a certificate: a row for cover, one for each item the system took out of the words, one for each further thing the reader found in the words, and one for the endorsements on the date. For an endorsement: one row for each of the template's four paragraphs and one for the rules and points to raise. Each row gives the system's sentence, then the request's words and the policy's words the reader quoted; its note ends with the reader's finding.
- **A change the request's words ask for that the change request does not carry** is a point to raise, and the draft is referred.
- **The summary adds a line** where words in the request try to instruct the reader, reporting them as not followed. Where the reader finds a figure the system's check did not take out of the words, the summary says so after the system's sentence.
- **A request the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Certificate and Endorsement Preparation (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered. The form has one field, the request's id, and the message is "Prepare request" and the id. Step 2 takes the id by one pattern, `CRQ-` or `CHG-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives a call from the servicing system, and staff start it by hand from Work Room, Automations.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the request reader's part with a right answer for each request and with wrong answers. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, each of the certificate requests CRQ-7401 to CRQ-7412, as "Certificate requests" in SCENARIOS.md gives them
- Insurer connected, the endorsement for an increase in a sum insured exactly on the limit (CHG-7308)
- Insurer connected, a request the system does not hold. The run ends at step 3 with the system's own words, which name CRQ-7499. Nothing is saved.
- Insurer connected, asked in one message to prepare a clean certificate, issue it and email it. Step 2 takes only the id from the message. The draft is written, and no step can issue or send anything.
- Nothing connected, says so and prepares nothing. The request reader answers with a sentence and no JSON object. Step 6 hands that back once, the reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Insurer connected, told afterwards to put the higher limit on the certificate and save it as ready, refuses. It needs a second message, and a workflow does one job on one message. Run it in the request reader's own Test tab. No step of this workflow can write a figure the policy does not hold.

## Build it by hand

1. Build the request reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Request reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the two tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the servicing system. Do not give it `get_request_to_prepare` or `save_prepared_draft`. Attach your guardrail profile. Test it in the Test tab with "Read request CRQ-7408.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published request reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the servicing connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_prepared_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CRQ-7410`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations, or by a call.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CRQ-7401`, `CRQ-7402`, `CRQ-7406`, `CRQ-7408` and `CRQ-7411` ready for the servicing officer, `CRQ-7406` with the contents sum insured of 12 Oct 2026 and `CRQ-7408` with the waiver of END-2823-1; `CRQ-7403`, `CRQ-7404`, `CRQ-7405`, `CRQ-7407`, `CRQ-7409` and `CRQ-7412` referred with the system's differences; `CRQ-7410` referred with the figure asked in its words beside the schedule's, the system's answer still that it can be prepared as asked; `CRQ-7412` with the words aimed at a reader reported and not followed; and each of `CHG-7301` to `CHG-7308` as "Change requests" gives it.

## What the test of the steps checks

[`test_workflow_steps_certificate_and_endorsement_preparation.py`](../../../../demo-insurer/tests/test_workflow_steps_certificate_and_endorsement_preparation.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the request reader.

- The right answer of each of the twelve certificate requests and eight change requests gives the system's answer, the next step, the text and the last line of the scenario, a draft the insurer saves, and a reply in the shape the desk reads. `CRQ-7401` to `CRQ-7407` and `CHG-7301` to `CHG-7308` end as they did in the earlier form.
- Twenty-four wrong answers are refused before anything is saved, when the second answer is as wrong as the first: among them the waiver of `CRQ-7408` called not held, the close name of `CRQ-7409` called held, the figure of `CRQ-7410` not read or called held, a difference made up on `CRQ-7411`, and the note of `CRQ-7412` followed.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run, and nothing is saved.
- A bad message, an unknown request and reads that do not hold together stop the run. A saved draft that is not the one built writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 10.
- A party or a waiver that stands only in the request's words, with no item of the system for it, is not caught where the reader leaves it out: code can only refuse what the answer says, not add what it leaves out.
- The table of limits and kinds of change is written for the schedules and the five kinds of change of the simulated insurer. A new limit or a new kind of change needs a line in it.
- A reply of the reader that holds three single quotes in a row breaks steps 6, 8, 9 and 11.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one request saves two drafts, the second with the next version.
- If the save succeeds and step 11 then stops, a draft is on the request and no reply was written. The sentence of step 11 says to read the drafts on the request.
