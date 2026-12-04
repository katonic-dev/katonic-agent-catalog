# Cloud Cost Anomaly Note

Reads the provider's daily cost report of a cloud account and prepares a note with one row for each cost line the report lists, so that the cloud cost lead knows each cost that broke its expected range and what matches it: matched where a deployment or a change of a cost centre tag on record matches the cost, no match where nothing does, within range where the cost is not more than 25% and USD 20 above the average of the 14 days before, and rules silent where a line has too few days of cost, each with who the note goes to and the sentence of the company's cloud system. It changes no resource and no tag, and sends no note.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The cloud system, when the provider's daily cost report of a cloud account arrives |
| How people meet it | Work Room, Automations, with the form; the cloud cost lead reads the result |
| Reads from | The company's cloud system: the daily cost report as written, each cost line it lists with its cost by day, the deployments and the tag changes on record, with the system's measure of each line, in one read |
| Changes | Saves a draft cost anomaly note. The report, the costs, the resources and the tags are unchanged; nothing is resized or stopped and no one is told. |

## What it does

- Reads the daily cost report, every time. One read gives the report as written (the cloud account, the day and the cost lines it lists) and what the system worked out: the costs that broke their range, those matched and not matched, and one standing and one sentence for each cost line.
- Writes one row for each cost line the report lists, in the report's order, with the system's sentence, which gives the cost, the average of the 14 days before, how far above it the cost is, what matches and who the note goes to, and its standing as the mark: matched, no match, within range or rules silent. It works out no average of its own.
- Marks a cost exactly 25% above its average as within range, and one that is more than 25% above but less than USD 20 above as within range too.
- Marks a cost that breaks its range as matched where a deployment made on the day or in the 2 days before touched resources tagged with its cost centre, or a resource's cost centre tag was changed to it on the day or the day before.
- Marks a cost that breaks its range with nothing on record that matches as no match, and names what came close and why it does not match.
- Names the manager of the cost centre as the person the note goes to, or the owner of the account where the line carries no cost centre tag.
- Marks a line with a cost on fewer than 14 of the days before as a case the rules hold nothing for.
- Saves the cost anomaly note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change a resource or a tag, or stop anything.
- Send the note to an owner.
- Say what caused a cost, or that a cost was a mistake.
- Work out an average, a percent or an amount of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the cloud system's fields and sentences.
- The company's cloud system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft cost anomaly note. For the cloud cost lead. Not issued.", a five-column table (#, Cost line, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cloud Cost Anomaly Note".
- **The form.** One field, "Daily cost report": the daily cost report's id.
- **What else starts it.** A webhook. When the provider's daily cost report of a cloud account arrives in the cloud system, the arrival `cost-report` calls the workflow's webhook with the daily cost report's id. On the simulated company, `POST /admin/simulate/cost-report` makes one arrive, numbered from `CDR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CDR-8701`: The production account, with a cost matched by a deployment made exactly 2 days before, one matched by a tag change the day before, and one exactly 25% above its average. Proposal: for the cloud cost lead, each cost that broke its range has a deployment or a tag change that matches it.
- `CDR-8702`: The development account, with a cost exactly USD 20 above its average and a deployment made 3 days before: no match. Proposal: for the cloud cost lead, a cost broke its range and nothing on record matches it.
- `CDR-8703`: The staging account, with a cost 30% above its average but only USD 9 above it: every cost within its range. Proposal: for the cloud cost lead, every cost is within its range.
- `CDR-8704`: The data platform account, with a cost line that is 13 days old: rules silent. Proposal: for the IT manager, the rules do not cover a cost.
- `CDR-8705`: The staging account two days before the company date, with an untagged cost five times its average and a deployment on the day for another cost centre: no match. Proposal: for the cloud cost lead, a cost broke its range and nothing on record matches it.
- `CDR-8799`: the system holds no such daily cost report. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The cloud cost lead decides what is sent, and to whom. The manager of the cost centre, or the owner of the account, decides what is done about a cost. The IT manager decides where the cost anomaly rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
