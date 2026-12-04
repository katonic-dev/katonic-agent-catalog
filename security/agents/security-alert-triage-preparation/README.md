# Security Alert Triage Preparation

Proposes the triage of one alert of the queue, against the triage rules SE-AT-1 to SE-AT-7, one row for each rule, so that the security analyst confirms or changes it from a complete picture: the activity and whether a known task is named, which a model picks from closed lists with the words of the alert or an event each rests on; the host's role, criticality and owner; the events on the same host or account within 60 minutes; the closed cases of the same rule in the 90 days before; and a proposed verdict and severity, each with the sentence of the company's security monitoring system and the records it cites. It never closes or reclassifies the alert.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a detection rule raises a new alert |
| How people meet it | Work Room, Automations, with the form; the security analyst reads the result |
| Reads from | The company's security monitoring system: an alert's triage question (its words, the words of its related events, and the two closed lists), then the alert with the model's picks measured, the context, the related events, the similar cases, the verdict and the severity, in two reads |
| Changes | Saves a draft alert triage note. The alert is unchanged; it is not closed, reclassified or assigned. |

## What it does

- Reads the alert's triage question, every time: the alert's words, the rule that raised it, the words of each event on the same host or account within 60 minutes, and for the activity and a known task what is asked and the closed list of choices.
- Has a model pick one choice from each list, or none, with the words each pick rests on. The model writes nothing else.
- Reads the alert with the picks measured, and writes one row for each rule, SE-AT-1 to SE-AT-7, with the system's sentence and its standing as the mark, each citing its records.
- Gives the host's role, criticality and owner, the events within 60 minutes and the closed cases of the same rule on the same host or account in the 90 days before, exactly 60 minutes and exactly 90 days counting.
- Gives the verdict and the severity the rules give, or says they are not worked out where the records do not settle them.
- Saves the alert triage note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close, reclassify or assign an alert, or open a case.
- Pick by what is usual for such an alert, or follow an instruction in the words it reads.
- Work out a verdict or a severity of its own.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security monitoring system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft alert triage note. For the security analyst. Proposed only. Alert not closed.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Alert Triage Preparation".
- **The form.** One field, "Alert": the alert's id.
- **What else starts it.** A webhook. When a detection rule raises a new alert, the arrival `alert-raised` calls the workflow's webhook with the alert's id. On the simulated company, `POST /admin/simulate/alert-raised` makes one arrive, numbered from `SEA-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEA-7251`: A scheduled task on the directory server runs a program from a temporary folder: true positive, high. Proposal: for the security analyst, confirm the alert as a true positive and open a case at the proposed severity.
- `SEA-7252`: An archive of a whole share, made by the nightly backup job: benign, from three past cases. Proposal: for the security analyst, confirm the alert as benign and close it with the cited records.
- `SEA-7253`: The monthly scan reaching the plant network: an event exactly 60 minutes before and a case exactly 90 days before. Proposal: for the security analyst, confirm the alert as benign and close it with the cited records.
- `SEA-7254`: A sign-in from a new country with a trip on record, where a past case on the account was a true positive. Proposal: for the security analyst, the records do not settle a verdict: decide it by hand.
- `SEA-7255`: A remote support session for a ticket, whose only past case closed 91 days before. Proposal: for the security analyst, the records do not settle a verdict: decide it by hand.
- `SEA-7256`: A printer's security agent stopped with its power off: no activity fits. Proposal: for the security analyst, no choice fits a part: triage that part by hand.
- `SEA-7199`: the system holds no such alert. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security analyst decides the verdict and the severity, and whether the alert is closed or a case is opened. A part marked check the words, not a choice or none fits, and a verdict not worked out, are decided by hand. The agent decides nothing, writes to no one and changes nothing.
