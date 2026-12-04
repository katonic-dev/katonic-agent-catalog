# Security Playbook Evidence Checklist

Reads one case and the playbook for its alert type, and drafts the evidence checklist, so that the analyst sees what is still to collect before acting: each piece of evidence the playbook requires, present, missing or collected too late against the playbook's time limit, then the response steps the playbook names, each in the sentence of the company's security monitoring system. It takes no step and closes no case.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a case is opened from an alert |
| How people meet it | Work Room, Automations, with the form; the analyst reads the result |
| Reads from | The company's security monitoring system: the case as held, and each piece of evidence and each response step of its playbook checked, in one read |
| Changes | Saves a draft evidence checklist. The case and its evidence are unchanged; no step is taken and no case is closed. |

## What it does

- Reads the case, every time. One read gives the case as held (its alert, playbook, analyst and the evidence collected, each with its source and time) and what the system worked out: one standing and one sentence for each piece of evidence and each response step.
- Writes one row for each piece of evidence, then one for each response step, in the system's order, with the system's sentence and its standing as the mark: missing, too late, present or step for the analyst.
- Counts a piece collected exactly at the playbook's time limit as in time, with the system's sentence that says so, and one a minute later as too late.
- Lists the response steps the playbook names for the analyst, and takes none.
- Saves the evidence checklist as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Take a response step, close a case or isolate a host.
- Mark evidence present that the case does not hold.
- Say what the evidence shows.
- Look anything up outside the company's stored records.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft evidence checklist. For the analyst. No step taken.", a five-column table (#, Evidence or step, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Playbook Evidence Checklist".
- **The form.** One field, "Case": the case's id.
- **What else starts it.** A webhook. When a case is opened from an alert in security monitoring, the arrival `case-opened` calls the workflow's webhook with the case's id. On the simulated company, `POST /admin/simulate/case-opened` makes one arrive, numbered from `SEC-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEC-6201`: Malware on a Northgate workstation: the memory image came in exactly at the four-hour limit, and the host's owner is still to find. Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps.
- `SEC-6202`: An office macro on a quality laptop: the memory image came in a minute after the four-hour limit. Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps.
- `SEC-6203`: A suspicious sign-in: every piece of evidence is on the case, including the account holder's answer a day later. Proposal: for the analyst, take the response steps the playbook names.
- `SEC-6204`: A phishing link clicked: the mail and the click are on the case, the other recipients and the later sign-ins are not. Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps.
- `SEC-6199`: the system holds no such case. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analyst collects the evidence, takes the response steps and decides what the case shows. The agent decides nothing, writes to no one and changes nothing.
