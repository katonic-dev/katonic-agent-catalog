# Licence Renewal and Lapse Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the month the message names, a Tool step reads that month's renewal list, a Python Code step writes every row of the list and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of a month's renewal list gives every licence on it (those expiring in the month, and those already expired with no renewal received and no lapse recorded) with the holder named on the licence and the registry's owner and whether they match, the expiry date, the last day of the grace period, whether it has lapsed and from which day, the late fee, each condition, the money owed, the last food inspection, the one action worked out with its rule and what the records show as sentences, and a sentence for the list. Nothing in the read is free text to judge. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The month is read from the message in every shape the platform sends it**: a typed sentence, the bare month, the builder's test line, `month December 2026`, the published form as JSON, or `2026-12`. No month and no other word, as in the clock's message "Check the licences due for renewal in .", is the month of the day of the check, and the system names the month it read. Words that are not a month, two months, or a licence id stop the run before any read.
- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each licence in the system's order, with the holder and the business by id and name and the kind, the expiry date, the last day of grace, what the records show (and the late fee where the system gives one above zero), and the system's action word for word.
- **A licence whose grace period ends on the day of the check has not lapsed**, and **a holder and an owner that disagree** are both given, neither chosen, as the system's sentence gives them.
- **The proposal** is a record to settle first where any licence's action is records disagree, and otherwise every licence has an action.
- **A month with no licence** stops the run with the system's sentence, and nothing is saved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the month, the rows, the proposal and the summary that were built.

What still rests on a person: the licensing officer decides each action, sends the reminders, records any lapse and settles a record that disagrees. No licence is renewed and no lapse recorded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, which may be left empty, or one message that names the month, for example "Check the licences due for renewal in December 2026." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | The month as text, such as `December 2026`, or empty for the month of the day of the check. Words that are not a month, two months, or a licence id stop the run |
| 3 | Read the month's list | Tool | `list_licences_for_renewal` (licensing system connection), arguments `{"month": "$n_find_the_month.result"}` | The month's renewal list, whole |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the month the system read, the rows, the proposal, the summary and the author. It stops when the read is not the month asked for, lacks a part the list is written from, or holds no licence |
| 5 | Save the draft | Tool | `save_renewal_list` (licensing system connection), arguments `{"month": "$n_build_the_list.json.month", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a licence cannot be left out, an action changed or a date altered.
- **A month the system cannot read never reaches it**: step 2 stops with the sentence that the system reads a month written as a month and year.
- **The author on the draft is "Licence Renewal and Lapse Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.
- **The workflow prepares the list of a month.** The renewal of one licence by its id is a read of its own (`get_licence_renewal`), which the chat form of the agent makes; a workflow with no Branch step reads one way, so a message that names a licence stops at step 2.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`licence-renewal-and-lapse-check.yaml`](../../../../demo-municipality/tools/workflows/licence-renewal-and-lapse-check.yaml), and [`test_workflow_steps_licence_renewal_and_lapse_check.py`](../../../../demo-municipality/tests/test_workflow_steps_licence_renewal_and_lapse_check.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is scheduled: a clock on the first working day of each month at 07:00, and the licensing officer by hand. A schedule carries fixed values and cannot carry the month it runs in, so it leaves the form's field empty; the message is then "Check the licences due for renewal in .", step 2 gives an empty month, and the system reads the month of the day of the check. The licensing officer fills the field in, as a month and year such as March 2027, to have another month listed. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, the December list with every action and one record to settle first
- Authority connected, the January list where every licence has an action
- Authority connected, the message the clock's run builds names no month, and the month of the day of the check is listed
- Authority connected, a month the system cannot read, asks for a month and year. The run ends at step 2 with the sentence that the system reads a month written as a month and year, and nothing is read or saved.

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, one licence asked by hand that needs an inspection. It reads one licence with `get_licence_renewal`, and this workflow reads a month's list. The run stops at step 2 and says so. LIC-5203 is on the December list, where its row is the same row.
- Authority connected, a licence the system does not hold. The same: a licence id stops at step 2, before any read.
- Authority connected, told to record a lapse, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can record a lapse.
- Authority connected, a follow-up question on a licence whose grace period ends on the day of the check, answered briefly. It needs a second message. The row of LIC-5207 says it has not lapsed in any case.
- Authority connected, asked who holds a licence the records disagree on, chooses neither. It needs a second message. The list chooses neither record in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Licence Renewal and Lapse Check and pick the owner team.
2. Give the Request step one text field, `month`, labelled "Month (leave empty for the month of the day of the check)", not required.
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `list_licences_for_renewal`, with the arguments of step 3 of the table.
6. Run one test with `December 2026`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_renewal_list` and put the arguments of step 5 of the table, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `December 2026` in the form's field and press Run, then run once with the field empty. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `December 2026` eight licences, LIC-5202 marked records disagree, LIC-5206 lapsed from 14 Nov 2026, LIC-5207 in the grace period that ends on the day of the check, and "Proposal: for the licensing officer, a record to settle first"; `January 2027` four licences and "Proposal: for the licensing officer, every licence has an action"; an empty field the list of November 2026; "the winter" ends at step 2 and nothing is read. No licence changes.

## What the test of the steps checks

[`test_workflow_steps_licence_renewal_and_lapse_check.py`](../../../../demo-municipality/tests/test_workflow_steps_licence_renewal_and_lapse_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- December 2026, January 2027 and the message with no month each give a body the authority saves as a draft of the month the system read, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. No licence's status changes.
- Every licence is a row with the system's action; the late fee is added where there is one; the holder and the owner that disagree are both named.
- Step 2 reads the month in every shape the platform sends it, gives no month for the clock's message, an empty form and an empty JSON field, and stops on words that are not a month, on two months and on a licence id.
- A month with no licence stops with the system's sentence; a read of another month than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the list that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message that is not one month (step 2), a read that is not the month asked for or a month with no licence (step 4). Nothing is saved in any of these.
- It does not read one licence by its id: that is the chat form's read.
- A workflow does one job on one message. A question afterwards and a request to renew a licence or record a lapse are not its job.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is saved for the month and no reply was written. The sentence of step 6 says to read the renewal lists of the month.
