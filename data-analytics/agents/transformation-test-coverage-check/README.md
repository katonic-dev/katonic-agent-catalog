# Transformation Test Coverage Check

Reads a pull request to the transformation code, the tests of the models it touches and their quality incidents of the last 90 days, and lists against the rules DT-TC-1 to DT-TC-4 each changed model with the tests it keeps once merged, each changed model left with no test, each test the pull request removes, and each critical model built from a changed one, with its owner and tests, each with the sentence of the company's pipelines and data quality system. It approves, merges and changes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a pull request to the transformation code is opened |
| How people meet it | Work Room, Automations, with the form; the reviewer reads the result |
| Reads from | The company's pipelines and data quality system: the pull request as opened, with the tests of each model it changes, the tests it adds and removes, the quality incidents of the last 90 days and the critical models downstream by the catalogue's lineage, measured, in one read |
| Changes | Saves a draft test coverage check. The pull request and every test are unchanged; nothing is approved or merged. |

## What it does

- Reads the pull request, every time. One read gives the pull request as opened (its models and the tests it adds and removes) and what the system worked out: one standing and one sentence for each changed model and each critical model downstream.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each changed model left with no test, and each test the pull request removes.
- Gives each changed model its quality incidents of the last 90 days.
- Lists each critical model built from a changed one, with its owner and tests.
- Saves the test coverage check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve, merge or change a pull request or a test.
- Say whether the pull request is safe, or what a test should check.
- Write to the author.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft test coverage check. For the reviewer. Not approved.", a five-column table (#, Model, What the tests show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Transformation Test Coverage Check".
- **The form.** One field, "Pull request": the pull request's id.
- **What else starts it.** A webhook. When a pull request to the transformation code is opened, the arrival `transformation-pull-request` calls the workflow's webhook with the pull request's id. On the simulated company, `POST /admin/simulate/transformation-pull-request` makes one arrive, numbered from `DTPR-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTPR-201`: A change to the orders model that drops the test on order status. Proposal: for the reviewer, ask why each test was removed before approving.
- `DTPR-202`: Stock movements gain a site column and stock cover is recomputed, with no test on stock cover. Proposal: for the reviewer, ask for tests on each changed model left with none before approving.
- `DTPR-203`: The visit model records an outcome code and gains a test on it. Proposal: for the reviewer, approve or ask for more tests: every changed model keeps its tests.
- `DTPR-499`: the system holds no such pull request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The reviewer approves the pull request or asks for tests. The agent decides nothing, writes to no one and changes nothing.
