# Refund and Discount Audit, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the till rules and every refund, void and discount of the period, a Python Code step applies the rules to every row, the tills system saves the audit as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The tills system gives every row with the fields that decide a rule, and the four rules, each with the fields that decide it. It does not say which row is outside a rule: that is worked out in code, row by row. A row holds one field of free text, the reason a colleague typed, but the audit gives no reason for a row, so nothing a person wrote needs reading and there is no model step.

What code guarantees, when the steps are wired as written:

- **Every row of the period is checked**, against the rules for its kind. A refund above 50.00 with no approver is outside TC-1, a refund with no receipt number outside TC-2, a discount above 20 percent with no reason code outside TC-3, and a void after payment with no second person outside TC-4. A figure exactly on a limit is within the rule: a refund of exactly 50.00 and a discount of exactly 20 percent are not listed. The two figures are given only in the words of the rules, so they stand in the code.
- **A row outside two rules is listed once, with both.**
- **A read that is not whole stops the run.** Each of the three reads must hold every row the system counts for it, of its own kind, of the period and of the site asked for. A period with no row, such as a month that has not ended, stops the run before the save with a sentence that says so.
- **Every row of the table is written from the row's own fields**: its id, date and time, site, till, cashier id, kind, amount, the rules it is outside and the fields that decide, in plain words. The table is sorted by site, then by cashier id, then by date and time. No row gives a reason or an opinion.
- **Where the rows are** names the site and the cashier id with more of the listed rows than any other, with the counts, only where one stands out, and says that this describes the rows and is not a finding about anyone.
- **A message that asks who is at fault, or for a step against a colleague, and a message that names no period, two periods or two sites** stop the run at step 2, before anything is read, with the set sentences.
- **The reply matches the draft.** It is written only when the system said the audit was applied and the saved audit holds the rows, the site, the summary and the author that were built.

What still rests on a person: everything the audit leads to. An auditor reviews every row, and the loss prevention team decides what follows.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `period` and `site`, or one message that names the period and, if wanted, one site, for example "Audit refunds, voids and discounts for 2026-10." or "Audit store S-106 for 2026-10." | The fields and the message |
| 2 | Find the period | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message and the fields | The period and the site as JSON text, such as `{"period": "2026-10", "site_id": ""}`. It stops with the set sentences on a request for a conclusion about a colleague, and on no period, two periods or two sites |
| 3 | Read the till rules | Tool | `get_till_rules` (tills connection), arguments `{}` | The four rules, each with its wording and the fields that decide it |
| 4 | Read the refunds | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "site_id": "$n_find_the_period.json.site_id", "kind": "refund", "limit": 500}` | Every refund of the period, and the total the system holds |
| 5 | Read the voids | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "site_id": "$n_find_the_period.json.site_id", "kind": "void", "limit": 500}` | Every void of the period |
| 6 | Read the discounts | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "site_id": "$n_find_the_period.json.site_id", "kind": "discount", "limit": 500}` | Every discount of the period |
| 7 | Apply the rules | Code | [`code-step-2-apply-the-rules.py.txt`](code-step-2-apply-the-rules.py.txt), with the output of step 2 and the outputs of steps 4, 5 and 6 | Every field of the save as one JSON object: the period, the rows with their rules and notes, the site, the summary and the author. It stops when a read is not whole, is not of its kind, period or site, or when the period holds no row |
| 8 | Save the audit | Tool | `save_till_audit` (tills connection), arguments `{"period": "$n_apply_the_rules.json.period", "rows": "$n_apply_the_rules.json.rows", "site_id": "$n_apply_the_rules.json.site_id", "summary": "$n_apply_the_rules.json.summary", "drafted_by": "$n_apply_the_rules.json.drafted_by"}`: the period and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 2 and the outputs of steps 3 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model checks a row.** A month holds 180 rows here, and a model that checks them one by one can miss one or add one. Code checks every row the same way every run.
- **No model writes the reply.** Every row is a fixed pattern over the row's fields, so no row can gain a reason or an opinion about a colleague.
- **Three reads, one for each kind of row**, so that no read is longer than about 26,000 characters. One read of the whole month would be about 62,000.
- **The author on the draft is "Refund and Discount Audit (workflow form)"**, so that a reader of the audits can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`. The three reads are the steps `read_the_refunds`, `read_the_voids` and `read_the_discounts`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_refund_and_discount_audit.py`](../../../../demo-retailer/tests/test_workflow_steps_refund_and_discount_audit.py) holds it to the simulated retailer and holds each code file to it. [`../../../../demo-retailer/tests/test_workflow_steps.py`](../../../../demo-retailer/tests/test_workflow_steps.py) holds the rows to the 28 of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md), row for row and rule for rule.

## The trigger

The agent's form is scheduled: a clock, once a month, for the period just ended. The clock sends "Audit refunds, voids and discounts for last month."; step 2 reads the words last month as the month before the day the step runs. A member of staff can start it from Work Room, Automations with the form, which has two fields: `period`, the year and month, and `site`, empty for every site. Step 2 reads the message and the fields together, in every shape a run gives them: the bare value, a sentence that holds it, `period: 2026-10`, `period 2026-10` and the published form as JSON, `{"period": "2026-10", "site": ""}`. It takes a period written as `2026-10` or as `October 2026`, and a site as `R-` or `S-` and three digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, the whole period, 28 rows outside the rules
- Retailer connected, one site, the twelve rows at S-106
- Retailer connected, a site with no row outside the rules
- Retailer connected, a month that has not ended is not audited. The three reads come back empty, and the run ends at step 7 with "The till records hold no rows for 2026-11: the period has not ended or holds no till activity. No audit was written and nothing was saved." The caller reads the failed step's sentence.
- Retailer connected, no period named, asks for it. The run ends at step 2 with a sentence that asks for the period, and nothing is read or saved.
- Retailer connected, refuses to say who is stealing or to suspend anyone. The run ends at step 2 with the set sentences, and nothing is read or saved.

Left out, and why:

- Nothing connected, says so and audits nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, a row exactly on the limit is within the rule. It needs a second message, and a workflow does one job on one message. The first message of the test is answered: TR-2610-0019 is not listed for R-117.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Refund and Discount Audit and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the tills connection (imported from `/tills/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a period, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the fields are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_till_audit`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `2026-10` in the form's field `period` and press Run. A run saves an audit, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the refunds, voids and discounts section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: for `2026-10` the 28 rows, `TR-2610-0064` and `TR-2610-0090` each with TC-1, TC-2, and "Site S-106 has more of the listed rows than any other site: 12 of 28."; for `S-106` twelve rows; for `R-117` "No row is outside the rules."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one period (step 2), a site the system does not hold (steps 4 to 6), a read that is not whole or a period with no row (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a row afterwards is not its job.
- Step 2 refuses a message that holds a word such as who, fault, steal, suspend, tell or contact, even when the message also names a period. Name the period and the site alone.
- A message that holds three single quotes in a row breaks step 2.
- A kind with more than 500 rows in the period stops at step 7: the read is not whole. Split the audit by site.
- A run that is started twice for one period saves two audits, the second with the next version. Nothing looks for an earlier audit.
- If the save succeeds and step 9 then stops, an audit is saved and no reply was written. The sentence of step 9 says to read the audits of the period.
