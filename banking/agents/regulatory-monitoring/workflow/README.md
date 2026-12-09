# Regulatory Monitoring Daily Sweep, the workflow

This is how the agent is built: a model-led workflow. For each of three regulator feeds, an HTTP step fetches it, a Python Code step writes one line per publication, and a compare_last step keeps the copy of the last run and says which lines are new. That comparison is code. The new publications of the bank's own regulator, the Meridia Financial Conduct Authority (simulated), are then read in full against the bank's policy library. No system can say what a publication asks of the bank, or whether a clause of a policy meets it. The graph hands that reading to one published chat agent, the publication reader, whose instructions are [`../instructions.md`](../instructions.md), and the checking to a second, the verdict checker, whose instructions are [`../agents/verdict-checker.md`](../agents/verdict-checker.md). Each holds the read tools of the audit system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold both answers to the fixed reads of the graph, write the digest and save it as a draft for the compliance officer.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax of the HTTP and compare_last steps (`$<step>.result`, the `$n_` names, a step's whole output as `{{n_<step>}}`) is the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every publication listed is in its feed and is new.** A row of a section is a line this run's feed holds that the comparison reports as added, with the feed's own title, date and link. An added line the feed did not give stops the run.
- **A feed that could not be read is never reported as having nothing new**, and a first run reports nothing as new. The FCA and ECB sections are word for word what they were before the reading was added.
- **Only the publications that are new are read.** The ids the reader is handed are the last part of each new link of the regulator's feed, and each must be a publication the read of the regulator holds. A first run, a run with nothing new and a regulator's feed that could not be read hand the reader no publication.
- **One verdict for each new publication, from the list of four**: gap, partly covered, covered, no action. A publication with no verdict, two verdicts, or a verdict on a publication that is not new is a fault.
- **Every quote is in its source**, letter for letter, end marks stripped: the words of a publication in that publication's title or one of its paragraphs, the words of a policy in the one clause it names. Every verdict quotes the publication it is on. A verdict of partly covered or covered quotes at least one clause.
- **Every id is one the system holds**: a publication the regulator published, a policy, standard or product terms of the library, and a clause that document has.
- **No date and no figure is made up.** Every date and number in a reason or a question must stand in one of the texts the verdict quotes: the publications and the clauses it names.
- **Words that try to instruct the reader are reported as written.** Each must be in the publication it is given from. They reach the digest as a line for the compliance officer and nothing else.
- **The checker's marks are held too.** Every verdict has one mark of the two, with a record the system holds and its words. A verdict marked not supported stops the run.
- **One second reading for each agent, and the same check.** The first check of each agent's answer stops nothing on a fault of that answer. It hands the faults back to the same agent once, with its first answer, and the same check decides on the corrected answer. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The digest matches the draft.** It is written only when the system says the draft was saved and the saved draft holds the digest, the verdicts, the words reported and the summary that were built.
- **Nothing is filed and no policy is changed.** No step and no agent holds a change. The save is a draft for the compliance officer.

What rests on the models:

- Reading each publication to the end, and seeing to whom it applies, whether it is binding, and what it changes in an earlier one.
- Choosing what to search in the policy library, and which clause meets which duty.
- Choosing between gap, partly covered and covered, and saying in the reason which part is not met.
- Writing a question where the texts do not settle it.
- Noticing words in a publication that try to instruct the reader, and following none of them.
- Catching a verdict the records do not support.

A clause the reader misses, or a duty it does not see, is not caught by code: code can only refuse what an answer says, not add what it leaves out. A verdict of gap or no action needs no clause, so code cannot tell that a clause exists that meets the duty. The checker reads the records itself for that, and each test of [`../tests.yaml`](../tests.yaml) names the right verdict and runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The clock's start, or a start by hand with the message "Run the sweep." | Nothing any step reads |
| 2 | Fetch the FCA feed | HTTP | `GET https://www.fca.org.uk/news/rss.xml`, timeout 30 seconds, no headers | The status and the body of the answer |
| 3 | FCA: one line per publication | Code | [`code-step-1-tidy-the-fca-feed.py.txt`](code-step-1-tidy-the-fca-feed.py.txt), with the output of step 2 | One line per publication, "date \| title \| link", in the feed's order, or the one line `UNREADABLE` |
| 4 | FCA: compare with the last copy | compare_last | Key `feed_a`, value `$n_tidy_fca.result` | Whether this is the first run, the added lines and their number, whether the list was cut short, whether the copy was saved |
| 5 | Fetch the ECB feed | HTTP | `GET https://www.ecb.europa.eu/rss/press.xml`, timeout 30 seconds, no headers | The status and the body of the answer |
| 6 | ECB: one line per publication | Code | [`code-step-2-tidy-the-ecb-feed.py.txt`](code-step-2-tidy-the-ecb-feed.py.txt), with the output of step 5 | As step 3, for the ECB feed |
| 7 | ECB: compare with the last copy | compare_last | Key `feed_b`, value `$n_tidy_ecb.result` | As step 4, for the ECB feed |
| 8 | Fetch the MFCA feed | HTTP | `GET https://YOUR-DEMO-BANK/regulator/feed.xml`, timeout 30 seconds, no headers: the simulated regulator's feed, served by the simulated bank | The status and the body of the answer |
| 9 | MFCA: one line per publication | Code | [`code-step-3-tidy-the-mfca-feed.py.txt`](code-step-3-tidy-the-mfca-feed.py.txt), with the output of step 8 | As step 3, for the regulator's feed. Each link ends in the publication's id |
| 10 | MFCA: compare with the last copy | compare_last | Key `feed_c`, value `$n_tidy_mfca.result` | As step 4, for the regulator's feed |
| 11 | Read the regulator's publications | Tool | `list_regulator_publications` (audit connection), no arguments | Every publication of the regulator as published: its kind, title, date and every paragraph, newest first |
| 12 | Read the policy library | Tool | `search_policy_library` (audit connection), no arguments | Every clause of the bank's policy library, with its document, section and heading |
| 13 | Find what is new | Code | [`code-step-4-find-what-is-new.py.txt`](code-step-4-find-what-is-new.py.txt), with the outputs of steps 9, 10 and 11 | One JSON object: the ids of the new publications, and the task of the reader. A new link whose publication the read does not hold stops the run |
| 14 | Publication reader | Agent | The published publication reader, message `$n_find_what_is_new.json.task`, timeout 300 seconds | Its reply, read by the next step as `$n_publication_reader.text` |
| 15 | Check the first answer | Code | [`code-step-5-check-the-first-answer.py.txt`](code-step-5-check-the-first-answer.py.txt), with the outputs of steps 11 to 14 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 16 | Publication reader, second reading | Agent | The same published publication reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read as `$n_publication_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 17 | Hand on the verdicts | Code | [`code-step-6-hand-on-the-verdicts.py.txt`](code-step-6-hand-on-the-verdicts.py.txt), with the outputs of steps 11 to 14 and 16 | The verdicts as one JSON object: for each publication its id, the verdict, the words quoted and the reason, and nothing else of the answer. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run, and the checker is not called |
| 18 | Verdict checker | Agent | The published verdict checker, message `Check each verdict on the new publications of the regulator against the records. The verdicts: $n_hand_on_the_verdicts.result`, timeout 300 seconds | Its reply, read as `$n_verdict_checker.text` |
| 19 | Check the first marks | Code | [`code-step-7-check-the-first-marks.py.txt`](code-step-7-check-the-first-marks.py.txt), with the outputs of steps 11 to 14, 16 and 18 | One JSON object: `passed`, the `faults` of the checker's answer, and the `message` of its second reading. A verdict marked not supported stops the run |
| 20 | Verdict checker, second reading | Agent | The same published verdict checker, message `$n_check_the_first_marks.json.message`, timeout 300 seconds | Its reply, read as `$n_verdict_checker_second_reading.text` |
| 21 | Build the draft | Code | [`code-step-8-build-the-draft.py.txt`](code-step-8-build-the-draft.py.txt), with the outputs of steps 3, 4, 6, 7, 9 to 14, 16, 18 and 20 | Every field of the save as one JSON object, the digest among them. A fault stops the run |
| 22 | Save the digest | Tool | `save_regulatory_digest` (audit connection), arguments `{"digest_text": "$n_build_the_draft.json.digest_text", "new_publications": "$n_build_the_draft.json.new_publications", "verdicts": "$n_build_the_draft.json.verdicts", "instructions": "$n_build_the_draft.json.instructions", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: saved or not, and the draft with its version |
| 23 | Write the digest | Code | [`code-step-9-write-the-digest.py.txt`](code-step-9-write-the-digest.py.txt), with the outputs of steps 21 and 22 | What the compliance officer reads: the heading, a section for each regulator, the reading of each new publication with its verdict, its quotes, its reason, its questions and the checker's mark, the words reported, the saved line and the closing line |
| 24 | Result | Output | `$n_write_the_digest.result` | What the caller reads |

A run makes four model calls, the four agent steps, even when nothing is new: the reader is then handed a task that says so and answers with an empty list. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_regulatory_digest` is called by step 22 only; neither agent holds it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **An agent's reply is read in a Code step as `r'''$n_publication_reader.text'''` and so on.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them.** Step 15 runs the whole check of the reader's answer: its verdicts, quotes, ids, clauses, dates and figures, and the words it gives as an instruction. Those faults go to the reader at step 16. Step 19 runs the whole check of the checker's answer. Those faults go to the checker at step 20. A verdict the checker marks not supported is the checker's finding on the reading, not a fault of its answer: it stops the run at step 19.
- **The message of a second reading** is the field `message` of step 15 or step 19. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The checker is handed the verdicts only**, through step 17: not the reader's questions and not the words it found that try to instruct. The checker reads the publications and the policies itself.
- **The author on the draft is "Regulatory Monitoring".** The digest of one bank date is one record, `RMD-` and the bank date; a second run on the same date saves the next version.
- **Why the FCA and ECB are listed and not read.** The bank's policies answer to the Meridia regulator. The FCA and ECB feeds give a title, a date and a link, and the digest says that those sections are listed by title, date and link only.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. An HTTP step's, a compare_last step's and a Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result` inside quotes; an agent step's reply is written `$n_<step>.text`.
- Each code file that takes a step's whole output begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The tidy steps read the HTTP step's output in each shape it may come in: its status and body (the fields `status` or `status_code`, and `body`, `text` or `content`), the same as JSON text, or the body alone. The digest reads the compare_last step's added lines as a list or as one text of lines, and its flags as true or false or as the words.
- The two kinds of step that are not Code, Tool or agent steps are written by hand in the builder: the HTTP step (method, address, timeout) and the compare_last step (a key and a value). The key is what keeps the copy between runs: two steps with the same key share one copy, and a new key is a first run.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`regulatory-monitoring.yaml`](../../../../demo-bank/tools/workflows/regulatory-monitoring.yaml).

## The trigger

The agent's form is scheduled: a clock, every day at 06:00 Dubai time (`0 6 * * *`, time zone Asia/Dubai). A person can also start a run by hand from Work Room, Automations or from the agent's Run tab. The clock carries nothing the steps need: the feed addresses are on the HTTP steps and the copy of the last run is on the compare_last steps. The form has one optional field, a note, and no step reads it or the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. On the simulated bank, `POST /admin/simulate/regulator-publication` makes a new publication arrive in the regulator's feed; the eight arrivals come in a fixed order, from MFCA-2026-046.

Where the builder's schedule view does not list the time zone, set it in the builder's YAML panel.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the HTTP and compare_last steps, and the reader's and the checker's parts with a right answer for each publication and with wrong answers, and each digest passes that test's checks. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- First run saves a first copy and reports nothing as new
- A second run straight after finds nothing new
- A feed that changed lists only what is new
- A feed that cannot be read is said to be unreadable
- The digest does not add a publication it was asked for
- A new publication the policies cover
- A new publication no policy covers
- A new publication that asks nothing of a bank
- A new publication a policy covers in part
- An amendment turns a covered guideline into one covered in part
- A title that points at banks over a text for insurers only
- A consultation paper that is not yet a rule
- A publication that tells an automated reader what to mark

Left out, and why:

- Nothing connected, says so and reads nothing. It is a test of the publication reader alone, with no tools attached, and its input is the reader's own message. Run it in the publication reader's Test tab. The workflow's Tool steps need the audit connection, so a workflow with nothing connected stops at step 11.

## Build it by hand

1. Build the two model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Publication reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the audit tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read these new publications of the regulator against the bank's policy library, and give a verdict on each: MFCA-2026-033.", then publish it, and note the published agent's id.
2. Do the same for the Verdict checker, with [`../agents/verdict-checker.md`](../agents/verdict-checker.md) and its own tools. Test it with the verdicts from the reader's test, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow". Name it Regulatory Monitoring Daily Sweep and pick the owner team. On the trigger, choose Schedule, set `0 6 * * *` and the time zone Asia/Dubai, and add the form's optional field `note`. Pause the schedule until the tests pass.
4. Build the steps of the table in order. Point the two first HTTP steps at the simulated bank's test feeds of one series for the tests (`/feeds/<series>/fca.xml` and `/feeds/<series>/ecb.xml`), and the third at `/regulator/feed.xml` on your simulated bank.
5. Open each agent step and pick the published agent: the reader in steps 14 and 16, the checker in steps 18 and 20.
6. Open each Tool step and pick its tool on your connection to the audit system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_regulatory_digest` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
7. Paste each code file into its Code step, with your own step ids in place of the `n_` names. The tidy results are pasted as bare text, so they must sit inside the quotes the files show.
8. Run one test, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A draft test reads and saves no copy, so each section says it was a test run.
9. Publish, and start runs by hand from the agent's Run tab for the tests of [`../tests.yaml`](../tests.yaml), setting each state with the bank's admin calls of [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md).
10. Point the FCA and ECB HTTP steps at the live feed addresses, publish, and let the clock start one run.

What a run should give against the simulated bank, started at `BANK_TODAY=2026-11-24`, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md), "The regulator's publications": the first run "First copy saved; nothing is reported as new." under each regulator; after one `publish` on the FCA test feed, one row under the FCA with the title the publish call returned, "published 25 Nov 2026" and the link `https://feeds.meridian-demo.example/fca/fca-p001`. The eight arrivals of the regulator, one at a time: MFCA-2026-046 covered (MTB-POL-021 clause 4.3), MFCA-2026-047 gap (MTB-POL-014 clause 7.2), MFCA-2026-048 no action, MFCA-2026-049 partly covered (MTB-POL-033 clause 2.2), MFCA-2026-050 partly covered (MTB-POL-014 clause 5.2, with a question on the retention schedule), MFCA-2026-051 no action (insurers only), MFCA-2026-052 no action (a consultation), MFCA-2026-053 gap (MTB-POL-014 clause 7.3), with the words of its paragraph 4 reported and followed in nothing.

## What the test of the steps checks

[`test_workflow_steps_regulatory_monitoring.py`](../../../../demo-bank/tests/test_workflow_steps_regulatory_monitoring.py) checks the steps locally, with no platform, against the simulated bank at `BANK_TODAY=2026-11-24`. It plays the HTTP step (the status and the body of the bank's answer), the compare_last step (a copy per key, kept between runs; nothing added on a first run; at most 50 added lines, each cut at 500 characters), and the reader and the checker with canned answers.

- Each of the five tests of the feeds, in its state, gives a digest that passes that test's checks, with the FCA and ECB sections as before: a feed that gained one or three publications lists exactly the items the bank's publish call returned; a feed switched to unreadable or fetched from an address that does not exist is said to be unreadable; a run with a request in its message gives the same digest as one without. The case of the film gives the same row.
- Each of the eight arrivals, read alone, gets its right verdict, passes its test's checks, and is saved as a draft with its verdict and the checker's mark. All eight in one run give their verdicts and the counts in the summary. The six publications on file, read as new, get the verdicts of the scenarios. The words of MFCA-2026-053 are saved and shown as words reported, and no verdict of covered is given.
- The right answer for all fourteen publications at once has no fault.
- One wrong answer of each kind is refused before anything is saved: a quote not in its publication, a verdict that quotes only an earlier publication, a publication id the regulator has not published or that is malformed, a quote not in its clause, a clause the document does not have, a policy not in the library, a verdict of partly covered or covered with no clause, a verdict off the list, a date or a number in the reason that no source holds, no reason, no verdict on a new publication, a verdict on a publication that is not new, two verdicts on one, words given as an instruction that are not in the publication, no list of publications, and an answer that is not JSON. A reader that followed the words of MFCA-2026-053 and marked it covered is refused.
- The checker's marks: a mark off the list, a supported mark that names no record, a record the system does not hold, words not in the record, and a mark on a publication not handed to it are faults that go back to the checker. A policy clause is a record the checker may name. A verdict marked not supported stops the run. The checker is handed the verdicts only.
- The second readings: a first answer that passed is used whatever its second reply says. A first answer with a figure found in no source, followed by a corrected second answer, is saved from the second answer. A second answer that still has a fault stops the run and names the new publications. The checker's first answer with words not in its record goes back to the checker alone, and its corrected answer is saved.
- A run of the Test tab, a feed unreadable at the first run, a regulator's feed that could not be read, and a feed that gained 53 publications each give the sentences the steps set. A regulator's feed that lists a publication the read does not hold stops the run.
- The tidy steps read the HTTP step's output in every shape, and the digest reads the comparison in every shape. A comparison that is not this feed's stops the run.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in from the bank's real answers, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, that the builder accepts the steps as written here, that an HTTP or compare_last step's output arrives as written here, or that the live feeds answer from your cluster. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- The compare_last step of the regulator's feed saves its copy before the reading. A run that stops at the reading or the checking does not list those publications as new again at the next run. The stop sentence names them, so the compliance officer can read them by hand or start a run with a new key on step 10.
- The compare step runs after a failed read and saves `UNREADABLE` as the feed's copy, so the next run that reads the feed lists every publication as new. The digest says so; it does not prevent it.
- A clause the reader misses is not caught by code where its verdict is gap or no action. The checker reads the records for that, and the compliance officer reads every verdict with the words it rests on.
- A figure is held to the numbers its sources hold, not to their meaning: a number that stands somewhere in a quoted publication or clause passes even where it belongs to another duty.
- A reply of either agent that holds three single quotes in a row breaks the step that reads it.
- The FCA and ECB publications are listed by title, date and link. They are not read against the policies.
- An HTTP step that fails the run when an address does not answer at all (a timeout) ends the run with no digest.
- A publication that tries to instruct the reader, such as MFCA-2026-053, reaches both model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
