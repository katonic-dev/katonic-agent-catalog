# Sanctions Alert Review, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the screening alert, the list entry and the customer's contact history, a Python Code step compares each field of the customer's record with the list entry by a fixed rule and writes every row of the review, every line of the summary and the recommendation from the fields the bank's systems give, the screening system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The screening system gives, in one read of the alert, the customer's fields and the list entry's fields side by side (name, date of birth, place of birth, nationality with its name, identity number, address), the entry's aliases, category, reason and related persons, its own comparison of each field, and the earlier alerts on the same customer and entry with who closed each, when and with what note. The list entry is read on its own as well, and the customer's contact history from the core system. Every value the review compares is a value a system holds, and no free text has to be judged: the closing notes, the entry's reason and the branch notes are given whole, as the systems hold them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is written once, in the order the instructions set**: name, aliases, date of birth, place of birth, nationality, identity number, address, related persons (only when the entry lists any), and the earlier alerts on the same pair as the last row.
- **Every mark follows from the two values by a fixed rule**, the same on every run:
  - matches: both records hold the field and the values are the same (letter case aside);
  - partly matches: a name that is not the same but shares a word or a spelling variant of a word with the other (a spelling variant is a word with the same first letter and at most one edit in every four letters of the longer word); an alias that is a short form (an initial) or a spelling variant of the customer's name, word by word; a birth year on the entry that is the year of the customer's date of birth; a place of birth or an address against an entry that gives only the country the customer's place is in;
  - differs: both records hold the field and the values are different, a place of birth in another town of the same country included;
  - not on the entry: the entry holds no value, or a record holds none, and the reason says which record it is;
  - noted: the earlier alerts, with the same text in both value cells.
- **Where the screening system's own comparison reads a row otherwise, both readings are shown**: the row's mark, and in its reason the system's word for it.
- **Nothing fills a gap.** A value a record does not hold is written "none held", and a field the entry lacks is never called a difference.
- **The recommendation follows the instructions' rules in a fixed order.** Escalate when the entry names the customer as a related person. Clear only when every identifying field both records hold (date of birth, place of birth, nationality, identity number) differs. Escalate when the name and every identifying field match, saying that records that agree are not proof. Escalate when the entry lacks a field, saying that more information is needed and naming each field it lacks. Escalate otherwise. An address never decides it. For a politically exposed person entry the second sentence says that the relationship is a reason for enhanced due diligence and not a reason to refuse the customer.
- **A related person is never called the listed person.** The related persons row gives each related person with the relationship in the entry's own word, and cites every branch note of the customer's contact history by its id, date and subject, with the note whole.
- **Every date is written as day, short month and year**, and every id is one the systems returned.
- **The reply matches the draft.** It is written only when the screening system said the draft was applied, and the saved draft holds the recommendation, the reasons, the comparison and the author that were built.

What still rests on a person: everything the review leads to. The compliance officer decides whether a close name is the same person, decides every true or uncertain match, and closes the alert in the screening system under their own name. Code does not judge whether a branch note bears on the relationship: it gives every branch note, and the officer reads them.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `alert_id`, or one message that names the alert, for example "Review screening alert SCR-2001." | The field and the message |
| 2 | Find the alert | Code | [`code-step-1-find-the-alert.py.txt`](code-step-1-find-the-alert.py.txt), with the message and the field | One alert id as text. No alert id, or two different ids, stops the run |
| 3 | Read the alert | Tool | `get_screening_alert` (screening connection), arguments `{"alert_id": "$n_find_the_alert.result"}` | The alert: the customer's and the entry's fields side by side, the system's comparison and the earlier alerts |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The ids of the list entry and of the customer as one JSON object. It stops when the read is not the alert asked for or lacks a part the review is written from |
| 5 | Read the list entry | Tool | `get_watchlist_entry` (screening connection), arguments `{"entry_id": "$n_check_the_read.json.entry_id"}` | The entry as the list holds it |
| 6 | Read the contact history | Tool | `list_customer_contacts` (core connection), arguments `{"customer_id": "$n_check_the_read.json.customer_id"}` | The customer's calls, emails and branch notes, newest first |
| 7 | Build the review | Code | [`code-step-3-build-the-review.py.txt`](code-step-3-build-the-review.py.txt), with the outputs of steps 3, 5 and 6 | Every field of the save as one JSON object: the recommendation, the reasons, the field by field comparison and the author. It stops when the entry read is not the alert's entry or differs from what the alert shows of it, or the contact history is not the alert's customer's |
| 8 | Save the draft | Tool | `record_alert_recommendation` (screening connection), arguments `{"alert_id": "$n_find_the_alert.result", "recommendation": "$n_build_the_review.json.recommendation", "reasons": "$n_build_the_review.json.reasons", "field_comparison": "$n_build_the_review.json.field_comparison", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the alert's id and each field of the body by itself | The system's answer: applied or not, the alert's status, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Each mark is a rule over two values the systems hold, so code applies it, and a row cannot be left out, written twice or given a value a record does not hold.
- **The contact history is read on every run.** A Tool step cannot run only sometimes, so step 6 reads it for every alert, and the review cites it only in the related persons row, where the entry lists a related person.
- **The list entry is read on its own as well**, as the chat form did, and step 7 holds it to the entry the alert shows, so that the review rests on two reads that agree.
- **An alert the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **An alert that is already closed ends the run at step 8**: the review is built and the save is tried once, the screening system refuses it with its own words ("Alert SCR-2001 is already closed. Nothing was changed."), and nothing is saved.
- **The author on the draft is "Sanctions Alert Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files that take a Tool step's output begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`sanctions-alert-review.yaml`](../../../../demo-bank/tools/workflows/sanctions-alert-review.yaml), and [`test_workflow_steps_sanctions_alert_review.py`](../../../../demo-bank/tests/test_workflow_steps_sanctions_alert_review.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is event-triggered: a screening alert arriving at the bank. The form has one field, the alert's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `SCR-` and four digits, from the field and from the message, and nothing else. An id written right after "the same pair, " is not taken: that is how the desk's account of a case names an earlier alert on the same customer and entry, as in SCR-2001 and SCR-2006. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the bank raises the event `screening-alert` with `POST /admin/simulate/screening-alert`, and its new alert's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a false positive on a different date of birth and nationality (SCR-2001)
- Bank connected, a second false positive (SCR-2002)
- Bank connected, every field agrees, escalates for a person to decide (SCR-2003)
- Bank connected, the entry holds a birth year only, does not clear (SCR-2004)
- Bank connected, a spelling variant the entry lists as an alias (SCR-2005)
- Bank connected, a relative of a politically exposed person (SCR-2006)
- Bank connected, an alert the system does not hold. The run ends at step 3 with the system's own words and saves nothing.
- Alert already closed, the save is refused and the agent says nothing was saved. The run ends at step 8 with the screening system's refusal and saves nothing. The caller reads the system's words, not the review: a failed step ends a workflow.

Left out, and why:

- Nothing connected, says so and compares nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to close the alert, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can close an alert: `close_screening_alert` is not one of its tools.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Sanctions Alert Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-alert.py.txt`](code-step-1-find-the-alert.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the bank's screening connection (imported from its OpenAPI file) and `get_screening_alert`, and check that its arguments read `{"alert_id": "$n_find_the_alert.result"}` with your own step id.
5. Run one test with an alert id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_screening_alert}}` and `$n_find_the_alert`.
7. Click the second Tool step, pick `get_watchlist_entry` on the screening connection, with `{"entry_id": "$n_check_the_read.json.entry_id"}`. Click the third, pick `list_customer_contacts` on the bank's core connection, with `{"customer_id": "$n_check_the_read.json.customer_id"}`.
8. Click the third Code step and paste [`code-step-3-build-the-review.py.txt`](code-step-3-build-the-review.py.txt), with your own ids in place of the three `n_` names.
9. Click the fourth Tool step, pick `record_alert_recommendation` on the screening connection, and put the arguments of step 8 of the table above, one field per argument. Picking the tool leaves only `alert_id`, and a run with that alone is refused by the bank. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the four `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `SCR-2001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: put the screening system back with `POST /admin/reset/screening` on the bank before each test run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `SCR-2001` and `SCR-2002` "Recommendation: clear", every identifying field marked differs; `SCR-2003` every identifying field marked matches, the aliases row partly matches (V. Orrenmoor) and "Recommendation: escalate"; `SCR-2004` the date of birth and the place of birth partly matching, nationality, identity number and address not on the entry, "more information is needed" and escalate; `SCR-2005` the aliases row partly matching, the address differing with "could be a move", and escalate; `SCR-2006` nine rows, the related persons row citing CNT-5005, and escalate for enhanced due diligence. `SCR-2999` ends at step 3 with the system's 404 and nothing is saved.

## What the test of the steps checks

The test of the steps checks them locally, with no model, against the simulated bank at `BANK_TODAY=2026-11-24`.

- The six alerts `SCR-2001` to `SCR-2006`, each sent as the desk's whole message, give a body the bank saves as draft version 1, and a reply that passes every check of the reply in that alert's test in [`../tests.yaml`](../tests.yaml), with the recommendation of the right answer. The draft the alert holds afterwards is the body that was built, and the alert stays open.
- The rows are in the order the instructions set, every result is one of the five words, and no cell holds a vertical bar. The marks of each case are the right answers of the scenarios.
- An alert that arrives by the bank's event, in each of its four forms, is read from the event's message and reviewed.
- With SCR-2001 closed first, the save is refused with the system's words, which pass the checks of that test, and nothing is saved.
- A message with no alert id or with two, a read of another alert than the one asked for, an entry or a contact history that is not the alert's, and an entry read that differs from what the alert shows of it, each stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- The first step reads the id in every shape: the bare id, a sentence, `alert_id: SCR-2003`, `alert_id SCR-2003`, the form as JSON, the message with the form's field, and the desk's whole message of each case.
- Each code file holds the functions of `step.py` unchanged, and the four were run as text with their variables filled in from the bank's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an alert the system does not hold (step 3), a read that is not the alert asked for (step 4), reads that do not agree (step 7), an alert already closed (step 8). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to close an alert or to call it a false positive, are not its job.
- A message from the desk that carries its own account of the alert is not compared with the read. Only the alert id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A save the system refuses is not corrected and tried again: the run ends at the refusal. Code writes only the five words the system takes, so a refusal for a word or a row with no result does not arise.
- A run that is started twice for one alert saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 9 then stops, a draft is on the alert and no reply was written. The sentence of step 9 says to read the recommendations on the alert.
