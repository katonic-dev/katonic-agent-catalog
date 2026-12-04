# Compliance Risk Assessment Preparation

Reads the compliance risks of an assessment round and prepares the assessment form for each, so that the risk owner rates from a complete picture: one row for each risk with last year's rating and the evidence since, or that it is rated for the first time, each with the sentence of the company's compliance system. Every law and regulator here is simulated. It suggests no rating.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when the compliance officer opens an assessment round |
| How people meet it | Work Room, Automations, with the form; the risk owners reads the result |
| Reads from | The company's compliance system: the assessment round as opened, the compliance risks, last year's ratings and the obligations, with the incidents and indicators of the risk register and the open findings of internal audit, in one read |
| Changes | Saves a draft compliance risk assessment. The compliance risks and last year's ratings are unchanged; no rating is given. |

## What it does

- Reads the assessment round, every time. One read gives the round as opened and what the system worked out: one standing and one sentence for each compliance risk.
- Writes one row for each compliance risk, with the system's sentence and its standing as the mark: new evidence, first assessment or nothing new.
- Gives last year's likelihood and impact, and the day they were given.
- Names each incident, indicator reading over threshold and open finding since.
- Saves the compliance risk assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Suggest a likelihood, an impact or a rating.
- Say a risk went up or down.
- Change a compliance risk or last year's rating.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the compliance system's fields and sentences.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft compliance risk assessment. For the risk owners and the compliance officer. No rating given.", a five-column table (#, Compliance risk, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Compliance Risk Assessment Preparation".
- **The form.** One field, "Assessment round": the assessment round's id.
- **What else starts it.** A webhook. When the compliance officer opens an assessment round, the arrival `assessment-round` calls the workflow's webhook with the assessment round's id. On the simulated company, `POST /admin/simulate/assessment-round` makes one arrive, numbered from `RXCA-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXCA-9801`: The plant's safety risk: an injury at press 4 and the injury count over its threshold twice. Proposal: for the risk owners, evidence has arrived since last year's rating: rate each risk with it beside last year's.
- `RXCA-9802`: Payment fraud: call-backs missed three months running and the audit finding still open; pricing was never rated. Proposal: for the risk owners, evidence has arrived since last year's rating: rate each risk with it beside last year's.
- `RXCA-9803`: Bribery in tendering: a quiet year. Proposal: for the risk owners, nothing was logged since last year's rating: rate each risk with last year's beside it.
- `RXCA-9804`: Monitoring of employees was never rated; leavers' access has an open audit finding. Proposal: for the risk owners, evidence has arrived since last year's rating: rate each risk with it beside last year's.
- `RXCA-9805`: The full round: every compliance risk of the company. Proposal: for the risk owners, evidence has arrived since last year's rating: rate each risk with it beside last year's.
- `RXCA-9199`: the system holds no such assessment round. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The risk owner rates each compliance risk, and the compliance officer reviews the ratings. The agent decides nothing, writes to no one and changes nothing.
