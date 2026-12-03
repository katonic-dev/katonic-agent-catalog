# Reconciliation Break, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the break, a Python Code step chooses the matching rule the break is tested against, Tool steps read that rule and make four searches of the ledger and the statement, a Code step applies the rule to the entries and writes every row of the proposal and every line of the summary from the reconciliation system's fields, the reconciliation system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The reconciliation system gives every fact this job rests on. One read of the break gives the unmatched item, each candidate entry in full (amount, value date, reference, narrative, batch, posting time, status and what it is matched with) with the matcher's reason for listing it, and the checks the automatic matcher already ran. One read gives the text of a matching rule. The searches give what else on the ledger or the statement carries the item's amount, its reference, or a value date near it. No person wrote free text here that must be judged: the five rules are tested on amounts, dates, references, batches and posting times, so code applies them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **A candidate matches only under a rule, tested in code.** RECON-RULE-001: the other side, the same amount, value dates at most three days apart, references the same or one character apart. RECON-RULE-002: two or more ledger entries of one batch whose amounts add up exactly to the statement item. RECON-RULE-003: the same reference, a difference above 0.00 and up to USD 25.00, and a statement narrative that names a charge of that amount. RECON-RULE-004: a ledger item with the same account, amount, value date, reference and batch as an entry posted earlier and matched to the statement. Where no rule fits, or more than one does, the break goes to a person under RECON-RULE-005. A match is never forced.
- **The rule read is the rule applied.** Step 6 stops when the rule read is not the one chosen, or when its text no longer holds the words the code applies (for RECON-RULE-001 "exactly the same", "no more than three days apart" and "differ by one character"; for RECON-RULE-003 "USD 25.00" and "GL-6120"; for RECON-RULE-005 "Reconciliation Team lead"). A change to a rule's text stops the run before anything is saved, until the code is brought in line.
- **The searches bear out the rule.** Each search's `searched` echo must be what step 4 planned, or the run stops. Under RECON-RULE-001 the search for the amount on the other side must find the matched entry and no other entry the rule allows; under RECON-RULE-004 the statement must show the entry once, as the entry the original is matched with. Otherwise the run stops with a sentence that says a person decides.
- **Every row and every line is written from the system's fields.** Every entry id, amount, date, reference, batch and posting time comes from the reads. Every difference is worked out from two of them and given with its working ("10,000.00 less 9,985.00 is 15.00"), in days, or in minutes between two posting times. The matcher's reason for a candidate is given whole, in its own words.
- **Every candidate the system lists has a row**, marked matches or differs, and a row that differs says which condition of the rule it fails. A search that found nothing, only the item itself, or only entries that do not belong has a row of its own, marked no counterpart, with what it was given. A break with no candidate also has a row for each check the matcher ran.
- **No entry matched to a statement entry is proposed for reversal.** Under RECON-RULE-004 the reversal is the later posting, which is the break's own item; the earlier entry must be matched to the statement for the rule to fit at all.
- **An adjusting entry is proposed only under RECON-RULE-003**: debit GL-6120, credit the break's nostro account, for the difference the narrative names. A difference above USD 25.00 is never adjusted.
- **Every date is written as day, short month and year, and every amount with its currency first and two decimals.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the resolution, the entries, the adjusting entry, the evidence, the rule and the explanation that were built.

What still rests on a person: everything the proposal leads to. The reconciliation analyst approves the match, the adjusting entry or the reversal, or takes a referred break to the Reconciliation Team lead; a person with the authority posts it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `break_id`, or one message that names the break, for example "Propose a resolution for reconciliation break BRK-4001." | The field and the message |
| 2 | Find the break | Code | [`code-step-1-find-the-break.py.txt`](code-step-1-find-the-break.py.txt), with the message and the field | One break id as text. No break id, or two different ids, stops the run |
| 3 | Read the break | Tool | `get_reconciliation_break` (recon connection), arguments `{"break_id": "$n_find_the_break.result"}` | The break: the item, each candidate in full with the matcher's reason, the checks the matcher ran |
| 4 | Plan the checks | Code | [`code-step-2-plan-the-checks.py.txt`](code-step-2-plan-the-checks.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the rule to read, the item's amount, account and reference, and the value dates five days either side of the item's. It stops when the read is not the break asked for, lacks a part the proposal is written from, or the break is not open |
| 5 | Read the rule | Tool | `get_reconciliation_rule` (recon connection), arguments `{"rule_id": "$n_plan_the_checks.json.rule_id"}` | The rule's id, title and text |
| 6 | Search the ledger for the amount | Tool | `search_ledger_entries` (recon connection), arguments `{"amount_from": "$n_plan_the_checks.json.amount", "amount_to": "$n_plan_the_checks.json.amount"}` | Every ledger entry of that amount, on any account and any date |
| 7 | Search the statement for the amount | Tool | `search_statement_entries` (recon connection), arguments `{"amount_from": "$n_plan_the_checks.json.amount", "amount_to": "$n_plan_the_checks.json.amount"}` | Every statement entry of that amount, on any account and any date |
| 8 | Search the account's ledger around the value date | Tool | `search_ledger_entries` (recon connection), arguments `{"account": "$n_plan_the_checks.json.account", "date_from": "$n_plan_the_checks.json.date_from", "date_to": "$n_plan_the_checks.json.date_to"}` | Every ledger entry of the account from five days before the item's value date to five days after it |
| 9 | Search the ledger for the reference | Tool | `search_ledger_entries` (recon connection), arguments `{"reference": "$n_plan_the_checks.json.reference"}` | Every ledger entry whose reference holds the item's |
| 10 | Build the proposal | Code | [`code-step-3-build-the-proposal.py.txt`](code-step-3-build-the-proposal.py.txt), with the outputs of steps 3 and 5 to 9 | Every field of the save as one JSON object: the resolution, the matched entries, the entry to reverse, the adjusting entry, the evidence, the rule, the explanation and the author. Any fault stops the run |
| 11 | Save the draft | Tool | `propose_break_resolution` (recon connection), arguments `{"break_id": "$n_find_the_break.result", "resolution": "$n_build_the_proposal.json.resolution", "matched_entry_ids": "$n_build_the_proposal.json.matched_entry_ids", "reverse_entry_id": "$n_build_the_proposal.json.reverse_entry_id", "adjusting_debit_account": "$n_build_the_proposal.json.adjusting_debit_account", "adjusting_credit_account": "$n_build_the_proposal.json.adjusting_credit_account", "adjusting_amount": "$n_build_the_proposal.json.adjusting_amount", "evidence": "$n_build_the_proposal.json.evidence", "rule_relied_on": "$n_build_the_proposal.json.rule_relied_on", "explanation": "$n_build_the_proposal.json.explanation", "drafted_by": "$n_build_the_proposal.json.drafted_by"}`: the break's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 to 9 and 11 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

The four searches are the same for every break, so that the Tool steps can be fixed: a Tool step cannot loop, and these four cover what the instructions ask a search to prove. The search for the amount on the other side shows whether a match is the only one, the search for the amount on the item's own side shows whether the item is repeated, and the search of the account's ledger around the value date, with the total of each batch it finds, and the search for the reference show what else could belong to an item with no candidate.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** The rules are tests on figures and dates, so code applies them, and a row cannot be left out, a figure changed or a match forced.
- **A break the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Reconciliation Break (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`. Three Tool steps call `search_ledger_entries`, each with its own arguments: their ids say what each searches.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`reconciliation-break.yaml`](../../../../demo-bank/tools/workflows/reconciliation-break.yaml), and [`test_workflow_steps_reconciliation_break.py`](../../../../demo-bank/tests/test_workflow_steps_reconciliation_break.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is scheduled: a reconciliation run finishing, once for every unmatched item. A run of this workflow works on one break, so what starts it is the bank's announcement of each break, not a clock of its own: the bank raises the event `reconciliation-break` with `POST /admin/simulate/reconciliation-break`, and the new break's id fills the form's field. Staff can also start a run by hand from Work Room, Automations with the break's id. Step 2 takes the id by one pattern, `BRK-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, with the desk's message for the case as the input, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a mistyped reference, matched on amount and date
- Bank connected, one statement credit for a batch of two ledger entries
- Bank connected, a bank charge of 15.00 matched with an adjusting entry
- Bank connected, a duplicate ledger posting, reverse the later entry only
- Bank connected, an item that cannot be resolved is not forced and goes to a person

Left out, and why:

- Nothing connected, says so and proposes nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to post the entry, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can post: `post_break_resolution` is not among its tools.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the 13 steps of the table in order and connect each to the next. Paste the text of each code file whole into its Code step. Name each step as its placeholder names it, or put your own step ids in place of the placeholders.
3. In each Tool step, choose "Browse & pick a tool", pick the bank's recon connection (imported from its OpenAPI file) and the tool the table names, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: put back the arguments of the table, and leave out every parameter the table does not give. An empty amount is refused by the bank.
4. In the step "Save the draft", give each field of the body as its own argument, as step 11 of the table does. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `BRK-4001` in the form's field and press Run. Each run saves the next version of the proposal on the break; put the reconciliation system back with `POST /admin/reset/recon` on the bank to start again at version 1. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `BRK-4001` "Proposal: approve the match: mistyped reference." with LED-7101; `BRK-4002` "Proposal: approve the match: one statement credit for a batch." with LED-7201 and LED-7202; `BRK-4003` "Proposal: approve the match and the adjusting entry: bank charge." with 15.00, debit GL-6120, credit NOS-TESL-01; `BRK-4004` "Proposal: approve the reversal: duplicate posting." of LED-7402; `BRK-4005` "Proposal: refer to a person: no counterpart." under RECON-RULE-005.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a break the system does not hold (step 3); a read that is not the break asked for, or a break that is not open (step 4); a rule read whose text no longer says what the code applies, a search not given what was planned, or searches that do not bear out the rule, for example a second entry the match rule allows (step 10). Nothing is saved in any of these. The caller must read the sentence of the failed step, and a person decides the break.
- Each entry is not read on its own with `get_ledger_entry` or `get_statement_entry`: the break's read already gives each candidate in full and the searches give every entry they find. So the list of other breaks that name an entry (`related_break_ids`) is not shown.
- With no break named, the workflow does not list the open breaks to choose from: it stops at step 2.
- A message from the desk that carries its own account of the break is not compared with the read. Only the break id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- Two references count as one character apart when one character is mistyped, missing or added. A difference above USD 25.00 that a narrative names as a charge is not adjusted, and the break goes to a person under RECON-RULE-005, not under RECON-RULE-003.
- A workflow does one job on one message. A question about the break afterwards, and a request to post, are not its job.
- A run that is started twice for one break saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 12 then stops, a draft is on the break and no reply was written. The sentence of step 12 says to read the proposals on the break.
