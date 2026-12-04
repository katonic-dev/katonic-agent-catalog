# Cloud Posture Finding Triage

Reads one cloud posture scan and drafts a ranked list of its findings, so that the vulnerability management lead sees first what can be reached from the internet and holds sensitive data: each finding with its check, its resource and data tag, its exposure path, its owner and the fix written on the check, in the sentence of the company's exposure management system. It applies no fix.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Exposure management, when a cloud posture scan is in |
| How people meet it | Work Room, Automations, with the form; the vulnerability management lead reads the result |
| Reads from | The company's exposure management system: the scan as held, and each of its findings ranked by exposure path and data tag with its owner and fix, in one read |
| Changes | Saves a draft posture triage list. The scan, its findings and the resources are unchanged; no fix is applied. |

## What it does

- Reads the scan, every time. One read gives the scan as held (its subscription, the day it ran and its findings) and what the system worked out: one standing and one sentence for each finding, in rank order.
- Writes one row for each finding, in the system's rank order, with the system's sentence and its standing as the mark: exposed with sensitive data, exposed, sensitive data or routine.
- Counts a path as exposed only where it starts at the internet, and says so where a path starts inside the company's network.
- Names the owner from the resource's owner tag, and says where a resource has none.
- Gives the fix written on each check.
- Saves the posture triage list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Apply a fix or change a resource or a tag.
- Propose a fix of its own.
- Contact an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the exposure management system's fields and sentences.
- The company's exposure management system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft posture triage list. For the vulnerability management lead. No fix applied.", a five-column table (#, Finding, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cloud Posture Finding Triage".
- **The form.** One field, "Posture scan": the posture scan's id.
- **What else starts it.** A webhook. When exposure management receives a cloud posture scan, the arrival `posture-scan` calls the workflow's webhook with the posture scan's id. On the simulated company, `POST /admin/simulate/posture-scan` makes one arrive, numbered from `SECS-9391`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SECS-9301`: Production: a public storage container with customer data, an open management port, an unencrypted database. Proposal: for the vulnerability management lead, send each finding marked exposed with sensitive data to its owner before anything else, then the rest in rank order.
- `SECS-9302`: Test: a public storage container with no owner tag, and a port open only to the office network. Proposal: for the vulnerability management lead, send each finding marked exposed to its owner first, then the rest in rank order.
- `SECS-9303`: Backup: a key not rotated and a short log retention, nothing exposed. Proposal: for the vulnerability management lead, send the routine findings to their owners in the usual round.
- `SECS-9199`: the system holds no such posture scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The vulnerability management lead decides, with each owner, which fix is applied and when. The agent decides nothing, writes to no one and changes nothing.
