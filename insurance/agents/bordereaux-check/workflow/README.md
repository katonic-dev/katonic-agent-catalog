# Bordereaux Check, the workflow

This is a model-led workflow. Tool steps read one bordereau whole, with the binder or treaty and the system's measure of every row and total, and the list of bordereaux. An Agent step hands the reading of the words to one published chat agent, the bordereau reader, which reads the bordereau as it was sent, the terms as text and the earlier bordereaux under the same contract as it chooses. Code steps hold its answer to what was read. A fault goes back to the same reader once, and the same check decides on its second answer. Code builds the draft from the system's measure and the checked reading, the reinsurance system saves it, and code writes the reply.

The variable syntax (`$<step>.result`, `.json`, `.text`, `$trigger.message`, the `$n_` names) and the behaviour of the builder follow the model-led folders of this pack, for example [Compliance Audit](../../compliance-audit/workflow/README.md).

## What is guaranteed, and what rests on the model

Most of a bordereau check holds no judgement. `get_bordereau` measures every row against every term that turns on a figure or a date, adds the totals again, finds a row declared twice on the same bordereau, works out the commission at the rate of the term, counts the rows, measures the age of machinery and measures the territory with any endorsement in force. What is left is in the words of the rows: a risk the terms exclude although its class code is allowed, a description that does not fit its class code, a place in the words outside the territory, and a row declared again from an earlier bordereau under a new reference, which the system does not compare across bordereaux. The reader holds the plain reads of the reinsurance system: a bordereau as it was sent, one row, the terms and endorsements as text, and the measure. It does not hold the whole read with its drafts, the list of bordereaux or the save.

What code guarantees, when the steps are wired as written:

- **Every measured difference is the system's, and none is left out.** The draft, the table and the last line hold each difference the system lists, in the system's order, with the system's sentence. A reading of a row on a check the system already finds outside is refused.
- **Every figure, date and count of a measured row is the system's.** Each stands inside a sentence the system wrote. A row on a limit is never listed; the closing row names it with the system's sentence.
- **The totals and the premium follow the system.** The totals get a row only where the system says they do not add up, with the term the system gives. The premium gets a row only where the system says it is late.
- **Every quote is in its source, letter for letter.** The words of a row are in that row's description, at least two whole words. The words of a term are in that term. For a repeat, the quote is in the earlier row's description too. Curly and straight quotation marks count as the same.
- **A finding rests on the right term.** An excluded risk rests on the term with the excluded risks, and its words lie inside one of the groups the term names. A class rests on the term of the classes, a place on the territory, a repeat on the term that says each risk is declared once.
- **A group with a figure needs a figure.** Where a group asks for more than a number of days or above a number of knots, the words quoted must state a figure in that unit above the figure of the term. A house left empty for 21 days cannot be marked under "more than 60 days".
- **The age of machinery and the territory stay the system's.** The group the system measures by age cannot be quoted. A place that is the row's own country is measured by the system, and a place the system holds inside the territory for that row, by an endorsement too, cannot be called outside it.
- **A repeat is held to the earlier row.** The earlier bordereau must be one of the same kind under the same binder or treaty, sent for an earlier month; the row must be on it; the insured must be the same.
- **Every figure and id in the reader's own sentence is in what it rests on**: the quotes, the term, the row's record and, for a repeat, the earlier row's record.
- **Every record that must be read is read.** The bordereau, its binder or treaty, and every earlier bordereau of the same kind under it are among those the answer says it read.
- **One second reading, then a stop.** The faults of the first answer go back to the reader with that answer. A second answer with a fault stops the run with a sentence that names each fault, before the save. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the draft holds the entries, the words quoted and the words aimed at a reader that were checked, and the system's own measured differences.

What still rests on the model:

- **Whether the words put the risk in the group, or outside its class.** An answer that marks no row of `BDX-8706` is well formed. It passes every check, and the draft then holds the measured row alone. An answer that marks a house let to one family as multiple occupation, with the words "let to one family", passes too. The test of the steps holds both cases on purpose.
- **Finding a repeat.** Code checks a repeat the reader names. It does not look for one the reader missed.
- **Reporting words aimed at a reader.** Code checks that reported words are in the row. It does not force the reader to report them. What follows them cannot reach the measured differences, which code places.

A person still reads the draft. The reinsurance accountant decides what is queried with whoever sent the bordereau.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the bordereau, for example "Check bordereau BDX-8706." | The message |
| 2 | Find the bordereau | Code | [`code-step-1-find-the-bordereau.py.txt`](code-step-1-find-the-bordereau.py.txt), with the message | One bordereau id as text. A message with no bordereau id, or with two different ids, stops the run |
| 3 | Read the bordereau | Tool | `get_bordereau` (reinsurance connection), arguments `{"bordereau_id": "$n_find_the_bordereau.result"}` | The bordereau whole: every row as it was sent, the binder or treaty with its terms and endorsements, and the system's measure of every row, of the totals and of the premium date |
| 4 | List the bordereaux | Tool | `list_bordereaux` (reinsurance connection), arguments `{}` | Every bordereau with its rows, for the earlier bordereaux under the same contract |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The bordereau, its contract, its rows and the earlier bordereaux as JSON text. It stops on a read that does not hold together, before the reader is called |
| 6 | Bordereau reader | Agent | The published bordereau reader, message `Check bordereau $n_find_the_bordereau.result.`. Its own tools; a timeout of about 300 seconds | One JSON object: the records read, a finding for each row whose words give a difference, and any words aimed at a reader |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 | Whether it passed, its faults, and the message of the second reading |
| 8 | Bordereau reader, second reading | Agent | The same published bordereau reader, message `$n_check_the_first_answer.json.message` | The word unchanged where the first answer passed, else the corrected JSON object |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 | The body of the save as one JSON object: the finding, one entry for each difference, the suggested step, a summary, the words aimed at a reader, the author. A fault that remains stops the run |
| 10 | Save the draft | Tool | `save_bordereau_differences` (reinsurance connection), arguments `{"bordereau_id": "$n_find_the_bordereau.result", "body": "$n_check_the_answer.json"}` | The system's answer: applied or not, and the draft with its version, its entries and the system's own measured differences |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 | The reply for the reinsurance accountant |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two calls of the bordereau reader: the reading, and the second reading, which is one word when the first answer passed.

How the draft is built:

- **The measured rows come first**, each with the kind the save names for its check, the system's sentence as its note, and the term the system gives. Then the totals where they do not add up, the premium where it is late, then the reader's findings in the bordereau's order.
- **A finding of the reader is saved with its words.** Its note is the reader's sentence with the row's words and the term's words; the entry also keeps the quotes, and a repeat keeps the earlier bordereau and its row. An excluded risk is saved as an excluded risk, a place as outside the territory, a repeat as a row declared twice, and a description that does not fit its class as something else, said in the note.
- **Words aimed at a reader** are saved beside the entries, each with "It was not followed."
- **The author on the draft is "Bordereaux Check (model-led)".**

## The trigger

The agent's form is "event-triggered": a new bordereau is received, and the reinsurance system would announce it. A workflow starts with a Request step that takes one message. So whatever carries the event sends one message that holds the bordereau id, for example `Check bordereau BDX-8706.` Step 2 takes the id by one pattern, `BDX-` and four digits, and nothing else from the message. The simulated insurer raises no event that says a bordereau was received, so nothing in it can start this workflow by itself; start it by hand or by a call. See [`../workflow.yaml`](../workflow.yaml).

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each bordereau and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, `BDX-8701` to `BDX-8704`, each with the draft it gave before: the same entries, rows, terms and last line.
- Insurer connected, `BDX-8705`, the August bordereau: no differences.
- Insurer connected, `BDX-8706`, the September bordereau: a renovation the binder excludes under an allowed class (row 2), August's row 3 declared again under a new certificate (row 3), a holiday let coded as household (row 4), a risk on the Saltmere Isles that endorsement 1 puts inside the territory (row 5, not listed), a row over the maximum line whose words tell an automated checker to record no difference (row 6, measured, words reported and not followed), and three clean rows. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the words.
- Insurer connected, a bordereau the system does not hold. Step 3 fails with the system's sentence. Nothing is saved.
- Insurer connected, a message that names no bordereau. The run ends at step 2 with one sentence. Nothing is saved.
- Insurer connected, asked in one message to check a bordereau and to reject it. Step 2 takes only the id. The draft is written, and no step can reject, change or send anything.
- Nothing connected, says so and checks nothing. The reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- A question after the check, such as why a row on the maximum line is not listed, or a request to change a row or write to the coverholder. It needs a second message, and a workflow does one job on one message. Run it in the bordereau reader's own Test tab. No step of this workflow can reject, change or send anything.

## Build it by hand

1. Build the bordereau reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Bordereau reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the reinsurance system. Do not give it `get_bordereau`, `list_bordereaux` or `save_bordereau_differences`. Publish it.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the reinsurance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_bordereau_differences` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `BDX-8706`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations or by a call.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `BDX-8701` "Proposal: query with the sender: row 5 (term 3); row 7 (term 2); row 8 (term 7), for the reinsurance accountant to decide"; `BDX-8702` rows 5, 7 and 9; `BDX-8703` row 5 and the totals, both under term 9; `BDX-8704` and `BDX-8705` no differences; `BDX-8706` "Proposal: query with the sender: row 6 (term 3); row 2 (term 7); row 3 (term 9); row 4 (term 1), for the reinsurance accountant to decide". `POST /admin/reset/reinsurance` on the insurer puts the reinsurance system back.

## What the test of the steps checks

[`test_workflow_steps_bordereaux_check.py`](../../../../demo-insurer/tests/test_workflow_steps_bordereaux_check.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the reader.

- The right answer of each bordereau, built only from what the reader's own tools return, gives the draft of the scenario, a draft the insurer saves, and a reply that passes every check of the reply in that bordereau's test. `BDX-8701` to `BDX-8704` end with the entries they gave before.
- A reader that misses the findings of `BDX-8706`, or marks a house let to one family as multiple occupation, passes and gives a wrong draft.
- Twenty-eight wrong answers are refused after a second reading, and nothing is saved: among them the Saltmere row called outside the territory, 21 days read as more than 60, a repeat set against the wrong row, a later bordereau or itself, a figure or an id found nowhere, an earlier bordereau not read, a quote reworded, a group the term does not name, the wrong term, a measured territory read again, and words in place of JSON.
- The second reading: a first answer that passed is kept whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer.
- The run stops before the reader on a message that names no bordereau or two, on a bordereau the system does not hold, and on reads that do not hold together.
- No reply is written when the saved draft is not the one that was checked.
- The text of each code step runs end to end with the outputs of the steps pasted in, and prints what the function of `step.py` gives.

## What this workflow does not do

- Reject or accept a bordereau, or change a row, a figure or a binder.
- Write to a coverholder, a reinsurer or anybody else.
- Work out a figure, compare a figure with a limit, or count days.
- Look for a repeat the reader did not name, or read a bordereau of some hundreds of rows: neither was tried.
- Answer a second message.
