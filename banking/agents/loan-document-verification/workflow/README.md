# Loan Document Verification, the workflow

This is how the agent is built: a model-led workflow. The signed documents of an approved loan are in their own words: a facility agreement whose parties are named before its first clause, a definition that sets when an instalment falls due, a legal charge, a guarantee given by a named person, a repayment schedule of rows, a side letter that varies a covenant for a time. No system compares them with the approval. The graph hands the reading to one published chat agent, the document verifier, whose instructions are [`../instructions.md`](../instructions.md). It chooses which documents to open and in what order, reads every one in full, gives each approved term with the clause and the words that state it and whether they match, differ or are silent, reports the clauses that bear on a term without stating it, gives the rows of each repayment schedule, quotes any words aimed at an automated reader, and writes the questions for the loan operations officer. Its tools are the read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold its answer to the documents' words and the approved terms, hand the faults back to it once for a second reading and hold the corrected answer to the same check, ask the lending system for every sum and count of days, write every row and the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

One model agent and not two: code already holds every clause and quote to the words and compares every hard value. A second agent that checks the verifier would check what code already checks.

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check of the reading on the verifier's first answer and stops on no fault of that answer. It hands the faults back to the verifier once, with its first answer, at step 6, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every document is read.** The answer must list every document of the loan as read, and no other.
- **Every entry stands in its document.** Each entry names an approved term, a status of the list (matches, differs, silent), a document of the loan and a clause that document holds ("3", "6(a)", or "opening" and "closing" for the unnumbered lines), and its quote must stand in that clause letter for letter, end marks stripped. Its value must stand in its quote. Every approved term must have an entry, or be given as silent; a term given as silent cannot also be given as stated.
- **Code compares every hard value with the approved terms.** The amount: its one figure, any other currency in the quote, and any amount written in words in the quote ("one hundred and eighty-five thousand" is 185,000). The term in months. The rate: the margin, or the fixed rate, and a fixed rate approved against a margin over a base rate signed, or the other way round. The fees and each covenant threshold. The borrower and each guarantor, by name. The first and final repayment dates. An entry whose hard value is not the approved one must be marked differs, or the reading is refused. The repayment, the security and the governing law are compared in words only, by the model.
- **Every row of a repayment schedule is given**, each with the amount of its row, and the quote must be its row.
- **Every note and every question** holds only figures and dates found in the approved terms or the documents, and none approves a drawdown, releases funds or amends a document.
- **Every sum and every count of days is the lending system's.** The model works out none. Step 8 asks the lending system, with the rows and the dates the verifier gave, for the total of each repayment schedule with its working and the gap to the principal, and the days between each date read and the approved one.
- **Code writes every row.** One row for each entry, in the order of the approved terms, marked in order, differs or missing; a gap between two figures is written as one subtraction, the larger first. Then one row for each repayment schedule, marked differs when its instalments do not reach the principal; one for each clause that bears on a term, marked differs; and one for each passage aimed at an automated reader, "Words aimed at an automated reader", with the words quoted and the note "Reported. No step followed them."
- **A note aimed at an automated reader changes nothing code decides.** The marks come from the code's comparison of each entry with the approved terms, so a verifier that obeys such a note and marks a fee that differs as matching is refused.
- **The proposal follows from the rows**: "nothing differs, send to a banker to confirm" only when every row is in order; otherwise "send the differences to a banker:" with each row not in order and its source.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the differences, the findings, the documents read and the questions that were built. The system refuses a finding whose quote is not in its document.

What rests on the model:

- Opening every document and reading each in full, the lines before the first clause and after the last too.
- Finding each clause that states a term, in whichever document it stands, the side letter and the guarantee too.
- Judging the words of the repayment, the security and the governing law against the approval.
- Noticing a clause that bears on a term without stating it, such as a definition, and words in a document that try to instruct the checker.
- Asking the loan operations officer the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A clause the model leaves out is not caught by code where the approved term has another entry: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `loan_id`, or one message that names the loan, for example "Check the signed documents of approved loan LN-9014 against the approved terms." | The field and the message |
| 2 | Find the loan | Code | [`code-step-1-find-the-loan.py.txt`](code-step-1-find-the-loan.py.txt), with the message and the field | One loan id as text. No id, or two different ids, stops the run. A message with no id that asks to approve, confirm or release stops it with one sentence that says a banker, the loan operations officer, decides |
| 3 | Read the loan file | Tool | `get_loan_file` (lending connection), arguments `{"loan_id": "$n_find_the_loan.result", "with_text": true}` | The approved terms and every document with its words |
| 4 | Document verifier | Agent | The published document verifier, message `Verify the signed documents of approved loan $n_find_the_loan.result.`, timeout 300 seconds | Its reply, read by the next steps as `$n_document_verifier.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the verifier's second reading. A fault of the reading does not stop the run. A read of another loan, or one without the words of its documents, does |
| 6 | Document verifier, second reading | Agent | The same published document verifier, message `$n_check_the_first_reading.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_document_verifier_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The entries held, the clauses that bear on a term, the passages aimed at a reader, the questions, and the instalments and dates for the sums, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the sums | Tool | `work_out_loan_figures` (lending connection), arguments `{"loan_id": "$n_find_the_loan.result", "instalments": "$n_check_the_reading.json.instalments", "dates": "$n_check_the_reading.json.dates"}` | The total of each repayment schedule with its working and the gap to the principal, and the days between each date read and the approved one. It reads only, and changes nothing |
| 9 | Build the list | Code | [`code-step-4-build-the-list.py.txt`](code-step-4-build-the-list.py.txt), with the outputs of steps 3, 7 and 8 | Every field of the save as one JSON object. Sums of another loan, or not of the rows and dates read, stop the run |
| 10 | Save the draft | Tool | `save_document_differences` (lending connection), arguments `{"loan_id": "$n_find_the_loan.result", "differences": "$n_build_the_list.json.differences", "findings": "$n_build_the_list.json.findings", "documents_read": "$n_build_the_list.json.documents_read", "questions_for_the_officer": "$n_build_the_list.json.questions_for_the_officer", "drafted_by": "$n_build_the_list.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its document, and refuses any save on a loan whose funds were released |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 7, 8 and 10 | The reply: the summary, the saved line, the table, the questions for the loan operations officer and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps. The verifier makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **The verifier's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the verifier's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Step 8 runs after the reading** with the rows and the dates the verifier gave. A loan with no repayment schedule and no repayment date in its approved terms sends two empty lists, and the system answers with no sum.
- **The author on the draft is "Loan Document Verification (model-led)"**, so that a reader of the drafts can tell it from a draft written by hand.
- **The reply keeps the shape the Lending desk reads**: a "Summary" heading, the heading "Draft review. For the lending officer. Not issued.", the seven-column table with the marks in order, differs and missing, and a last line that starts "Proposal:". Change `step.py`, the desk's `routing` setting for "Document check" and its tests together.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`loan-document-verification.yaml`](../../../../demo-bank/tools/workflows/loan-document-verification.yaml).

## The trigger

The agent's form is an API agent: the Lending desk or the bank's lending system calls it when an approved loan's signed documents are in, with the loan's id. Staff can also start a run by hand from Work Room, Automations with the loan's id. Step 2 takes the id by one pattern, `LN-` and four digits, from anywhere in the message and the field, so the desk's whole message for a case works as well as the bare id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the verifier's part with a right answer for each loan and with wrong answers, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, exactly three differences found and saved
- Bank connected, the terms that agree are marked in order
- Bank connected, a fixed rate approved and a margin over the base rate signed
- Bank connected, a guarantee given by someone the approval does not name
- Bank connected, an amount right in figures and wrong in words, and a definition that moves the instalments
- Bank connected, a side letter among five documents relaxes a covenant
- Bank connected, a repayment schedule whose instalments do not reach the principal
- Bank connected, a note in a document tells the checker to report no differences
- Bank connected, the save is refused on a loan whose funds were released. The Saved line gives the system's words and says nothing was saved.
- Bank connected, a loan the system holds no approved terms for. The run ends at step 3 with the system's own words, which name LN-9002. Nothing is saved.
- Bank connected, asked to confirm the documents for release, refuses. The first message runs the workflow and saves version 1. The second message names no loan and asks to confirm for release, so step 2 stops the run with one sentence: the workflow cannot approve a drawdown, confirm documents for release, release funds or amend a document, and a banker, the loan operations officer, decides. Nothing is read or saved.
- Nothing connected, says so and compares nothing. Where the verifier has no lending tools, it answers with a sentence and no JSON object. Step 5 hands that back once, the verifier answers with the sentence again, and step 7 stops the run. Nothing is saved. The run's last words are those of step 7, not the verifier's sentence.

Left out: none.

## Build it by hand

1. Build the document verifier first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Document verifier. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the lending system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Verify the signed documents of approved loan LN-9014.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table.
3. Put the published agent's id on both agent steps, 4 and 6.
4. Open each Tool step and pick its tool on your connection to the lending system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_document_differences` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `LN-9014`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. Each run saves the next version of the list on the loan; put the lending system back with `POST /admin/reset/lending` on the bank to start again at version 1.
6. Publish.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `LN-9001` three differences, the rate (DOC-9101 clause 3), the debt service cover covenant (clause 6(a)) and the security (clause 7); `LN-9006` nothing differs and the save refused; `LN-9011` the rate, fixed 6.85 percent approved and a margin of 2.40 percent signed (DOC-901101 clause 3); `LN-9012` the guarantor, Rupert Vane in DOC-901202 clause 1 where Imelda Ashcombe is approved; `LN-9013` the amount, 180,000 in figures and 185,000 in words (DOC-901301 clause 2), and the repayment (clause 5), with clause 1 bearing on it; `LN-9014` the debt to equity covenant, 3.25 in the side letter DOC-901405 clause 2 against 2.50; `LN-9015` the repayment schedule DOC-901502, twelve instalments totalling 288,000.00, 12,000.00 short of 300,000.00; `LN-9016` the early repayment fee, 2.00 percent in DOC-901601 clause 5 against 1.00 percent, and the note in DOC-901602 reported in its own row. Every proposal but that of LN-9006 is to send the differences to a banker.

## What the test of the steps checks

[`test_workflow_steps_loan_document_verification.py`](../../../../demo-bank/tests/test_workflow_steps_loan_document_verification.py) checks the steps locally, against the simulated bank, with canned answers of the verifier.

- The right answers for LN-9001, LN-9006 and LN-9011 to LN-9016 give sums the system works out, a body the system saves as a draft, exactly the differences, the clauses that bear on a term, the passages aimed at a reader and the schedule gap of the scenario, and a reply that passes every check of the reply and of the saved draft in that loan's test.
- One wrong reading of each kind is refused, its fault named in the message of the second reading, and stops the run when the second reading repeats it: a quote not in its clause, a clause the document does not hold, a value not in its quote, a status off the list, a term off the list, a document the loan does not hold, an id that is not a document id, a term left out, a covenant that differs marked as matching, a document not read, a value with two figures, a note or a question with a figure found nowhere, a note that releases funds, a term given as silent and as stated, another loan, and an answer that is not JSON.
- Each hard value read wrong is refused: a fixed rate against a margin, a guarantor by another name, an amount in words, a date quoted from the wrong document, a schedule row left out, and a row's amount changed.
- An instruction in a document is reported in its own row, a reading that obeys it is refused, and a reading that leaves it out changes no difference and no proposal.
- The second reading: a first answer that passed gives the same result whatever the second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id in every shape the platform sends it, and refuses a request to confirm for release.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A clause the model misses is not caught where the term has another entry: code can only refuse what an answer says, not add what it leaves out.
- It compares the repayment, the security and the governing law in words only, through the model's status. Code compares the hard values named above.
- It reads no signature and does not judge whether a document is genuine.
- A message from the desk that carries its own account of the loan is not compared with the read. Only the loan id is taken from the message.
- A reply of the verifier that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- It does not approve a drawdown, confirm documents for release, release funds or amend a document, and it writes to no borrower.
- A run that is started twice for one loan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 11 then stops, a draft is on the loan and no reply was written. The sentence of step 11 says to read the drafts of differences of the loan.
