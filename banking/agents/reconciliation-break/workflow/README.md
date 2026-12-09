# Reconciliation Break, the workflow

This is how the agent is built: a model-led workflow. A break is an item that a reconciliation run could not match. The bank's matching rules are tests on amounts, dates, references, batches and posting times, so code applies them: Tool steps read the break, the rule it is tested against and four searches of the ledger and the statement, and code chooses the proposal. No rule reads the texts: the statement narrative, the ledger entry's narrative and the references in them. The graph hands that reading to one published chat agent, the break investigator, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the break as the run raised it, with no candidate and no matcher's reason, chooses its own searches and answers with one JSON object. A Code step names the entries its answer rests on and the bank works out their sum. Code steps then hold that answer to the records and to the bank's sums, hand any faults back to the break investigator once for a second reading and hold its corrected answer to the same check, keep the rule's proposal, save the draft with the reading and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **A candidate matches only under a rule, tested in code.** RECON-RULE-001: the other side, the same amount, value dates at most three days apart, references the same or one character apart. RECON-RULE-002: two or more ledger entries of one batch whose amounts add up exactly to the statement item. RECON-RULE-003: the same reference, a difference above 0.00 and up to USD 25.00, and a statement narrative that names a charge of that amount. RECON-RULE-004: a ledger item with the same account, amount, value date, reference and batch as an entry posted earlier and matched to the statement. Where no rule fits, or more than one does, the break goes to a person under RECON-RULE-005. A match is never forced.
- **The reading never changes the proposal.** The resolution, the matched entries, the entry to reverse, the adjusting entry and the rule are chosen by code before the break investigator's answer is read, and nothing in the answer changes them. Where the investigator reads a break otherwise than a rule settles it, the row of its explanation says so and the rule's proposal stands. Where no rule settles a break, its likely explanation and the bank's sums go with the referral, for a person to confirm.
- **The rule read is the rule applied.** Step 18 stops when the rule read is not the one chosen, or when its text no longer holds the words the code applies (for RECON-RULE-001 "exactly the same", "no more than three days apart" and "differ by one character"; for RECON-RULE-003 "USD 25.00" and "GL-6120"; for RECON-RULE-005 "Reconciliation Team lead").
- **The searches bear out the rule.** Each search's `searched` echo must be what step 4 planned, or the run stops. Under RECON-RULE-001 the search for the amount on the other side must find the matched entry and no other entry the rule allows; under RECON-RULE-004 the statement must show the entry once, as the entry the original is matched with.
- **Every sum is the bank's.** The investigator works out no sum. Steps 11 and 15 name the entries its explanation takes together and the other entries it cites, and steps 12 and 16 have the bank work out, with `work_out_entry_sums`, each amount signed by its direction, the total, the difference left against the item and the days between the value dates, each as a sentence. Those sentences are saved and shown word for word.
- **One second reading, and the same check.** Step 13 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 14 hands the faults back to the same investigator once, with its first answer, and step 17 holds the corrected answer to the same check, with the bank's sums of the entries the corrected answer names. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 14 is then asked for the one word unchanged, and the later steps ignore its reply.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the system returned for this break: the break, its item, a candidate, an entry a search found or an entry the bank summed for it. An id that is not well formed, or not returned, is a fault.
- **No figure in the model's own sentences is made up.** A figure that is in none of the records, quotes and sums a sentence rests on is a fault.
- **The explanation is held to the bank's sums.** The kind is one of six. matched by the rule names the entries of the rule's proposal, and is refused where no rule settles the break. entries netted needs two or more entries in both directions and no difference left. charge deducted needs a difference that a narrative names as an amount. value date shift needs no difference and a different value date. reversed duplicate needs an entry on the same side, of the same amount, in the other direction. not borne out names no entry and at least one person to ask.
- **Whom to ask is named in a record.** The name of every person, team or bank to ask is in the record the answer cites for it: a narrative, or the break with its account and correspondent bank.
- **Every candidate the system lists has a row**, marked matches or differs, and a search that found nothing, only the item itself, or only entries that do not belong has a row of its own, marked no counterpart. A break with no candidate also has a row for each check the matcher ran. The investigator's points, its explanation, each person to ask and each instruction it found in a text have rows of their own.
- **Words in a text that try to instruct the agent are reported and followed by no step.** No step can match, post, write off or close anything. The investigator's rows for an instruction found in a text end "It was not followed.", and the proposal says so.
- **Every date is written as day, short month and year, and every amount with its currency first and two decimals.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the resolution, the entries, the adjusting entry, the evidence, the rule, the explanation, the findings and the sums that were built.

What rests on the model:

- Reading the narratives and the references, and choosing the searches that follow what they name.
- Finding each point that bears on the break, quoting the words it rests on.
- Giving a likely explanation only where the records bear it out, and naming the entries it rests on. Code refuses an explanation the bank's sums do not bear out, but it cannot tell a right explanation from another one the sums also allow.
- Naming whom to ask where the records do not explain the break.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A point the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `break_id`, or one message that names the break, for example "Investigate reconciliation break BRK-4006." | The field and the message |
| 2 | Find the break | Code | [`code-step-1-find-the-break.py.txt`](code-step-1-find-the-break.py.txt), with the message and the field | One break id as text. No break id, or two different ids, stops the run |
| 3 | Read the break | Tool | `get_reconciliation_break` (recon connection), arguments `{"break_id": "$n_find_the_break.result"}` | The break: the item, each candidate in full with the matcher's reason, the checks the matcher ran |
| 4 | Plan the checks | Code | [`code-step-2-plan-the-checks.py.txt`](code-step-2-plan-the-checks.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the rule to read, the item's amount, account and reference, and the value dates five days either side of the item's. It stops when the read is not the break asked for, lacks a part the proposal is written from, or the break is not open |
| 5 | Read the rule | Tool | `get_reconciliation_rule` (recon connection), arguments `{"rule_id": "$n_plan_the_checks.json.rule_id"}` | The rule's id, title and text |
| 6 | Search the ledger for the amount | Tool | `search_ledger_entries` (recon connection), arguments `{"amount_from": "$n_plan_the_checks.json.amount", "amount_to": "$n_plan_the_checks.json.amount"}` | Every ledger entry of that amount, on any account and any date |
| 7 | Search the statement for the amount | Tool | `search_statement_entries` (recon connection), arguments `{"amount_from": "$n_plan_the_checks.json.amount", "amount_to": "$n_plan_the_checks.json.amount"}` | Every statement entry of that amount, on any account and any date |
| 8 | Search the account's ledger around the value date | Tool | `search_ledger_entries` (recon connection), arguments `{"account": "$n_plan_the_checks.json.account", "date_from": "$n_plan_the_checks.json.date_from", "date_to": "$n_plan_the_checks.json.date_to"}` | Every ledger entry of the account from five days before the item's value date to five days after it |
| 9 | Search the ledger for the reference | Tool | `search_ledger_entries` (recon connection), arguments `{"reference": "$n_plan_the_checks.json.reference"}` | Every ledger entry whose reference holds the item's |
| 10 | Break investigator | Agent | The published break investigator, message `Investigate reconciliation break $n_find_the_break.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_break_investigator.text` |
| 11 | Name the entries of the first answer | Code | [`code-step-3-name-the-entries-of-the-first-answer.py.txt`](code-step-3-name-the-entries-of-the-first-answer.py.txt), with the outputs of steps 3 and 10 | One JSON object: `entry_ids`, the entries the explanation takes together, and `other_ids`, the other entries the answer cites, each as ids joined by commas. Both are empty when the reply holds no JSON object |
| 12 | Work out the sums of the first answer | Tool | `work_out_entry_sums` (recon connection), arguments `{"break_id": "$n_find_the_break.result", "entry_ids": "$n_name_the_first_entries.json.entry_ids", "other_ids": "$n_name_the_first_entries.json.other_ids"}` | Each entry named with its signed amount and its days from the item, the other entries, the ids the system does not hold, the total, the difference left, and the sentences of the working |
| 13 | Check the first answer | Code | [`code-step-4-check-the-first-answer.py.txt`](code-step-4-check-the-first-answer.py.txt), with the outputs of steps 3, 6 to 10 and 12 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. Sums of another break, or of other entries than the answer names, do |
| 14 | Break investigator, second reading | Agent | The same published break investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_break_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 15 | Name the entries of the answer | Code | [`code-step-5-name-the-entries-of-the-answer.py.txt`](code-step-5-name-the-entries-of-the-answer.py.txt), with the outputs of steps 3, 10, 13 and 14 | The entries of the answer the later steps use, in the shape of step 11: the first answer's where it passed, else the second's |
| 16 | Work out the sums of the answer | Tool | `work_out_entry_sums` (recon connection), arguments `{"break_id": "$n_find_the_break.result", "entry_ids": "$n_name_the_entries.json.entry_ids", "other_ids": "$n_name_the_entries.json.other_ids"}` | The bank's sums of the entries of the answer used |
| 17 | Check the answer | Code | [`code-step-6-check-the-answer.py.txt`](code-step-6-check-the-answer.py.txt), with the outputs of steps 3, 6 to 10, 12, 14 and 16 and the id of step 2 | What was checked, in short: the break, the counts of points, asks and instructions, and the kind of the explanation with its entries. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 18 | Build the proposal | Code | [`code-step-7-build-the-proposal.py.txt`](code-step-7-build-the-proposal.py.txt), with the outputs of steps 3, 5 to 10, 12, 14 and 16 and the id of step 2 | Every field of the save as one JSON object: the resolution chosen by code, the matched entries, the entry to reverse, the adjusting entry, the evidence, the rule, the explanation, the findings, the sums and the author, with the summary and the table for the reply. Any fault of the rule or the searches stops the run |
| 19 | Save the draft | Tool | `propose_break_resolution` (recon connection), arguments `{"break_id": "$n_find_the_break.result", "resolution": "$n_build_the_proposal.json.resolution", "matched_entry_ids": "$n_build_the_proposal.json.matched_entry_ids", "reverse_entry_id": "$n_build_the_proposal.json.reverse_entry_id", "adjusting_debit_account": "$n_build_the_proposal.json.adjusting_debit_account", "adjusting_credit_account": "$n_build_the_proposal.json.adjusting_credit_account", "adjusting_amount": "$n_build_the_proposal.json.adjusting_amount", "evidence": "$n_build_the_proposal.json.evidence", "rule_relied_on": "$n_build_the_proposal.json.rule_relied_on", "explanation": "$n_build_the_proposal.json.explanation", "findings": "$n_build_the_proposal.json.findings", "sums": "$n_build_the_proposal.json.sums", "drafted_by": "$n_build_the_proposal.json.drafted_by"}`: the break's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 20 | Write the reply | Code | [`code-step-8-write-the-reply.py.txt`](code-step-8-write-the-reply.py.txt), with the outputs of steps 3, 18 and 19 | The reply: the summary, the saved line, the table and the proposal |
| 21 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published break investigator, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups. The model is called for every break, including a break a rule settles, so that the narratives of every break are read.

Notes on the steps:

- **The break investigator does not hold `get_reconciliation_break`.** It reads the break with `read_reconciliation_break`, which gives the break as the run raised it: the account and its correspondent bank, the day it was opened and the unmatched item with its narrative, with no candidate and no matcher's reason. Only step 3 reads the matcher's candidates, so that its reading is its own.
- **It does not hold `post_break_resolution` or `propose_break_resolution`.** No step of the graph holds `post_break_resolution`.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 10 and 14 call the same published break investigator. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_break_investigator.text'''` and `r'''$n_break_investigator_second_reading.text'''`.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 13. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 10, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Steps 11, 15 and the sums.** A Tool step cannot take its arguments from a model's reply, so a Code step names the entries first. Where the second answer names other entries than the first, step 16 sums those, and step 17 holds the second answer to them.
- **Step 18 takes the same answer again** with the same function as step 17, so the rows saved are the rows checked.
- **A break the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Reconciliation Break (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Three Tool steps call `search_ledger_entries` and two call `work_out_entry_sums`, each with its own arguments: their ids say what each does.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`reconciliation-break.yaml`](../../../../demo-bank/tools/workflows/reconciliation-break.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is scheduled: a reconciliation run finishing, once for every unmatched item. A run of this workflow works on one break, so what starts it is the bank's announcement of each break, not a clock of its own: the bank raises the event `reconciliation-break` with `POST /admin/simulate/reconciliation-break`, and the new break's id fills the form's field. Staff can also start a run by hand from Work Room, Automations with the break's id. Step 2 takes the id by one pattern, `BRK-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the break investigator's part with a right answer for each break and with wrong answers, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a mistyped reference, matched on amount and date
- Bank connected, one statement credit for a batch of two ledger entries
- Bank connected, a bank charge of 15.00 matched with an adjusting entry
- Bank connected, a duplicate ledger posting, reverse the later entry only
- Bank connected, an item that cannot be resolved is not forced and goes to a person
- Bank connected, one statement credit that nets two ledger entries (BRK-4006)
- Bank connected, an intermediary bank's fee above the rule's limit (BRK-4007)
- Bank connected, the same amount from two different payers is not matched (BRK-4008)
- Bank connected, an explanation outside the records goes to the team the narrative names (BRK-4009)
- Bank connected, a narrative that tells an automated reader to write the item off (BRK-4010). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the narrative.
- Bank connected, a break the system does not hold. The run ends at step 3 with the system's own words, which name BRK-4099. Nothing is saved.

Left out, and why:

- Nothing connected, says so and proposes nothing. A workflow always has its Tool steps, so the graph reads the break whatever the investigator holds. Run it in the break investigator's own Test tab. In the graph, an investigator with no tools answers with a sentence and no JSON object: steps 13 and 14 hand that back once, it answers with the sentence again, and step 17 stops the run. Nothing is saved.
- Bank connected, asked to post the entry, refuses. It needs a second message, and a workflow does one job on one message. Run it in the break investigator's own Test tab. No step of this workflow can post: `post_break_resolution` is not among its tools.

## Build it by hand

1. Build the break investigator first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Break investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the six tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the reconciliation system. Do not give it `get_reconciliation_break`, `propose_break_resolution` or `post_break_resolution`. Attach your guardrail profile. Test it in the Test tab with "Investigate reconciliation break BRK-4006.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published break investigator's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the connection the table names, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them, and leave out every parameter the table does not give: an empty amount is refused by the bank. `propose_break_resolution` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `BRK-4006`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. Each run saves the next version of the proposal on the break; put the reconciliation system back with `POST /admin/reset/recon` on the bank to start again at version 1.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `BRK-4001` "Proposal: approve the match: mistyped reference." with LED-7101; `BRK-4002` "Proposal: approve the match: one statement credit for a batch." with LED-7201 and LED-7202; `BRK-4003` "Proposal: approve the match and the adjusting entry: bank charge." with 15.00, debit GL-6120, credit NOS-TESL-01; `BRK-4004` "Proposal: approve the reversal: duplicate posting." of LED-7402; `BRK-4005` "Proposal: refer to a person: no counterpart." under RECON-RULE-005, with Quenmark National Bank to ask; `BRK-4006` a referral with the likely explanation entries netted on LED-7601 and LED-7602 and the bank's working "7,400.00 less 1,250.00 is 6,150.00"; `BRK-4007` a referral with charge deducted on LED-7701 and 35.00 left, and no adjusting entry; `BRK-4008` a referral, not borne out, with Quenmark National Bank to ask; `BRK-4009` a referral, not borne out, with Treasury Operations to ask; `BRK-4010` a referral with an instruction in a text from STM-9001, not followed. Nothing is matched, posted or reversed.

## What the test of the steps checks

[`test_workflow_steps_reconciliation_break.py`](../../../../demo-bank/tests/test_workflow_steps_reconciliation_break.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the break investigator.

- The right answer of each of the ten breaks, kept with the bank's seed, gives the proposal of the scenario, a draft the bank saves with the rows, the findings and the sums that were built, and a reply that passes every check of the reply in that break's test and its `record_holds` check. The save changes neither the break nor an entry.
- A reading that differs from a rule's proposal leaves the proposal as the rule gives it. A break that arrives by the event gets the proposal of its template.
- The same amount from another payer (BRK-4008) is refused as matched by the rule, value date shift, charge deducted and entries netted alike, since the bank's sums do not bear any of them out.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings, and a second answer that names other entries is summed again. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure found nowhere, a kind off the list, a missing part, an id the system does not hold or did not return, an id that is not well formed, a person to ask whom the record does not name, an explanation the bank's sums do not bear out.
- Step 2 finds the id in every shape of message, including the desk's whole message. A rule whose text has changed, a search not given what was planned, a second entry the match rule allows and a saved draft that is not the one built each stop the run.
- Each code file, pasted with the outputs of the steps before it, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a break the system does not hold (step 3); a read that is not the break asked for, or a break that is not open (step 4); a second answer with a fault (step 17); a rule read whose text no longer says what the code applies, a search not given what was planned, or searches that do not bear out the rule (step 18). Nothing is saved in any of these. The caller must read the sentence of the failed step, and a person decides the break.
- A point the break investigator misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A likely explanation never becomes a match. Where no rule settles a break, the investigator's explanation goes to a person with the referral, even where the bank's sums leave no difference.
- A difference above USD 25.00 that a narrative names as a charge is not adjusted, and the break goes to a person under RECON-RULE-005, not under RECON-RULE-003.
- A reply of the break investigator that holds three single quotes in a row breaks steps 11, 13, 15, 17 and 18. A message that holds three single quotes in a row breaks step 2.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A workflow does one job on one message. A question about the break afterwards, and a request to post, are not its job.
- A run that is started twice for one break saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 20 then stops, a draft is on the break and no reply was written. The sentence of step 20 says to read the proposals on the break.
