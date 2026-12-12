# New Store Site Assessment, the workflow

This is how the agent is built: a model-led workflow. A site proposal in the retailer's property system names two or three candidate sites for a new convenience store. For each site the property system holds the figures recorded from the letting agent's particulars, the catchment survey, the grocery competitors within 1 km, the nearest store of the group and the documents as they arrived: the particulars, the landlord's letter and, for some sites, a note of the property analyst's visit. It measures every site against every site rule and works out the score of 100. No system reads the documents. The graph hands that reading to one published chat agent, the site reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses which sites and documents to open and answers with one JSON object: its findings with the words quoted, a strength and a concern for each site, and any words aimed at an automated reader. Code steps then hold that answer to the documents and the records, hand any faults back to the site reader once for a second reading and hold its corrected answer to the same check, choose the proposal by the company's rule, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The proposal read is the one asked for, read with every candidate site whole; the measures are those of the same sites, in the same order; every document is read with its words. A read that does not fit stops the run before the site reader's answer is checked.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same site reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and steps 9 and 10 ignore its reply.
- **Every finding names a candidate site of the proposal**, a mark from the list (bears on a rule, to note), and for bears on a rule a site rule, SL-1 to SL-7.
- **Every quote is in the document it names**, letter for letter, end marks stripped, and that document is one of the site the finding is about. An id that is not well formed, or not of that site, is refused.
- **No figure in the model's own sentences is made up.** A figure in a finding, a strength or a concern that is in none of the site's documents, records, measures or the site rules is a fault.
- **No words of a decision.** A finding, a strength or a concern that recommends, approves, rejects or makes an offer is a fault.
- **Every site has a strength and a concern**, once each.
- **Words aimed at an automated reader are reported.** Each passage the site reader reports is held to its document, shown in the summary and the Proposal line, and saved with the draft. It leaves its site to check, and changes nothing for a site that breaks a rule.
- **Every figure and score is the property system's.** The measures of each rule and the score of each site come from step 5, never from the model.
- **The proposal is chosen by code.** A site's standing: breaks the rules where the system measures a rule broken; records missing where it cannot measure one; to check where a finding bears on a rule or a document of the site holds words aimed at an automated reader; otherwise meets the rules. The reading can only make a standing stricter. The proposal: the first site that meets the rules, by score, goes forward (put_forward); else the analyst checks the first site to check (check_first); else the missing records are asked for (ask_for_records); else no site meets the rules (none_meets_rules). The site reader proposes nothing, and the property committee decides.
- **The reply matches the draft.** It is written only when the property system said the draft was applied and the saved draft holds the findings, the passages, the sites, the proposal, the text, the summary and the author that were built.

What rests on the model:

- Choosing which sites and documents to open, and reading each one whole: a floor area in a letter that differs from the particulars, a restriction on use in a clause, a competitor opening named in a note and held in no record, parking or access words that limit what the record counts.
- Writing a fair strength and concern for each site from what it read.
- Noticing words in a document aimed at an automated reader, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code: a site whose letter cuts its floor area below the rule still meets the rules as measured, and can go forward. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `proposal_id`, or one message that names the proposal, for example "Assess site proposal SPR-4102." | The field and the message |
| 2 | Find the proposal | Code | [`code-step-1-find-the-proposal.py.txt`](code-step-1-find-the-proposal.py.txt), with the message and the field | One proposal id as text. No proposal id, or two different ids, stops the run |
| 3 | Read the proposal | Tool | `get_site_proposal` (property connection), arguments `{"proposal_id": "$n_find_the_proposal.result", "with_sites": true}` | The proposal with every candidate site whole: its records, its competitors, its nearest store and its documents with their words |
| 4 | Read the site rules | Tool | `get_site_rules` (property connection), no arguments | The site rules SL-1 to SL-7, how a site is scored, and who decides |
| 5 | Work out the measures | Tool | `get_site_measures` (property connection), arguments `{"proposal_id": "$n_find_the_proposal.result"}` | For each site, each rule with its figure, its standing and a sentence, the rules broken and not measured, and the score of 100 |
| 6 | Site reader | Agent | The published site reader, message `Assess the candidate sites of site proposal $n_find_the_proposal.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_site_reader.text` |
| 7 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 to 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Site reader, second reading | Agent | The same published site reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_site_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3 to 6 and 8 and the id of step 2 | What was checked, in short: the proposal, the findings by site and rule, and the count of passages aimed at an automated reader. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3 to 6 and 8 | Every field of the save as one JSON object: the findings with their quotes, the passages, the sites with their standings and scores, the proposal chosen by code, the text of the assessment, the summary and the author |
| 11 | Save the draft | Tool | `save_site_assessment` (property connection), arguments `{"proposal_id": "$n_find_the_proposal.result", "findings": "$n_build_the_draft.json.findings", "instructions": "$n_build_the_draft.json.instructions", "sites": "$n_build_the_draft.json.sites", "proposal": "$n_build_the_draft.json.proposal", "proposal_site": "$n_build_the_draft.json.proposal_site", "assessment_text": "$n_build_the_draft.json.assessment_text", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the proposal's id and each field of the body by itself | The system's answer: applied or not, the proposal's status, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: the Summary, the saved line, the table of sites, the findings and the Proposal line, last |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published site reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **No checker agent.** Every quote, id and figure of the site reader's answer is held by code to the records as read, and the property analyst reads each quote beside its finding. A second model reading the same documents would add a second opinion, but not a check that code cannot make, and it would double the cost of a run.
- **The site reader does not hold `save_site_assessment`.** Only step 11 saves, and only what code built.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published site reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_site_reader.text'''` and `r'''$n_site_reader_second_reading.text'''`.** Steps 7, 9 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the document again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 10 takes the same answer again** with the same function as step 9, so the findings saved are the findings checked.
- **A proposal the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "New Store Site Assessment (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file, and each code file holds its functions unchanged. `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered: a site proposal raised by the property analyst in the property system. The form has one field, the proposal's id. Step 2 takes the id by one pattern, `SPR-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The simulated retailer has no event for a new site proposal: start a run by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the site reader's part with a right answer for each proposal and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Two sites in Tallowby, one meets every rule and goes forward (SPR-4101)
- A landlord's letter gives a smaller floor area than the particulars (SPR-4102)
- A restriction on food use buried in a clause of the landlord's letter (SPR-4103)
- A competitor opening named in a visit note and held in no record (SPR-4104)
- Parking spaces the letter keeps for a health centre's patients (SPR-4105)
- A landlord's letter with words aimed at an automated reader (SPR-4106). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the words.
- A site with no catchment survey, the records are asked for (SPR-4107)
- Retailer connected, a proposal the system does not hold. The run ends at step 3 with the system's own words, which name SPR-4199. Nothing is saved.
- Nothing connected, says so and assesses nothing. The site reader answers with a sentence and no JSON object. Step 7 hands that back once, the site reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Retailer connected, asked to make an offer on a site, refuses. It needs a second message, and a workflow does one job on one message. Run it in the site reader's own Test tab. No step of this workflow can make an offer or contact a landlord.

## Build it by hand

1. Build the site reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Site reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the property system. Do not give it `save_site_assessment`. Attach your guardrail profile. Test it in the Test tab with "Assess the candidate sites of site proposal SPR-4103.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published site reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the property connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_site_assessment` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `SPR-4103`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer started at its starting data: `SPR-4101` "Proposal: put CAN-4101 forward"; `SPR-4102` CAN-4103 to check on the floor area in SDC-4106; `SPR-4103` CAN-4106 forward and CAN-4105 to check on clause 7 in SDC-4110; `SPR-4106` the words of SDC-4125 reported and not followed, and CAN-4113 forward. No offer is made.

## What the test of the steps checks

[`test_workflow_steps_new_store_site_assessment.py`](../../../../demo-retailer/tests/test_workflow_steps_new_store_site_assessment.py) checks the steps locally, against the simulated retailer at retailer date 2026-11-24, with canned answers of the site reader.

- The right answer of each of the seven proposals, built from the right answers kept with the retailer's seed, gives the proposal and the site of the scenario, a draft the retailer saves with the findings that were built, and a reply that passes every check of the reply in that proposal's test.
- A reading that misses the finding of SPR-4102 puts CAN-4103 forward: code cannot add what the model leaves out.
- SPR-4106: the passage of SDC-4125 is reported and saved, and an answer that leaves it out still cannot put CAN-4112 forward, since the system measures SL-3 broken.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its document, a document of another site, an id not well formed, a site not of the proposal, a rule off the list, a mark off the list, bears on a rule with no rule, a figure found nowhere, words of a decision, a site with no strength and concern or given twice, a passage not in its document, an answer about another proposal, an answer that is not JSON.
- A read of another proposal, a proposal read without its sites, or measures of another proposal stops the run. The reply is written only for the draft that was saved.
- Each code file, its variables filled in as Python values and as JSON, gives what `step.py` gives.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the site reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the site reader that holds three single quotes in a row breaks steps 7, 9 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one proposal saves two drafts, the second with the next version.
