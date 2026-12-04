# Security Case Escalation Summary

Drafts the summary a senior analyst needs to take over an escalated case, so that nothing is asked twice: the reason the analyst's note gives, the response step of the playbook it says was taken and the question it leaves, each picked by a model with the note's words; then the evidence the case holds and the evidence its playbook still requires, each in the sentence of the company's security monitoring system. It never takes a case over or closes one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when an analyst escalates a case |
| How people meet it | Work Room, Automations, with the form; the senior analyst reads the result |
| Reads from | The company's security monitoring system: an escalation's question (the analyst's note, the reasons for escalation, the playbook's response steps and the open questions), then the escalation with the model's picks measured and the evidence held and missing listed, in two reads |
| Changes | Saves a draft escalation summary. The escalation and its case are unchanged; the case is not handed over or closed. |

## What it does

- Reads the escalation's question, every time: the analyst's note, and three closed lists.
- Has a model pick the reason, the response step taken and the open question, each with the words of the note it rests on. The model writes nothing else.
- Reads the escalation with the picks measured, and writes one row for each rule, SE-ES-1 to SE-ES-5, with the system's sentence and its standing as the mark.
- Lists the evidence the case holds, by the playbook's code with its source.
- Lists the evidence the playbook requires that the case does not hold.
- Saves the escalation summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Take a case over, reassign it or close it.
- Answer the open question, or say whether the activity is an attack.
- Collect evidence or take a response step.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security monitoring system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Escalation summary. For the senior analyst. A draft, not a handover.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Case Escalation Summary".
- **The form.** One field, "Escalation": the escalation's id.
- **What else starts it.** A webhook. When an analyst escalates a case, the arrival `case-escalated` calls the workflow's webhook with the escalation's id. On the simulated company, `POST /admin/simulate/case-escalated` makes one arrive, numbered from `SEES-9191`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEES-9101`: A malware case on a stores workstation; the analyst cannot decide alone to take it off the network. Proposal: for the senior analyst, take the case, with the missing evidence to collect first.
- `SEES-9102`: A phishing case; the mail team has not sent the list of recipients. Proposal: for the senior analyst, take the case, with the missing evidence to collect first.
- `SEES-9103`: A sign-in the account holder disowns, and the same address on two more accounts. Proposal: for the senior analyst, take the case.
- `SEES-9099`: the system holds no such escalation. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The senior analyst reads the summary against the note, takes the case, and has the missing evidence collected. The agent decides nothing, writes to no one and changes nothing.
