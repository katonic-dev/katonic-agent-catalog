# New Source Onboarding Plan

Reads the profile of a sample from a new source and its catalogue entry as proposed, and prepares the ingestion plan against the rules DT-NS-1 to DT-NS-5: the key, or that the sample shows none; each column with its empty values, its range and the check proposed; each column likely personal data by its name or by the pattern of its values; and the load pattern, each with the sentence of the company's pipelines and data quality system. It builds no pipeline, loads nothing and classifies no column.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a sample of a new source has been profiled |
| How people meet it | Work Room, Automations, with the form; the data engineer reads the result |
| Reads from | The company's pipelines and data quality system: the new source as profiled, with its catalogue entry as proposed and each column's type, distinct and empty values, range and sampled values, measured, in one read |
| Changes | Saves a draft onboarding plan. No pipeline is built, nothing is loaded and no column is classified. |

## What it does

- Reads the new source, every time. One read gives the source as profiled (its catalogue entry and the profile of its sample) and what the system worked out: one standing and one sentence for the key, each column and the load pattern.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names the key, or that the sample shows none with the nearest column.
- Gives each column its empty values, its range and the check proposed.
- Names each column likely personal data, with the pattern matched.
- Gives the load pattern.
- Saves the onboarding plan as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Build a pipeline, load data or classify a column.
- Say whether the source should be accepted.
- Write to the source owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft onboarding plan. For the data engineer. Not accepted.", a five-column table (#, Part of the plan, What the sample shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "New Source Onboarding Plan".
- **The form.** One field, "New source": the new source's id.
- **What else starts it.** A webhook. When the pipelines and data quality system profiles a sample of a new source, the arrival `new-source` calls the workflow's webhook with the new source's id. On the simulated company, `POST /admin/simulate/new-source` makes one arrive, numbered from `DTNS-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTNS-301`: A supplier file with contact names and emails and a time of change. Proposal: for the data engineer, have the privacy steward classify each likely personal data field before accepting.
- `DTNS-302`: A price list where a product code repeats and there is no time of change. Proposal: for the data engineer, the sample shows no key: settle one with the source owner before accepting.
- `DTNS-303`: A product returns feed with a return number and a time of change. Proposal: for the data engineer, accept or reject the source from the plan.
- `DTNS-499`: the system holds no such new source. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data engineer accepts or rejects the source, and the privacy steward classifies any likely personal data field. The agent decides nothing, writes to no one and changes nothing.
