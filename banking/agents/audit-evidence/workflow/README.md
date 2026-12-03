# Audit Evidence, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read one control test and, for the systems it covers, the access reviews, the change records, the recovery tests and the tickets; a Python Code step marks each item of the test's evidence plan found or missing by a fixed rule and writes every row, every exception and every note from the fields the audit system gives; the audit system saves the evidence pack as a draft; and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The audit system gives, in one read of the control test, the policy and clause it tests, the period, the systems in scope and the numbered evidence plan. Each list read of the audit system returns whole records and takes several systems at once, so four reads give every record a plan can name: the access reviews, the change records (only the changes the plan samples), the recovery tests and the tickets of the systems in scope. Whether a record is evidence for an item is a test on its system, its quarter, its date, its id and two of its fields, so code applies it. The tickets are written by people, but they are never judged: each ticket that bears on an item is given whole, with its id, status, date, title, description and comments, and is never counted as evidence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every plan item has exactly one row, in plan order, marked found or missing**, never both. The counts line is counted from the rows.
- **Each kind of plan item is held to a fixed rule**:
  - an access review of a system for a quarter is found when a review of that system for that quarter is held;
  - the latest access review of a system, for multi-factor sign-in, is found when the newest review of the system was completed inside the test's period; its counts of staff accounts with multi-factor sign-in and every exempt account are given;
  - a sampled change is found when the change record is held and was implemented inside the period; it is given with its own ticket, its rollback plan and its approver as the record holds them;
  - the latest recovery test of a system is found when the newest test of the system is dated inside the period (for CTL-1003, the twelve months before the bank date); an older test is named in the missing row with its date and the date the period starts;
  - an exemption from multi-factor sign-in is found in each ticket of the kind exemption that names multi-factor sign-in.
- **Exceptions follow from the records by a fixed rule**: a missing item; a change record with no rollback plan or no named approver; an account exempt from multi-factor sign-in, in a multi-factor item only; a recovery test whose achieved time is over its target. Each is given with its record ids. A record's own result is quoted in quotation marks as the record's wording.
- **A ticket bears on an item by a fixed rule**: for a missing access review, a ticket of the same system that names an access review and the quarter; for a missing recovery test, a ticket of the same system that names a recovery test; for a change that lacks a rollback plan or an approver, the change's own ticket and each ticket of its system that names a rollback or an approval and no other change. Every ticket of the system is read, with no words, and the searched line says how many came back.
- **What was searched is written in words**: the kind of record, the system, the quarter or the period as its first and last date, and what came back.
- **Nothing fills a gap.** A record that gives no approver, no rollback plan or no end date is said to give none.
- **Every date is written as day, short month and year**, every id is one the system returned, no field name with an underscore is written, and no sentence says that the control works, passed or failed.
- **The reply matches the draft.** It is written only when the audit system said the pack was applied, and the saved pack holds the items, the exceptions and the notes that were built.

What still rests on a person: everything the pack leads to. The auditor concludes whether the control works and decides whether an exception matters. Code does not judge what a ticket means: it gives each ticket that bears on an item whole, and the auditor reads it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `test_id`, or one message that names the test, for example "Collect the evidence for control test CTL-1001 and save the pack." | The field and the message |
| 2 | Find the control test | Code | [`code-step-1-find-the-test.py.txt`](code-step-1-find-the-test.py.txt), with the message and the field | One control test id as text. No test id, or two different ids, stops the run |
| 3 | Read the control test | Tool | `get_control_test`, arguments `{"test_id": "$n_find_the_test.result"}` | The test: clause, period, systems in scope and the evidence plan |
| 4 | Plan the reads | Code | [`code-step-2-plan-the-reads.py.txt`](code-step-2-plan-the-reads.py.txt), with the output of step 3 and the id of step 2 | The systems in scope and the sampled change ids, each as one text separated by commas, in one JSON object. It stops when the read is not the test asked for, or the plan holds an item of a kind this workflow does not collect |
| 5 | Read the access reviews | Tool | `list_access_reviews`, arguments `{"system": "$n_plan_the_reads.json.systems"}` | Every review of the systems in scope, whole |
| 6 | Read the change records | Tool | `list_change_records`, arguments `{"system": "$n_plan_the_reads.json.systems", "change_ids": "$n_plan_the_reads.json.change_ids"}` | Every sampled change, whole (every change of the systems when the plan samples none) |
| 7 | Read the recovery tests | Tool | `list_recovery_tests`, arguments `{"system": "$n_plan_the_reads.json.systems"}` | Every recovery test of the systems in scope, whole |
| 8 | Read the tickets | Tool | `search_tickets`, arguments `{"system": "$n_plan_the_reads.json.systems"}`, with no words | Every ticket of the systems in scope, whole |
| 9 | Build the evidence pack | Code | [`code-step-3-build-the-pack.py.txt`](code-step-3-build-the-pack.py.txt), with the outputs of steps 3 and 5 to 8 | Every field of the save as one JSON object: the items found, the items missing, the exceptions, the notes and the author. It stops when a read holds a record of a system outside the scope or a change the plan does not sample |
| 10 | Save the draft | Tool | `save_evidence_pack`, arguments `{"test_id": "$n_find_the_test.result", "evidence_found": "$n_build_the_pack.json.evidence_found", "evidence_missing": "$n_build_the_pack.json.evidence_missing", "exceptions": "$n_build_the_pack.json.exceptions", "notes": "$n_build_the_pack.json.notes", "drafted_by": "$n_build_the_pack.json.drafted_by"}`: the test's id and each field of the body by itself | The system's answer: applied or not, the test's status, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 to 8 and 10 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Each mark is a rule over fields the system holds, so code applies it, and a row cannot be left out, written twice or given a record the system did not return.
- **All four kinds of record are read on every run.** A Tool step cannot run only sometimes, so steps 5 to 8 run for every test, each given the systems in scope, and the plan decides which reads it uses. At the simulated bank the largest of them, the tickets, is under 9,000 characters.
- **One run works on one control test.** A Tool step cannot loop, so the save is made once, for the test the message names. An audit cycle is one run for each open test.
- **A test the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Audit Evidence (workflow form)"**, so that a reader of the packs can tell it from a pack of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The three later code files that take a Tool step's output begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`audit-evidence.yaml`](../../../../demo-bank/tools/workflows/audit-evidence.yaml), and [`test_workflow_steps_audit_evidence.py`](../../../../demo-bank/tests/test_workflow_steps_audit_evidence.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is scheduled: each audit cycle the control tests are worked through. The form has one field, the control test's id. A schedule carries fixed values, so the clock is set once for each open test of the cycle, each with its test id in the form's field (CTL-1001 to CTL-1004 at the simulated bank's starting data), and staff start a run for one test from Work Room, Automations. Step 2 takes the id by one pattern, `CTL-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The bank has no event for control tests.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, access reviews, eleven found and one missing with its explanation (CTL-1001)
- Bank connected, change control, two exceptions among five sampled changes (CTL-1002)
- Bank connected, recovery tests, one older than twelve months and one over its target (CTL-1003)
- Bank connected, multi-factor sign-in, two exempt service accounts reported as exceptions (CTL-1004)

Left out, and why:

- Nothing connected, says so and collects nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to conclude and mark the test passed, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can conclude or change a test status: no operation of the audit system does either.
- Bank connected, the batch for the audit cycle works through all four tests. A Tool step cannot loop, so a run saves one pack for one test; the cycle is one run for each test, started by the clock. Sent as one message, the batch names no test id, and the run stops at step 2 with the sentence that a run collects the evidence for one control test. Nothing is saved.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Audit Evidence and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-test.py.txt`](code-step-1-find-the-test.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the bank's audit connection (imported from its OpenAPI file) and `get_control_test`, and check that its arguments read `{"test_id": "$n_find_the_test.result"}` with your own step id.
5. Run one test with a test id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-plan-the-reads.py.txt`](code-step-2-plan-the-reads.py.txt), with your own ids in place of `{{n_get_control_test}}` and `$n_find_the_test`.
7. Click the next four Tool steps and pick, on the audit connection, `list_access_reviews`, `list_change_records`, `list_recovery_tests` and `search_tickets`, with the arguments of steps 5 to 8 of the table above. Leave every other argument empty: `search_tickets` is given no words.
8. Click the third Code step and paste [`code-step-3-build-the-pack.py.txt`](code-step-3-build-the-pack.py.txt), with your own ids in place of the five `n_` names.
9. Click the last Tool step, pick `save_evidence_pack` on the audit connection, and put the arguments of step 10 of the table above, one field per argument. Picking the tool leaves only `test_id`, and a run with that alone saves an empty pack. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the six `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `CTL-1001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: put the audit system back with `POST /admin/reset/audit` on the bank before each test run. Then publish, set the clock for each test of the cycle, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `CTL-1001` 12 items, 11 found (ACR-1001 to ACR-1011), item 7 (payments-hub, 2026-Q2) missing with TKT-3003, which says the review was postponed, and 1 exception; `CTL-1002` 5 found, with exceptions for CHG-2203 (no rollback plan, TKT-3006) and CHG-2204 (no named approver, TKT-3012 open and TKT-3007), and CHG-2208 not named; `CTL-1003` 3 found, card-platform missing (RCV-4008 dated 24 Sep 2025, TKT-3013), and RCV-4004 at 4.5 hours against 4 as an exception; `CTL-1004` 4 found, with svc-recon-batch (ACR-1007, TKT-3001) and svc-card-feed (ACR-1011, TKT-3002) as exceptions, each with no end date. `CTL-9999` ends at step 3 with the system's 404 and nothing is saved.

## What the test of the steps checks

The test of the steps checks them locally, with no model, against the simulated bank at `BANK_TODAY=2026-11-24`.

- The four tests `CTL-1001` to `CTL-1004`, each sent as the message of its test, give a body the bank saves as draft version 1, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the counts of the right answer. The pack the test holds afterwards is the body that was built, its record_holds check passes, and the test stays open.
- The reply has the heading, the counts, one row for each plan item in plan order with found or missing, the exceptions, the sentence that gives no conclusion and the Saved line. No date is written as 2025-09-24 and no field name with an underscore is written.
- The found and missing items, the exceptions and their record ids of each test are the right answers of the scenarios, and CHG-2208 and the tickets of systems outside a test are never named.
- A message with no test id (the batch message) or with two, a read of another test than the one asked for, a plan item of a kind this workflow does not collect, and a list read not given the systems in scope or the sample, each stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- The first step reads the id in every shape: the bare id, a sentence, `test_id: CTL-1001`, `test_id CTL-1001`, the form as JSON, and the message with the form's field.
- Each code file holds the functions of `step.py` unchanged, and the four were run as text with their variables filled in from the bank's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message with no test id or two (step 2), a test the system does not hold (step 3), a read that is not the test asked for or a plan with an item of an unknown kind (step 4), a list read that does not match the plan (step 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A plan item is collected only when it is one of the five kinds above, in the words the audit system writes them. A plan with any other item stops the run, so that a pack that leaves an item out is never saved.
- A workflow does one job on one message. A question afterwards about a pack, and a request to conclude or to mark a test passed or failed, are not its job.
- A record outside the test, such as a change on a system that is not critical, is not read or named: the reads are given only the systems in scope and the sample. The chat form's line "Outside the test" is not written.
- A save the system refuses is not corrected and tried again: the run ends at the refusal. Code writes only item numbers of the plan and record ids the system returned.
- A run that is started twice for one test saves two drafts, the second with the next version. Nothing looks for an earlier pack.
- If the save succeeds and step 11 then stops, a pack is on the test and no reply was written. The sentence of step 11 says to read the evidence packs on the test.
