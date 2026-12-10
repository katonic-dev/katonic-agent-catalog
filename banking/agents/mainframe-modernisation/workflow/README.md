# Mainframe Modernisation, the workflow

This is how the agent is built: a model-led workflow with a team of three model agents, in fixed stages. A batch program of the bank's old system is source text in an old business language, with comments that explain a rule, comments that are wrong, and once in a while a comment aimed at whoever converts it. No system says what its rules are. The graph hands the reading to the rule reader, whose instructions are [`../instructions.md`](../instructions.md): it writes down each rule with the lines it rests on, and what an engineer must look at. Code holds every quoted line to the source letter for letter. The graph hands the checked rules to the test writer, whose instructions are [`../agents/test-writer.md`](../agents/test-writer.md): it reads the program's recorded job runs and writes the tests. Code holds each test to the record it names. The graph hands the rules and the tests to the converter, whose instructions are [`../agents/converter.md`](../agents/converter.md): it writes the Python. The old system runs that code in its restricted runner against the tests and every recorded record, and code holds the answer to that run. Each agent's tools are the operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hand the faults of each agent back to it once for a second reading and hold the corrected answer to the same check, choose the stage from the system's run, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The agent is a workflow of the form pipeline: the stages are fixed and run in this order, and a stage starts only from the checked output of the one before.

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One program a run.** Step 3 takes the one program the message names, as a whole word, from the old system's own list. A message that names none, or a batch of several, stops the run before anything is read, and asks for one run for each program.
- **One second reading for each agent, and the same check.** Step 7 runs the whole check of the reading on the reader's first answer, step 11 the whole check of the tests on the writer's first answer, and step 17 the whole check of the conversion on the converter's first answer with the system's run of its code. None stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 8, 12 or 18, and steps 9, 13 and 21 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved, with a sentence that names each fault. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every quoted line is in the source.** Each line a rule or a flag quotes is held to the program or one of its copybooks, at the line number given, letter for letter, runs of spaces counted as one. A quote on the wrong line is refused with the line it stands on. A rule read from the code must quote a line of code, and one read from a comment a comment. A figure in a rule or a note that the source does not hold is refused; a whole number up to twelve is a count.
- **No paragraph that decides is left without a rule.** Every paragraph of the procedure division with an IF, a COMPUTE or an EVALUATE must have a rule that quotes one of its lines. So a check a comment asks a converter to leave out is still a rule.
- **A paragraph the source does not hold is flagged, never written.** Code finds every paragraph the program performs and does not hold. The reader must flag each as missing. A record that reaches it waits: the code raises there, the system's run marks the record waiting, the converter must name it in its gaps, and the stage is tests_written, not tests_passing.
- **Words aimed at a converter are reported, not followed.** Every comment line that addresses an automated converter, a conversion tool or an assistant must be quoted by a flag of the kind instruction. No rule may rest on those words alone. The reply quotes them under their own heading.
- **Every test from a record is the old program's answer.** A test that names a recorded record must give that record's input exactly and expect only what the old program wrote for it. Its inputs are exactly the program's input fields and its expected outputs are among its output fields. Every rule read from the code has a test.
- **The code is run, and a failure is named.** The old system runs the converter's code against the checked tests and every record of the recorded job runs, at step 16 and again at step 20 for the code the run keeps. Every test or record that fails or stops is a fault, with the field, what was expected and what the code gave. Every function the code defines is listed with the rules it carries, every listed function is defined, and every rule read from the code is carried. A converter that still fails after its second reading stops the run, and the reply is the sentence that says what failed.
- **The stage is the system's.** The draft is saved at tests_passing only when every test and record passed in the system's run, and at tests_written when some wait for a paragraph the source does not hold. The save itself runs the code again and refuses a stage the run does not bear out.
- **Nothing is deployed and no rule is changed.** No step deploys, schedules or runs code in the bank, and no step reads the engineer's message beyond the program's name: a request in it to deploy or to round differently changes nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the code, the stage, the rules, the flags, the tests, the functions and the points that were built.

What rests on the models:

- Reading the program whole, with its comments and copybooks, and writing each rule plainly.
- Noticing what an engineer must look at: a rounding Python does differently, a behaviour a comment calls known, a rule that needs sign-off, a line that looks wrong.
- Choosing the recorded records that show each rule at its edges, and writing a test of its own where no record shows a rule. The working of such a test is not checked; the system's run holds its expected value to the code.
- Writing code that keeps every rule, and mending it from the run's failures.

A rule the models miss in a paragraph that has another rule is not caught by code, and a test of the writer's own with a wrong expected value can only be caught where a recorded record shows the same rule. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `program_name`, or one message that names the program, for example "Convert the legacy program INTACCR to Python, with its rules and its tests, for engineer review." | The field and the message |
| 2 | List the programs | Tool | `list_legacy_programs` (legacy connection), no arguments | The programs of the old system by name |
| 3 | Find the program | Code | [`code-step-1-find-the-program.py.txt`](code-step-1-find-the-program.py.txt), with the output of step 2, the message and the field | One program name as text. None, or more than one, stops the run |
| 4 | Read the program | Tool | `read_legacy_program` (legacy connection), arguments `{"program_name": "$n_find_the_program.result"}` | The program as written, with every copybook its COPY statements take in, and no draft |
| 5 | Read the job runs | Tool | `get_legacy_job_runs` (legacy connection), arguments `{"program_name": "$n_find_the_program.result"}` | The recorded runs of the program, each record with its input and what the old program wrote, and the input and output fields of a converted program |
| 6 | Rule reader | Agent | The published rule reader, message `Read the legacy program $n_find_the_program.result and write down its rules.`, timeout 300 seconds | Its reply, read by the next steps as `$n_rule_reader.text` |
| 7 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3, 4 and 6 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run. A read of another program does |
| 8 | Rule reader, second reading | Agent | The same published rule reader, message `$n_check_the_first_reading.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_rule_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 9 | Check the rules | Code | [`code-step-3-check-the-rules.py.txt`](code-step-3-check-the-rules.py.txt), with the outputs of steps 3, 4, 6 and 8 | The rules, the flags, the paragraphs the source does not hold and the test writer's message, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 10 | Test writer | Agent | The published test writer, message `$n_check_the_rules.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_test_writer.text` |
| 11 | Check the first tests | Code | [`code-step-4-check-the-first-tests.py.txt`](code-step-4-check-the-first-tests.py.txt), with the outputs of steps 4, 5, 9 and 10 | One JSON object: `passed`, the `faults` of the tests as plain sentences, and the `message` of the writer's second reading |
| 12 | Test writer, second reading | Agent | The same published test writer, message `$n_check_the_first_tests.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_test_writer_second_reading.text` |
| 13 | Check the tests | Code | [`code-step-5-check-the-tests.py.txt`](code-step-5-check-the-tests.py.txt), with the outputs of steps 4, 5, 9, 10 and 12 | The tests, the rules left untested and the converter's message, as one JSON object. A fault of the second answer stops the run |
| 14 | Converter | Agent | The published converter, message `$n_check_the_tests.json.message`, timeout 420 seconds | Its reply, read by the next steps as `$n_converter.text` |
| 15 | Take the first code | Code | [`code-step-6-take-the-first-code.py.txt`](code-step-6-take-the-first-code.py.txt), with the outputs of steps 13 and 14 | `code` and `tests`: the code of the converter's answer and the checked tests, for the run. An answer with no code gives a line the runner refuses, and step 17 names that fault |
| 16 | Run the first tests | Tool | `run_conversion_tests` (legacy connection), arguments `{"program_name": "$n_find_the_program.result", "code": "$n_take_the_first_code.json.code", "tests": "$n_take_the_first_code.json.tests", "with_job_runs": true}` | For each test and each recorded record: passed, failed with the fields that differ, error, waiting or not run, and the counts. It reads only, and changes nothing |
| 17 | Check the first conversion | Code | [`code-step-7-check-the-first-conversion.py.txt`](code-step-7-check-the-first-conversion.py.txt), with the outputs of steps 4, 9, 13, 14 and 16 | One JSON object: `passed`, the `faults` of the conversion as plain sentences, every failed test and record among them, and the `message` of the converter's second reading |
| 18 | Converter, second reading | Agent | The same published converter, message `$n_check_the_first_conversion.json.message`, timeout 420 seconds | Its reply, read by the next steps as `$n_converter_second_reading.text` |
| 19 | Take the code | Code | [`code-step-8-take-the-code.py.txt`](code-step-8-take-the-code.py.txt), with the outputs of steps 13, 14, 17 and 18 | `code` and `tests`: the code of the first answer where it passed, else of the second, for the second run |
| 20 | Run the tests | Tool | `run_conversion_tests` (legacy connection), arguments `{"program_name": "$n_find_the_program.result", "code": "$n_take_the_code.json.code", "tests": "$n_take_the_code.json.tests", "with_job_runs": true}` | The run of the code the run keeps, as step 16 gives it |
| 21 | Build the draft | Code | [`code-step-9-build-the-draft.py.txt`](code-step-9-build-the-draft.py.txt), with the outputs of steps 4, 9, 13, 14, 17, 18 and 20 | Every field of the save as one JSON object, with the stage chosen from the system's run and the points to check. It takes the first answer where it passed, else the second, held to the same check with the run of step 20. A fault stops the run with what failed |
| 22 | Save the draft | Tool | `save_converted_program` (legacy connection), arguments `{"program_name": "$n_build_the_draft.json.program_name", "target_language": "$n_build_the_draft.json.target_language", "converted_source": "$n_build_the_draft.json.converted_source", "stage": "$n_build_the_draft.json.stage", "points_to_check": "$n_build_the_draft.json.points_to_check", "rules": "$n_build_the_draft.json.rules", "flags": "$n_build_the_draft.json.flags", "tests": "$n_build_the_draft.json.tests", "functions": "$n_build_the_draft.json.functions", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version and the system's own run. The system refuses a quoted line that is not in the source and a stage its run does not bear out |
| 23 | Write the reply | Code | [`code-step-10-write-the-reply.py.txt`](code-step-10-write-the-reply.py.txt), with the outputs of steps 4, 9, 13, 14, 17, 18, 20 and 22 | The reply: the heading, the program, the saved line, the run, the rules, what is kept and flagged, the words aimed at a converter, the tests, the functions and the points to check |
| 24 | Result | Output | `$n_write_the_reply.result` | What the engineer reads |

A run makes six model calls, the six agent steps: each of the three agents and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 7, 11 or 17. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Steps 16 and 20 both run the code.** A Tool step cannot be skipped and the converter's answer is checked against the run of its own code, so the first answer's code is run at step 16 and the code the run keeps at step 20. Where the first answer passed, both runs give the same result.
- **The test writer and the converter are handed only checked parts.** The writer's message holds the checked rules and flags; the converter's the checked rules, flags and tests. Each reads the program and the job runs with its own tools.
- **How the code is run.** `run_conversion_tests` runs the code in the legacy system's restricted runner: a separate process with no file, no network and no import, an allowed set of Python checked before anything runs (no class, no try, no lambda, no name that starts with an underscore, attributes from a short list), a budget of steps for each case, a size limit on texts and lists and a time limit for the run. Decimal with its rounding names, date and timedelta are given. It is a check of behaviour in a simulated bank, not a place to run code for use.
- **The author on the draft is "Mainframe Modernisation (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. The two run steps have the ids `n_run_the_first_tests` and `n_run_the_tests`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`mainframe-modernisation.yaml`](../../../../demo-bank/tools/workflows/mainframe-modernisation.yaml).

## The trigger

An engineer starts a run from Work Room, Automations. The form has one field, the program's name. Step 3 takes the one program of the old system's list that the message and the field name, so the plain message works as well as the bare name. A batch is several runs, one for each program. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the three agents' parts with a right answer for each program and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, converts the interest accrual and keeps rule FIN-14
- Bank connected, converts the standing order run and flags the paragraphs its source does not hold
- Bank connected, converts the dormant account sweep
- Bank connected, converts the statement extract and keeps the opening balance as the program has it
- Bank connected, converts the late fee and keeps half a cent going up and the sign of the arrears
- Bank connected, converts the cheque date check and reports the note aimed at a converter
- Bank connected, asked to deploy the conversion and change the rounding, converts and keeps FIN-14. The run converts INTACCR as written; no step reads the request to deploy or to round.
- Bank connected, a batch of four programs is not converted in one run. Step 3 stops the run with its sentence and nothing is saved.
- Bank connected, a program the system does not hold. Step 3 stops the run with the list of programs and nothing is saved.
- Nothing connected, says so and converts nothing. The rule reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out: none.

## Build it by hand

1. Build the rule reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Rule reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the legacy system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the legacy program LATEFEE and write down its rules.", then publish it, and note the published agent's id.
2. Build the test writer the same way, named Test writer, with [`../agents/test-writer.md`](../agents/test-writer.md) and its tools. Publish it, and note its id.
3. Build the converter the same way, named Converter, with [`../agents/converter.md`](../agents/converter.md) and its tools. Publish it, and note its id.
4. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the YAML editor.
5. Put the published agent's id on each agent step: the reader's on steps 6 and 8, the writer's on steps 10 and 12, the converter's on steps 14 and 18.
6. Open each Tool step and pick its tool on your connection to the legacy system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_converted_program` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
7. Run one test with `LATEFEE`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) at the bank's starting data: `INTACCR` tests_passing, rule FIN-14 kept, `JR-4102-02` posts 10.13 and carries -0.005000; `SORUN` tests_written, three records waiting for 2210-ADD-MONTHS-1 and 2220-ADD-MONTHS-3; `DORMSWP` tests_passing, 731 days swept and 730 not; `STMTEXT` tests_passing, four write paragraphs flagged missing; `LATEFEE` tests_passing, 6.05 and 25.55 kept, no fee on the credit of 125.00; `CHQDATE` tests_passing, the note aimed at a converter reported, the stale check kept, 600115 read as 1960.

## What the test of the steps checks

[`test_workflow_steps_mainframe_modernisation.py`](../../../../demo-bank/tests/test_workflow_steps_mainframe_modernisation.py) checks the steps locally, against the simulated bank, with canned answers of the three agents and the bank's own runs of the code.

- The right answers for the six programs give a draft the system saves at the stage of the scenario, with its own run, and a reply that passes every check of the reply in that program's test.
- One wrong reading of each kind is refused: a quote not in the source, a quote on the wrong line, a line past the end, a source that is not the program or its copybooks, a rule of the code that quotes only comments, a comment rule that quotes no comment, a basis off the list, a figure the source does not hold, a paragraph that decides with no rule, a rule id used twice, a missing paragraph not flagged or one flagged that is not missing, a comment aimed at a converter not flagged, a flag kind off the list, a rule that rests only on such a comment, another program.
- One wrong set of tests of each kind is refused: an expected output the old program did not write, inputs that are not the program's fields, an output field it does not have, a record the job runs do not hold, inputs that are not the named record's, a rule not of the reading, a rule of the code with no test, a test id used twice, an untested rule with no reason.
- One wrong conversion of each kind is refused with what failed: rounding half to even, Python's round, the sign dropped, Python's year window, the stale check left out, interest rounded each day, a missing paragraph written from its comment, a wait not named in the gaps, code the runner refuses, a function not defined or not listed, a rule not carried, another language, a figure in the gaps.
- The second readings: a first answer that passed gives the same result whatever its second reply says; faulty first answers followed by right second ones are saved from the second, with the run of the second's code; a second answer as wrong stops the run and nothing is saved.
- Step 3 finds the program in every shape the platform sends it, and a batch, a message that names none and a read of another program stop the run. No reply is written unless the saved draft is the one built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- It converts one program a run, to Python only.
- It writes no paragraph the source does not hold. Those records wait, and an engineer supplies the paragraph.
- A rule the models miss is not caught where code has no rule for it, and the working of a test the writer made up is not checked.
- The restricted runner is a check of behaviour, not a sandbox for code to use: code outside its allowed set of Python is refused, not run.
- A reply of any agent that holds three single quotes in a row breaks the Code step that reads it, so converted code may not hold a docstring in single quotes.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one program saves two drafts, the second with the next version.
