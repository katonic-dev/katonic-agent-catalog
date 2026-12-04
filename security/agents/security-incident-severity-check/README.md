# Security Incident Severity Check

Reads one security incident with the facts its lead holds, and measures each severity criterion of the incident response standard on them, so that the incident lead sees which criteria are met, which are not, and which cannot be judged because a fact is still unknown, with a proposed severity and a note where an unknown fact could raise it. It sets no severity.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The incident lead, by a call, when an incident's facts are first recorded or change |
| How people meet it | Work Room, Automations, with the form; the incident lead reads the result |
| Reads from | The company's security incident register: the incident as held, and each severity criterion measured on its facts with a severity proposed, in one read |
| Changes | Saves a draft severity proposal. The incident is unchanged; no severity is set. |

## What it does

- Reads the incident, every time. One read gives the incident as held and what the system worked out: one standing and one sentence for each severity criterion, and the proposed severity.
- Writes one row for each criterion, the highest level first, with the system's sentence and its standing as the mark: unknown, met or not met.
- Proposes the severity of the highest level with a criterion met, and says where an unknown fact at that level or above could raise it.
- Holds data of exactly 100 people that has left the company as meeting the highest level.
- Names every fact that is still unknown, and counts none of them as not met.
- Saves the severity proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Set or change the severity of an incident.
- Change a fact of the incident.
- Notify anyone of the severity.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security incident register's fields and sentences.
- The company's security incident register, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft severity proposal. For the incident lead. No severity set.", a five-column table (#, Criterion, What the facts show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Incident Severity Check".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A call. The incident lead's case tool calls it with the incident's id when the facts of an incident are recorded or change. The simulated company has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEIN-7101`: A mail account taken over: mail is affected, and how many people's data left is not yet known. Proposal: for the incident lead, find out the facts marked unknown, then set the severity.
- `SEIN-7102`: Two hosts and one account affected, no data known to have left, exposure not yet known. Proposal: for the incident lead, find out the facts marked unknown, then set the severity.
- `SEIN-7103`: A blocked attempt against the order portal, every fact known. Proposal: for the incident lead, set the severity as proposed or change it.
- `SEIN-7104`: A cloud access key misused: data of exactly 100 people has left the company. Proposal: for the incident lead, set the severity as proposed or change it.
- `SEIN-7199`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The incident lead decides the severity, and finds out the facts that are still unknown. The agent decides nothing, writes to no one and changes nothing.
