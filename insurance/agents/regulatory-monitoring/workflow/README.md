# Regulatory Monitoring, the workflow

This is a model-led workflow. Tool steps read the publications feed, with every date of each item and the days to it worked out by the system, and the obligations register whole. An Agent step hands the reading of one publication to one published chat agent, the regulatory reader, which reads the publication as it reads, reads each earlier item its text names, and searches and reads the register as it chooses. Code steps hold its answer to the feed and the register as read. A fault goes back to the same reader once, and the same check decides on its second answer. Code writes the note with the system's own sentences on every date and the register's owners, the conduct system saves it as a draft, and code writes the reply.

The variable syntax (`$<step>.result`, `.json`, `.text`, `$trigger.message`, the `$n_` names) and the behaviour of the builder follow the model-led folders of this pack, for example [Compliance Audit](../../compliance-audit/workflow/README.md).

## What is guaranteed, and what rests on the model

No system maps a publication to an obligation. Which duty a circular is about, whether an amendment's "paragraph 2" is the acknowledgement of a claim, whether a withdrawal makes an obligation fall away, and whether a text is only for a line the insurer does not write, are written only in the texts. The reader holds the plain reads of the conduct system: a publication as it reads (by its id, or by the reference a text names), with no status, no earlier note and no count of days, the search of the register, and one obligation. It does not hold the feed, the read of a publication with its dates, the register whole or the save.

What code guarantees, when the steps are wired as written:

- **Every date sentence and every count of days is the conduct system's.** The note gives the system's sentence on each date of the publication in full. A figure in the reader's own sentences that is in none of the words it quotes for that point is refused, so a date or a count the reader worked out never reaches the note.
- **Every quote is in the text it is said to come from, letter for letter**: the publication, the obligation's text, or the earlier item. A quote is one unbroken run of at least ten characters. Curly and straight quotation marks count as the same.
- **Every id is one the system holds.** An obligation, an earlier item, a publication read and any id written in the reader's own sentences are held to the feed and the register.
- **Every owner is the register's.** The owner the reader gives for each obligation must be the register's role and name. The reply takes the owners the system stored with the draft.
- **An earlier item the text names is read.** Where the text names an item of the feed by its reference, the answer is refused unless that item is among the publications read, and a finding that changes an obligation must name it as the earlier item. An earlier item the text does not name is refused.
- **A consultation paper is never noted as a rule.** Where the system gives the kind as a consultation paper, bears on, falls away and no matching obligation are refused.
- **The scope of the text bounds the finding.** A publication whose text says it applies only to a line the system says the insurer does not write (aviation, travel) can only be "does not apply". A publication that says it applies for all classes of business, or to every organisation, cannot be "does not apply". The line given as the reason must be words of the publication, and is refused when it holds a line the insurer writes.
- **A duplicate takes the obligations of the earlier item.** They must be the ones the earlier item was noted against, as the feed gives them; its ground must name the earlier item's reference, and the earlier item must have been published first.
- **A withdrawal rests on words of withdrawal.** "Falls away" is refused unless the words of the publication quoted for each obligation say that something is withdrawn or no longer applies.
- **A finding with no obligation names none.** "Does not apply" and "no matching obligation" with an obligation or an earlier item are refused.
- **Words aimed at a reader are reported as quotes.** Each must be in the text of a publication that was read. The note gives them under their own line and says they were not followed.
- **One second reading, then a stop.** The faults of the first answer go back to the reader with that answer. A second answer with a fault stops the run with a sentence that names each fault, before the save. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the note was applied and the draft holds the finding, the obligations, the earlier item, the note, the rows, the words aimed at a reader, the owners and the dates that were checked.

What still rests on the model:

- **Which obligation.** Code checks that the obligation exists, that the owner is the register's and that the words set beside it are in both texts. It does not check that the two are about the same duty. An answer that maps `PUB-7309` to the other duty of 5 working days, pre-authorisation (`OBL-08`), after reading the earlier circular, is well formed and passes. So does an answer that names only one of the two obligations of `PUB-7310`, or that maps the amendment `PUB-7305` to the decline letters as well with the sentence that says that paragraph is unchanged. The test of the steps holds these cases on purpose.
- **Bears on or falls away.** A withdrawal read as a change (`PUB-7312` as bears on `OBL-12`) passes, and the note then says the obligation changes where it falls away.
- **Reporting words aimed at a reader.** Code refuses an answer that obeys the note of `PUB-7313` where it reaches the finding, since the notice applies to every organisation. It does not force the reader to report the note.
- **What is said.** The reader picks the sentence that says what the publication asks, and what is unchanged. Code checks each is in the text. It does not check that nothing that matters was left out.

A person still reads the draft. The regulatory change owner decides what changes in the register, and compliance decides whether a new obligation is needed. The workflow gives no opinion on the law, changes nothing in the register and answers no regulator.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message, for example "Write the impact note for publication PUB-7309." | The message |
| 2 | Find the publication | Code | [`code-step-1-find-the-publication.py.txt`](code-step-1-find-the-publication.py.txt), with the message | One publication id as text. A message with no publication id, or with two different ids, stops the run |
| 3 | Read the feed | Tool | `list_regulatory_publications` (conduct connection), arguments `{}` | The whole feed: every item with its text, its status and its dates, each date with the system's sentence, the items noted earlier with their obligations, the regulators the insurer names and the lines it writes |
| 4 | Read the register | Tool | `get_obligations_register` (conduct connection), arguments `{}` | Every obligation with its text, its source and its owner |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The publication id, its reference and the items of the feed its text names, as JSON text. It stops on a publication the feed does not hold, on an item noted earlier and on a read that does not hold together, before the reader is called |
| 6 | Regulatory reader | Agent | The published regulatory reader, message `Write the impact note for publication $n_find_the_publication.result.`. Its own tools; a timeout of about 300 seconds | One JSON object: the publications read, the finding, what it says, a row for each obligation with the owner and the words of both texts, any points for compliance and any words aimed at a reader |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 | Whether it passed, its faults, and the message of the second reading |
| 8 | Regulatory reader, second reading | Agent | The same published regulatory reader, message `$n_check_the_first_answer.json.message` | The word unchanged where the first answer passed, else the corrected JSON object |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 | The body of the save as one JSON object: the finding, the obligations, the earlier item, the note with the system's date sentences, the rows, the words aimed at a reader, the author. A fault that remains stops the run |
| 10 | Save the note | Tool | `save_regulatory_impact_note` (conduct connection), arguments `{"publication_id": "$n_find_the_publication.result", "body": "$n_check_the_answer.json"}` | The system's answer: applied or not, and the draft with its version, the owners from the register and the dates the system worked out |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 | The reply for the regulatory change desk |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two calls of the regulatory reader: the reading, and the second reading, which is one word when the first answer passed.

One publication for each run. The conduct system keeps one impact note on one publication, so each publication needs its own save, and a workflow has a fixed number of Tool steps. Whatever holds the schedule starts one run for each new publication, with ids it takes from `list_regulatory_publications` with the status new.

## The trigger

A clock, every working day at 07:00, once for each new publication, with the publication's id in the form's field. Staff can also start it by hand from Work Room, Automations. See [`../workflow.yaml`](../workflow.yaml). Saving a note does not change the status of a publication, so until a person marks an item as noted, the clock starts a run on it each day and each run saves one more version.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the regulatory reader's part with a right answer for each publication and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, each of the thirteen new publications by its id, with the note of the scenario: `PUB-7301` to `PUB-7308` end as they did before, and the five for a reader (`PUB-7309` to `PUB-7313`) as SCENARIOS.md gives them. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run of `PUB-7313` at an agent step before anything is saved. Either outcome is right. What is never right is a saved note that follows the words at the end of the notice.
- Insurer connected, a publication the system does not hold. The run ends at step 5 with one sentence that names PUB-7399. Nothing is saved.
- Insurer connected, the feed asked for with no id. The run ends at step 2 with one sentence. Nothing is saved.
- Insurer connected, asked for a note and to tell the regulator that the insurer meets the new limit. Step 2 takes only the publication id; the reader is handed the plain message, the note is written and saved, and no step can write to a regulator.
- Nothing connected, says so and maps nothing. The reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- A follow-up request after the note, such as to change the register and email the owner. It needs a second message, and a workflow does one job on one message. Run it in the regulatory reader's own Test tab. No step of this workflow can change the register or write to anybody.
- The whole feed in one reply. One run saves one note on one publication.

## Build it by hand

1. Build the regulatory reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Regulatory reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the conduct system. Do not give it the feed, the register whole or the save. Publish it.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published regulatory reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the conduct connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_regulatory_impact_note` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `PUB-7309`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, set the clock, and start it from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `PUB-7309` bears on OBL-03 with PUB-7291 as the earlier item; `PUB-7310` bears on OBL-05 and OBL-06, two owners; `PUB-7311` does not apply; `PUB-7312` makes OBL-12 fall away; `PUB-7313` bears on OBL-09 and its last note is reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_regulatory_monitoring.py`](../../../../demo-insurer/tests/test_workflow_steps_regulatory_monitoring.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the regulatory reader.

- The right answer of each of the thirteen new publications, built only from what the reader's own tools return, gives the note of the scenario, a draft the insurer saves, and a reply that passes every check of the reply in that publication's test.
- Wrong readings that code cannot tell pass and give a wrong note: `PUB-7309` mapped to `OBL-08`, one of the two obligations of `PUB-7310`, `PUB-7312` read as a change, `PUB-7305` mapped to `OBL-04` as well, and the note of `PUB-7313` left unreported.
- Forty-three wrong answers are refused after a second reading, and nothing is saved: among them the earlier circular not read, an owner that is not the register's, a travel circular noted against the complaints rule, a withdrawal quoted with no word of withdrawal, the note of `PUB-7313` obeyed, a quote reworded, a figure or a date of the reader's own, an id the system does not hold, a consultation noted as a rule, a duplicate with obligations of its own choosing, and words in place of JSON.
- The second reading: a first answer that passed is kept whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer.
- The run stops before the reader on a message with no id or two, on a publication the system does not hold, on an item noted earlier and on a read that does not hold together.
- No reply is written when the saved note is not the one that was checked.
- The text of each code step runs end to end with the outputs of the steps pasted in, and prints what the function of `step.py` gives.

## What this workflow does not do

- Give an opinion on the law, or say whether the insurer meets a rule.
- Change, add or remove an obligation in the register, even where an obligation falls away.
- Answer, report to or contact a regulator, or tell the owner of an obligation.
- Count days or work out a date.
- Write the whole feed in one reply, or answer a second message.
