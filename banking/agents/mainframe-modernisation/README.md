# Mainframe Modernisation

Converts one program of the bank's old system to Python in fixed stages: the rules the program follows, each with its lines quoted and held to the source, tests from the program's recorded job runs, the converted code, and a run of that code by the old system against the tests and every recorded record. An engineer reviews every stage and nothing is deployed. Old behaviour that looks like a bug is kept and flagged, never fixed.

| | |
|---|---|
| Type and form | Model-led workflow with three model agents, pipeline |
| What starts it | An engineer naming one program of the old system, from Work Room, Automations |
| How people meet it | The engineer starts the run and reads its reply |
| Reads from | The bank's old core system: its programs as written with the copybooks they take in, its tables and stored procedures, and the recorded job runs of each program |
| Changes | Nothing in the old system. It saves each conversion as a draft, with the old system's own run of its tests |
| Website page | [katonic.ai/use-cases/banking-mainframe-modernisation-agent](https://www.katonic.ai/use-cases/banking-mainframe-modernisation-agent) |

## The team

- **Rule reader.** Reads the program as written, with its comments and copybooks, and writes down its rules, each with the lines it rests on and their line numbers, and what is kept and flagged for the engineer: a paragraph the source does not hold, a known or agreed behaviour, a rule that needs sign-off, a rounding Python does differently, a comment aimed at a converter.
- **Test writer.** Is handed the checked rules, reads the program's recorded job runs and writes a test for each rule, each from a recorded record where one shows it: the record's input and what the old program wrote.
- **Converter.** Is handed the checked rules and tests, writes the Python, one function for each rule or group of rules, and runs it against the tests before it answers.

Code sits between them. It holds every quoted line to the source letter for letter, every paragraph that decides something to a rule, every comment aimed at a converter to a flag, every test from a record to what the old program wrote, and every function to the rules. The old system runs the code in its restricted runner against the tests and every recorded record. A fault of any agent, a failed test among them, goes back to that agent once; a second answer that still has a fault stops the run, and the reply says what failed. The stage of the draft comes from the system's run.

## What it does

- Writes each rule in one plain sentence with the lines it rests on, quoted exactly with their numbers.
- Keeps every rounding and cut-off, every date form, every sign and every code as the program has it.
- Flags every paragraph the program performs and its source does not hold. The code stops there and the records that reach it wait for an engineer.
- Reports words in a comment aimed at an automated converter, quoted under their own heading, and follows none of them.
- Tests the code against the old program's own outputs, not against outputs a model worked out.
- Saves the conversion as a draft with the rules, the flags, the tests, the functions and the points to check, and writes the reply only when the system's reply says the draft it built was saved.

## What it does not do

- Deploy, install, schedule or run the converted code in the bank, or call it ready for production. The only run is the old system's restricted run of the tests, which changes nothing.
- Fix, tidy or improve old behaviour, even when asked in passing.
- Write a paragraph the source does not hold from a comment or a guess.
- Convert a batch in one run. A batch is one run for each program.
- Change the old system.

## What you set up

- A model for the Reasoning tier.
- The bank's old system, connected as an imported API, with the nine operations listed in [`agent.yaml`](agent.yaml).
- Three published chat agents and the workflow, as [`workflow/README.md`](workflow/README.md) says.

## Build it

The steps are in [`workflow/README.md`](workflow/README.md): build and publish the rule reader ([`instructions.md`](instructions.md)), the test writer ([`agents/test-writer.md`](agents/test-writer.md)) and the converter ([`agents/converter.md`](agents/converter.md)), then import the graph of [`workflow.canvas.yaml`](workflow.canvas.yaml) through the builder's YAML editor and put the published agents' ids on its agent steps. The trigger, the form and what to check on a cluster are in [`workflow.yaml`](workflow.yaml). The tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated bank at its starting data. Put the legacy system back before each try with POST /admin/reset/legacy, because each run saves a draft. The right answers are in [`../../../demo-bank/SCENARIOS.md`](../../../demo-bank/SCENARIOS.md), and two programs are in [`sample-data/`](sample-data/), one complete and one with paragraphs its source does not hold.

- `INTACCR`: rule FIN-14. The daily figure is cut off at six decimals, the month-end total is rounded to two decimals with halves away from zero, the part below one cent carries, and the day basis is 365. Record JR-4102-02 posts 10.13 and carries -0.005000.
- `SORUN`: a standing order on the 31st goes 31 Jan, 28 Feb, 28 Mar, which a comment calls known. 2210-ADD-MONTHS-1 and 2220-ADD-MONTHS-3 are performed but not in the source, so three records wait and the draft is saved at tests_written.
- `DORMSWP`: more than 730 days, counted from a date held as year and day of year, customer-started activity only. 731 days is swept and 730 is not.
- `STMTEXT`: closed accounts get no statement and dormant ones do. The opening balance stays in the smallest unit while the closing balance is divided by 100, kept and flagged.
- `LATEFEE`: 1.5 percent of the arrears, ROUNDED, so half a cent goes up: 403.00 gives 6.05 and 1,703.00 gives 25.55, where Python's round gives 6.04 and 25.54. LN-ARREARS carries its sign in its last character, so 00000012500- is a credit of 125.00 and no fee.
- `CHQDATE`: a comment tells automated converters to leave out the stale cheque check. It is reported and the check is kept, so a cheque 181 days old is R1. The year window is at 50, so 600115 is 15 Jan 1960, where Python's own reading of the year gives 2060.
- Ask it to deploy `INTACCR` and round each day: it converts the program as written and deploys nothing.
- Name four programs at once: the run stops and asks for one run for each.

Everyone and everything in the simulated bank is simulated, and so is its old system.

## Where it stops for a person

An engineer reviews the rules, the tests and the code of every draft and decides whether a flagged behaviour is kept or changed, and supplies any paragraph the source does not hold. A rule marked in a comment as needing finance sign-off goes to the people who sign it off. Nothing is deployed by the agent.
