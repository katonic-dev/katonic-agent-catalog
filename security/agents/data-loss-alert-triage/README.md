# Data Loss Alert Triage

Triages one alert of the data loss tool, so that the data protection analyst decides from a complete picture: the accepted business reason a model picks from the sender's own words, or none; what the sender says the file holds, set beside its label; the line of the data handling policy for that label and that kind of destination; and a proposed disposition, each in the sentence of the company's security monitoring system. It draws no conclusion about the sender and never closes an alert.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when the data loss tool raises an alert |
| How people meet it | Work Room, Automations, with the form; the data protection analyst reads the result |
| Reads from | The company's security monitoring system: a data loss alert's question (the sender's words, the accepted business reasons and the descriptions of what a file holds), then the alert with the model's picks measured, the policy line matched and a disposition proposed, in two reads |
| Changes | Saves a draft data loss triage note. The alert is unchanged; it is not closed and no transfer is blocked. |

## What it does

- Reads the alert's question, every time: the sender's reason in the sender's words, and two closed lists.
- Has a model pick the accepted business reason the sender's words state, or none, and what the sender says the file holds, each with the words it rests on. The model writes nothing else.
- Reads the alert with the picks measured, and writes one row for each rule, SE-DL-1 to SE-DL-4, with the system's sentence and its standing as the mark.
- Gives the matched line of the data handling policy by id, word for word.
- Proposes a disposition for the data protection analyst, with the sender's manager named where the manager confirms.
- Saves the data loss triage note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close an alert, block a transfer or contact the sender.
- Draw a conclusion about the sender, or say what the sender intended.
- Accept a reason that is not on the list of accepted business reasons.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security monitoring system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Data loss alert triage. For the data protection analyst. A proposal, not a finding.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Loss Alert Triage".
- **The form.** One field, "Data loss alert": the data loss alert's id.
- **What else starts it.** A webhook. When the data loss tool raises an alert, the arrival `data-loss-alert` calls the workflow's webhook with the data loss alert's id. On the simulated company, `POST /admin/simulate/data-loss-alert` makes one arrive, numbered from `SEDA-9491`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEDA-9401`: A confidential price comparison sent to an approved freight partner, the sender naming a signed contract. Proposal: for the data protection analyst, close the alert as allowed by policy, or change the disposition.
- `SEDA-9402`: A restricted staff contact list sent to a personal mailbox to finish at home. Proposal: for the data protection analyst, review the transfer as a possible policy breach, and decide the disposition.
- `SEDA-9403`: A catalogue draft labelled confidential, sent to a printer's upload page, described by the sender as nothing sensitive. Proposal: for the data protection analyst, ask the sender's manager to confirm the reason, then decide the disposition.
- `SEDA-9404`: A ledger extract sent to the auditors for the yearly audit. Proposal: for the data protection analyst, close the alert as allowed by policy, or change the disposition.
- `SEDA-9399`: the system holds no such data loss alert. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data protection analyst decides the disposition, asks the sender's manager where the note proposes it, and closes the alert. The agent decides nothing, writes to no one and changes nothing.
