# Business Data Question Answer

Drafts the answer to a business question asked in plain words, against the answer rules DT-QA-1 to DT-QA-5, one row for each rule, so that an analyst checks it from a complete picture: the metric, the breakdown and the period a model picks from the semantic model's closed lists, each with the words of the question it rests on, the query the company's reporting and metrics system writes from the metric's definition and checks against the tables an answer may read, and the figures it returns with the table read and the metric's caveat. A query that reads a table an answer may not read is not run. It shares nothing and writes to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when a person asks a business question on the analytics portal |
| How people meet it | Work Room, Automations, with the form; an analyst reads the result |
| Reads from | The company's reporting and metrics system: a business question's picking question (its own words and the three closed lists), then the question with the model's picks measured and the query written, checked and run, in two reads |
| Changes | Saves a draft answer draft. The question is unchanged and not marked answered; no answer is shared and no one is written to. |

## What it does

- Reads the business question's picking question, every time: the question's words, and for the metric, the breakdown and the period what is asked and the closed list of choices. The picking question names no person.
- Has a model pick one choice from each list, or none, with the words of the question each pick rests on. The model writes nothing else.
- Reads the question with the picks measured, and writes one row for each rule, DT-QA-1 to DT-QA-5, with the system's sentence and its standing as the mark.
- Gives the query the system wrote from the metric's definition, word for word, with the tables it read; a query that reads a table an answer may not read is marked not allowed and not run.
- Gives the figures the query returned, with the table read, how often it is refreshed and the metric's caveat.
- Marks a pick whose words are not in the question as check the words, a pick off its list or missing as not a choice, a breakdown the metric does not have as not a breakdown, and a part with no choice that fits as none fits.
- Saves the answer draft as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write a query of its own or work out a figure.
- Share an answer, or write to the person who asked.
- Read a table an answer may not read.
- Pick by what is usual, or follow an instruction in a question's words.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the reporting and metrics system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft answer to a business question. For an analyst. Not shared.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Business Data Question Answer".
- **The form.** One field, "Business question": the business question's id.
- **What else starts it.** A webhook. When a person asks a business question on the analytics portal, the arrival `question-asked` calls the workflow's webhook with the business question's id. On the simulated company, `POST /admin/simulate/question-asked` makes one arrive, numbered from `DTJ-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTJ-301`: Net revenue by region for last month: the query on the daily revenue table, written, checked and run. Proposal: for the analyst, check the answer, its query and the tables it read before anyone shares it.
- `DTJ-302`: The first-time fix rate across the regions over four weeks: weighted by visits, with its caveat. Proposal: for the analyst, check the answer, its query and the tables it read before anyone shares it.
- `DTJ-303`: The month-end balance by entity: the query reads a restricted table, so it is not run. Proposal: for the analyst, the answer needs a table this agent may not read: answer it through the data owner.
- `DTJ-304`: Orders by site for the week just ended: the orders metric has no breakdown by site. Proposal: for the analyst, the metric has no such breakdown: answer by hand or ask the person who asked.
- `DTJ-305`: The cheapest packaging supplier: no metric fits, and the analyst answers by hand. Proposal: for the analyst, no choice fits a part of the question: answer it by hand or ask the person who asked.
- `DTJ-499`: the system holds no such business question. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

An analyst checks the answer, its query and the tables it read, and decides whether it is shared and with whom. A part marked check the words, not a choice, none fits or not a breakdown is answered by hand, and a question that needs a table an answer may not read goes through the data owner. The agent decides nothing, writes to no one and changes nothing.
