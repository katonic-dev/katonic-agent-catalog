# Security Incident Fact Sheet

Reads one security incident with its recorded facts and lists the facts any notice is written from, so that the incident lead and risk and compliance work from one sheet: when it was detected and by which alert, the earliest known activity, the systems and the types of data affected, the counts of people, and its containment, each stated from the records or marked not yet known. It drafts no notice.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The incident lead, by a call, when a fact sheet is wanted for an incident |
| How people meet it | Work Room, Automations, with the form; the incident lead reads the result |
| Reads from | The company's security incident register: the incident as held, and each fact a notice is written from, stated or marked not yet known, in one read |
| Changes | Saves a draft fact sheet. The incident is unchanged; no notice is written or sent. |

## What it does

- Reads the incident, every time. One read gives the incident as held and what the system worked out: one standing and one sentence for each fact.
- Writes one row for each fact, in the order of the fact sheet rules, with the system's sentence and its standing as the mark: known or not yet known.
- Names the alert that detected the incident and how long before the case was opened, or says that no alert is named.
- Holds a count of 0 as a known fact, and a count that is not recorded as not yet known.
- Says how many facts are not yet known.
- Saves the fact sheet as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Draft a notice to a regulator, a customer or anyone else.
- Estimate a count or guess a type of data.
- Say whether anyone must be notified.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security incident register's fields and sentences.
- The company's security incident register, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft fact sheet. For the incident lead. No notice written.", a five-column table (#, Fact, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Incident Fact Sheet".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A call. The incident lead's case tool calls it with the incident's id when a fact sheet is wanted. The simulated company has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEIN-7101`: A mail account taken over, contained: the types of data are known, the counts of people are not. Proposal: for the incident lead, find out the facts marked not yet known, then confirm the fact sheet.
- `SEIN-7102`: An open incident on two hosts: no data known to have left, the types of data not yet recorded. Proposal: for the incident lead, find out the facts marked not yet known, then confirm the fact sheet.
- `SEIN-7103`: A blocked attempt, closed: no alert named, no data affected, every fact known. Proposal: for the incident lead, confirm the fact sheet before any notice is written from it.
- `SEIN-7104`: A cloud access key misused: data of 100 people has left, and the incident is not yet contained. Proposal: for the incident lead, confirm the fact sheet before any notice is written from it.
- `SEIN-7199`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The incident lead confirms the facts and finds out what is not yet known. Risk and compliance decides who is notified and writes any notice. The agent decides nothing, writes to no one and changes nothing.
