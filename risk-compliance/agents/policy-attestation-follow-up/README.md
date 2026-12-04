# Policy Attestation Follow-Up

Reads a manager's team against a policy campaign and prepares the attestation follow-up, so that the compliance officer decides which reminders are sent from a complete picture: one row for each member of the team with their due date, the attestation on file or a reminder drafted, and any exception, each with the sentence of the company's compliance system. It proposes no discipline.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when the follow-up of a manager's team is opened after a campaign's due date |
| How people meet it | Work Room, Automations, with the form; the compliance officer reads the result |
| Reads from | The company's compliance system: the follow-up as opened, the campaign, the staff list of the manager's team, the attestations and the long leave on file, in one read |
| Changes | Saves a draft attestation follow-up. The campaign and the attestations are unchanged; no reminder is sent. |

## What it does

- Reads the follow-up, every time. One read gives the follow-up as opened (the campaign, the manager) and what the system worked out: one standing and one sentence for each member of the team.
- Writes one row for each member of the team who has started, with the system's sentence and its standing as the mark: not attested, exception, not yet due or attested.
- Gives each person's due date, 30 days from starting for a joiner after the campaign opened.
- Gives, where a person has not attested, the reminder the system drafted, marked as not sent.
- Lists the exceptions, and the people not started yet, who are left out.
- Saves the attestation follow-up as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a reminder.
- Propose discipline or say why a person has not attested.
- Change an attestation or the campaign.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the compliance system's fields and sentences.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft attestation follow-up. For the compliance officer. No reminder sent.", a five-column table (#, Person, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Policy Attestation Follow-Up".
- **The form.** One field, "Attestation follow-up": the attestation follow-up's id.
- **What else starts it.** A webhook. When the attestation follow-up of a manager's team is opened, the arrival `attestation-follow-up` calls the workflow's webhook with the attestation follow-up's id. On the simulated company, `POST /admin/simulate/attestation-follow-up` makes one arrive, numbered from `RXAF-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXAF-9301`: One accounts payable officer has not attested to the code of conduct; another did so a week late. Proposal: for the compliance officer, check the reminder drafts and decide whether to send them.
- `RXAF-9302`: A machine operator on long leave missed the campaign; another has simply not attested. Proposal: for the compliance officer, check the reminder drafts and decide whether to send them.
- `RXAF-9303`: An installation engineer who started last week has thirty days to attest. Proposal: for the compliance officer, every member of the team has attested or is not yet due: nothing to send.
- `RXAF-9304`: A warehouse operative on leave, and a new starter who begins tomorrow. Proposal: for the compliance officer, check each exception and decide when the person attests.
- `RXAF-9305`: The warehouse manager's one direct report attested in October. Proposal: for the compliance officer, every member of the team has attested or is not yet due: nothing to send.
- `RXAF-9199`: the system holds no such attestation follow-up. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The compliance officer decides whether each reminder is sent and when a person on leave attests, and the manager follows up with the team. The agent decides nothing, writes to no one and changes nothing.
