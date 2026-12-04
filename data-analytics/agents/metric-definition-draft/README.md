# Metric Definition Draft

Drafts the specification of a measure in use, against the metric definition rules DT-MD-1 to DT-MD-7, one row for each rule, so that the metric owner approves it from a complete picture: the business term and the formula a model picks from closed lists, each with the words it rests on, whether the formula matches the source SQL and every BI calculation, the grain and filters of the SQL, the owner and a description from the glossary, each with the sentence of the company's reporting and metrics system. It never publishes or certifies a metric.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when a measure in use is put forward for a definition |
| How people meet it | Work Room, Automations, with the form; the metric owner reads the result |
| Reads from | The company's reporting and metrics system: a metric definition question (the words, the SQL, the calculations and the two closed lists), then the request with the model's picks measured and the formula checked, in two reads |
| Changes | Saves a draft metric definition. The semantic layer is unchanged; no metric is published or certified. |

## What it does

- Reads the metric definition question, every time: the request's words, the source SQL and the BI calculations, and for the business term and the formula what is asked and the closed list of choices. The question names no person.
- Has a model pick one choice from each list, or none, with the words each pick rests on. The model writes nothing else.
- Reads the request with the picks measured, and writes one row for each rule, DT-MD-1 to DT-MD-6, with the system's sentence and its standing as the mark.
- Checks the formula against the source SQL and every BI calculation, and names each calculation that differs.
- Gives the grain and filters of the SQL, the owner, and a description from the glossary.
- Saves the metric definition as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Publish or certify a metric, or change the semantic layer.
- Write a description of its own.
- Say which calculation is right, or follow an instruction in the words or the SQL.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the reporting and metrics system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft metric definition. For the metric owner. Not published or certified.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Metric Definition Draft".
- **The form.** One field, "Metric definition request": the metric definition request's id.
- **What else starts it.** A webhook. When a measure in use is put forward for a definition in the reporting and metrics system, the arrival `metric-definition` calls the workflow's webhook with the metric definition request's id. On the simulated company, `POST /admin/simulate/metric-definition` makes one arrive, numbered from `DTMQ-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTMQ-601`: Average order value: net revenue over orders, the same in the SQL and on the daily orders dashboard. Proposal: for the metric owner, approve or change the definition; it is not published or certified.
- `DTMQ-602`: Technician fix rate: weighted by visits in the SQL, a plain average on the league table. Proposal: for the metric owner, a BI calculation works the metric out differently: settle which is right before approving.
- `DTMQ-603`: Stock-out days: no glossary term fits, so no description is given. Proposal: for the metric owner, no choice fits a part: define that part by hand.
- `DTMQ-499`: the system holds no such metric definition request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The metric owner approves or changes the definition. A part marked check the words, not a choice or none fits is settled by hand, and where a calculation differs the owner settles which is right. The agent decides nothing, writes to no one and changes nothing.
