# Noisy Detection Rule Report

Reads one monthly detection review and drafts a noise report, so that the detection engineer sees which rules waste the analysts' time: noisy where 80 per cent or more of a rule's closed alerts were false positives, for review from 50 per cent, working below that, and too few alerts where fewer than 20 were closed, each with the figures in the sentence of the company's security monitoring system. It tunes no rule and switches none off.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when the monthly detection review of a group of rules is ready |
| How people meet it | Work Room, Automations, with the form; the detection engineer reads the result |
| Reads from | The company's security monitoring system: the detection review as held, and each rule it covers measured by its closed alerts and false positives, in one read |
| Changes | Saves a draft noise report. The detection review and its rules are unchanged; no rule is tuned, switched off or deployed. |

## What it does

- Reads the detection review, every time. One read gives the review as held (its scope, its month and the alert tallies of each rule) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, in the system's order, noisiest first, with the system's sentence and its standing as the mark: noisy, for review, working or too few alerts.
- Judges a rule with exactly 20 closed alerts, and counts exactly 80 and exactly 50 per cent at the higher mark, with the system's sentence that says so.
- Leaves a rule with fewer than 20 closed alerts unjudged, however high its share of false positives.
- Gives each rule that is noisy or for review its most common false positive and the proposed tuning the system holds.
- Saves the noise report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Tune, switch off or deploy a rule.
- Close an alert.
- Judge a rule by its own reading.
- Read any alert outside the company's stored records.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft noise report. For the detection engineer. No rule changed.", a five-column table (#, Detection rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Noisy Detection Rule Report".
- **The form.** One field, "Detection review": the detection review's id.
- **What else starts it.** A webhook. When the monthly detection review of a group of detection rules is ready in security monitoring, the arrival `detection-review` calls the workflow's webhook with the detection review's id. On the simulated company, `POST /admin/simulate/detection-review` makes one arrive, numbered from `SEDV-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEDV-6101`: The endpoint rules: an encoded script rule is noisy, an antivirus rule sits exactly on 80 per cent, and a rule with 19 closed alerts is not judged. Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review.
- `SEDV-6102`: The identity and mail rules: repeated sign-in failures are noisy, and a country rule at 79 per cent stays for review. Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review.
- `SEDV-6103`: The network rules: a plant network rule fires only false positives, and two rules sit exactly on the limits of 20 alerts and 50 per cent. Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review.
- `SEDV-6104`: The cloud and data rules: every rule with enough alerts is working. Proposal: for the detection engineer, no rule needs tuning for the month.
- `SEDV-6199`: the system holds no such detection review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The detection engineer decides which rules are tuned, switched off or kept. The agent decides nothing, writes to no one and changes nothing.
