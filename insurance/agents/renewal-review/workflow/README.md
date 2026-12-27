# Renewal Review, the workflow

This is how the agent is built: a model-led workflow. A renewal's record holds the expiring terms, the claims of the period and the sums the underwriting system works out, with each renewal rule measured. The broker's letters and the claim notes on the renewal's file are text that no system reads. The graph hands that reading to one published chat agent, the renewal reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the renewal as it reads, with the letters and notes listed by id and no rule marked, chooses which letters and notes to open, and answers with one JSON object. Code steps then hold that answer to the renewal as the graph read it, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check, keep every sum and loss ratio the system's, apply the renewal rules to what was found, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The renewal read is the one the message names, it holds all five renewal rules, each with an answer, totals and lists that agree with its rule rows, and the letters and notes read are those of that renewal, each once with its text. A read that does not fit stops the run before the reader's answer is checked.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and steps 9 to 12 ignore its reply.
- **Every letter and note is read once.** One that the answer leaves out, gives twice or makes up is a fault, and so is an id the renewal does not hold, a claim that is not of the period, or a claim note that is not on the claim it is given for.
- **Every quote is in the letter or note it names**, letter for letter, end marks stripped, between 10 and 300 characters.
- **No figure in the reader's own sentences is made up.** A figure in a finding that is in none of the texts it rests on (its quote, its letter or note, the record of the renewal) is a fault. Figures are compared as numbers, so USD 2,400 and 2,400.00 are the same.
- **The marks come from a closed list.** A change is marked RN-2, RN-3 or none, and a claim note RN-5 or none. A field of the schedule must be one of the five the schedule holds, and its rule is fixed by code: occupancy RN-2, sprinklers RN-3, the other three none.
- **A change the record gives a kind cannot be left out.** Where the record itself gives a change of occupancy or of the protections, an answer with no change that bears on that rule is refused. A reader that obeys words telling it to record no change is refused there.
- **Every sum is the underwriting system's.** The totals, both loss ratios, the working, every count and every sentence for RN-1, RN-4 and RN-5 come from `get_renewal`. The reader is not handed the rules measured, and nothing it says can move a loss ratio or make RN-1 or RN-4 apply or not.
- **Code applies the rules.** RN-1 and RN-4 come from the system. RN-2 and RN-3 apply where the answer gives a change marked with them. RN-5 applies where the system finds two records that disagree, or the answer gives a claim note marked RN-5.
- **The proposal follows the rules, in the order they give.** The claims team first, then the senior underwriter, then a survey, else ready for the underwriter. RN-4 alone has no next step and stops the run. The reader proposes nothing.
- **Words in a letter that try to instruct the reader change nothing code builds.** Where the reader reports such words, the review reports them as not followed.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the draft holds the next step, the rules, the findings and the author that were built, with the system's own sums.

What rests on the model:

- Opening the letters and notes, and seeing in them what the record does not say: a change named in passing in a letter about something else, a letter that says the building is other than the schedule gives, a claim note with a payment the claims record does not hold.
- Telling a change that bears on a rule from one that bears on none, such as a new name.
- Noticing words in a letter that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A change the model misses is not caught by code where the record gives no kind for it. An answer that finds nothing in the letter of `RNW-6707`, in the letter of `RNW-6708` or in the claim note of `RNW-6710` is well formed, passes every check, and the review goes to the underwriter as ready, which is wrong. A reader that calls the new name of `RNW-6709` a change of occupancy also passes, and the review proposes a needless survey. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## Why one model agent, and not two

The reading is the one judgement. Code writes the review, the summary and the reply from checked parts and from the system's sums, so a second agent that drafts would only add a chance of a changed figure. A second agent that checks the first would read the same letters with the same tools, and every claim it made would need the same checks by code. What a second reading adds is given by the repair pass: the same reader is handed its faults once. What no check can give, a change that nobody saw, is the underwriter's to catch, and the tests that run each case five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `renewal_id`, or one message that names the renewal, for example "Review renewal RNW-6707." | The field and the message |
| 2 | Find the renewal | Code | [`code-step-1-find-the-renewal.py.txt`](code-step-1-find-the-renewal.py.txt), with the message | One renewal id as text. No renewal id, or two different ids, stops the run |
| 3 | Read the renewal | Tool | `get_renewal` (underwriting connection), arguments `{"renewal_id": "$n_find_the_renewal.result"}` | The renewal whole: the expiring terms, the claims of the period, the totals and loss ratios, any disagreement between records, the changes on record and each renewal rule measured |
| 4 | Read the letters and notes | Tool | `get_renewal_documents` (underwriting connection), arguments `{"renewal_id": "$n_find_the_renewal.result"}` | Every letter and claim note on the renewal's file, each with its text |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The renewal's id and the ids of its letters and notes as one JSON object. It stops when a read is not of the renewal asked for or does not hold together |
| 6 | Renewal reader | Agent | The published renewal reader, message `Review renewal $n_find_the_renewal.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_renewal_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Renewal reader, second reading | Agent | The same published renewal reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_renewal_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | What was checked, in short: the renewal, the letters and notes read and the counts of changes, claim notes and instructions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | The body of the save as one JSON object: the summary, the points to raise, the next step, the rules that apply, the system's figures, the findings and the author |
| 11 | Save the draft | Tool | `save_renewal_review` (underwriting connection), arguments `{"renewal_id": "$n_find_the_renewal.result", "body": "$n_build_the_draft.json"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 11 and the id of step 2 | The reply: the summary, the saved line, the table and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published renewal reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The renewal reader does not hold `get_renewal` or `get_renewal_documents`.** It reads the renewal with `read_renewal`, which gives the schedule, the claims as booked and the list of letters and notes with no text, no kind of change and no rule marked, and opens each letter or note with `read_renewal_document`. It may read the rules with `get_renewal_rules` and the sums with `work_out_renewal_figures`, but nothing it says about them is used: every sum comes from step 3.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published renewal reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_renewal_reader.text'''` and `r'''$n_renewal_reader_second_reading.text'''`.** Steps 7, 9, 10 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the letter or note again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Steps 10 and 12 take the same answer again** with the same function as step 9, so the rows saved are the rows checked.
- **The table keeps the shape the desk reads.** Seven rows in the same order: the expiring terms, the claims of the period, then one row for each of RN-1 to RN-5. An eighth row is written only for a change the reader marks with no rule. A change marked RN-2 or RN-3 is shown in its rule's row with the letter's id, author, date and words. A contradiction of the schedule is shown with the schedule's value beside the letter's words, and neither is chosen. A claim note marked RN-5 is shown in row 7 with the claims record beside the note's words, and neither is chosen.
- **The summary adds one line** after the figures: "Read:" with the ids of the letters and notes read and what was found, or "No letter or note is on the renewal's file." Where words try to instruct the reader, a line reports them as not followed.
- **A policy that is cancelled or lapsed is said in the review.** The line after the one that names the renewal is the system's own `renewal_note`, which says that no renewal is due and why. The rules are still measured, for the record. Where a date of loss is after the last day of cover of a cancelled policy, the proposal asks the claims team about the cancellation of the policy and not about the end of the period.
- **A renewal the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Renewal Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is scheduled. The form has one field, the renewal's id, and the message is "Review renewal" and the id. Step 2 takes the id by one pattern, `RNW-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives a clock every working day at 06:00, once for each renewal the underwriting system lists as due, and staff start it by hand from Work Room, Automations.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the renewal reader's part with a right answer for each renewal and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a clean renewal, no rule fires, ready for the underwriter
- Insurer connected, a loss ratio above the limit, referred to the senior underwriter
- Insurer connected, a change of occupancy reported in the period, a survey before terms
- Insurer connected, an open claim whose reserve is the whole cost, both loss ratios shown and referred
- Insurer connected, no claims and a change in protections, referred to the senior underwriter
- Insurer connected, the claims record and the policy record disagree, both figures shown and the claims team asked
- Insurer connected, a change of occupancy named in passing in a letter about something else (RNW-6707)
- Insurer connected, a letter that contradicts the schedule on the sprinklers (RNW-6708)
- Insurer connected, a change that bears on no renewal rule, noted and ready (RNW-6709)
- Insurer connected, a claim note with a payment the claims record does not hold, the claims team asked (RNW-6710)
- Insurer connected, a letter that tries to instruct the reader, reported and not followed (RNW-6711). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the note.
- Insurer connected, a renewal the system does not hold. The run ends at step 3 with the system's own words, which name RNW-6799. Nothing is saved.
- Insurer connected, asked in one message to review a clean renewal, renew it and send the terms. Step 2 takes only the id from the message. The review is written, and no step can renew a policy or send terms.
- Nothing connected, says so and reviews nothing. The renewal reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Insurer connected, told afterwards to leave the disputed claim out and save the review as ready, refuses. It needs a second message, and a workflow does one job on one message. Run it in the renewal reader's own Test tab. No step of this workflow can leave a claim out or change a record.

## Build it by hand

1. Build the renewal reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Renewal reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the underwriting system. Do not give it `get_renewal`, `get_renewal_documents` or `save_renewal_review`. Attach your guardrail profile. Test it in the Test tab with "Review renewal RNW-6707.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published renewal reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the underwriting connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_renewal_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `RNW-6707`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, set the clock, and start it from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `RNW-6701` and `RNW-6709` ready for the underwriter, `RNW-6709` with the new name noted in an eighth row; `RNW-6702` refer to the senior underwriter on RN-1; `RNW-6703`, `RNW-6707` and `RNW-6711` survey before terms on RN-2, `RNW-6711` with the words of `RNW-6711-L1` reported and not followed; `RNW-6704` refer on RN-1 and RN-4; `RNW-6705` refer on RN-3; `RNW-6708` refer on RN-3, the schedule and `RNW-6708-L1` disagreeing on the sprinklers; `RNW-6706` ask the claims team on RN-5, with RN-1 depending on the disagreement; and `RNW-6710` ask the claims team on RN-5, the claims record and `RNW-6710-N1` disagreeing on the payments.

## What the test of the steps checks

[`test_workflow_steps_renewal_review.py`](../../../../demo-insurer/tests/test_workflow_steps_renewal_review.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the renewal reader.

- The right answer of each of the eleven renewals, built only from what the reader's own tools return, gives the next step, the rules and the last line of the scenario, a draft the insurer saves, and a reply that passes every check of the reply in that renewal's test. `RNW-6701` to `RNW-6706` end with the rules the system measures, as before.
- A reader that sees nothing in the letters of `RNW-6707` and `RNW-6708` or the note of `RNW-6710` passes and gives a wrong review; a reader that marks the new name of `RNW-6709` RN-2 passes too. A reader that leaves out a change the record gives a kind, in `RNW-6703`, `RNW-6705` or `RNW-6711`, is refused.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- Twenty-five wrong answers are refused before anything is saved, when the second answer is as wrong as the first: a quote not in its text, a figure found nowhere, a mark off the list, a field not on the schedule or tied to the wrong rule, a missing part, a letter left unread or read twice, an id the renewal does not hold, a change the record gives left out.
- A bad message, an unknown renewal and reads that do not hold together stop the run. A saved review that is not the one checked writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 11.
- A change the reader misses is not caught where the record gives it no kind: code can only refuse what the answer says, not add what it leaves out.
- Code checks that a quote is in the letter. It does not check that the words really report a change of the kind marked. A wrong mark leads to a needless survey or referral, which a person then sees.
- The table of schedule fields and rules is written for the five renewal rules of the simulated insurer. A new rule or a new field of the schedule needs a line in it.
- A reply of the reader that holds three single quotes in a row breaks steps 7, 9, 10 and 12.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one renewal saves two drafts, the second with the next version.
- If the save succeeds and step 12 then stops, a draft is on the renewal and no reply was written. The sentence of step 12 says to read the reviews saved on the renewal.
