# Privileged Access Review Preparation

Reads one quarterly privileged access review and drafts the review pack, so that the role's owner sees each account assigned to the role with a proposal: propose remove where it has gone unused for 90 days or more, was never used and was assigned more than 30 days before, or is held outside the departments the review names; owner to confirm for a service account; and propose keep, each in the sentence of the company's access security system. It removes nothing and certifies nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when the quarter's privileged access review of a role is opened |
| How people meet it | Work Room, Automations, with the form; the role's owner reads the result |
| Reads from | The company's access security system: the review as held, and a proposal for each assignment of its role, in one read |
| Changes | Saves a draft review pack. The review and its assignments are unchanged; nothing is removed and nothing is certified. |

## What it does

- Reads the review, every time. One read gives the review as held (the role, the quarter and the departments named) and what the system worked out: one standing and one sentence for each assignment.
- Writes one row for each assignment, in order, with the system's sentence and its standing as the mark: propose remove, owner to confirm or propose keep.
- Holds exactly 90 days unused as unused, and exactly 30 days never used as not more than 30, with the system's sentence that says so.
- Leaves a service account's assignment for its owner to confirm.
- Saves the review pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Remove an assignment or disable an account.
- Certify the review.
- Propose keep or remove by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft review pack. For the role's owner. Proposals only. Nothing certified.", a five-column table (#, Assignment, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Privileged Access Review Preparation".
- **The form.** One field, "Privileged access review": the privileged access review's id.
- **What else starts it.** A webhook. When access security opens the quarter's privileged access review of a role, the arrival `privileged-review` calls the workflow's webhook with the privileged access review's id. On the simulated company, `POST /admin/simulate/privileged-review` makes one arrive, numbered from `SEPV-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEPV-8401`: The directory administrator role: one assignment unused for exactly 90 days, one for 89, and a service account. Proposal: for the role's owner, certify the review with the assignments marked propose remove taken away.
- `SEPV-8402`: The ERP administrator role: one holder works in a department the review does not name. Proposal: for the role's owner, certify the review with the assignments marked propose remove taken away.
- `SEPV-8403`: The backup operator role: two assignments never used, one given 45 days ago and one exactly 30 days ago. Proposal: for the role's owner, certify the review with the assignments marked propose remove taken away.
- `SEPV-8404`: The firewall administrator role: both assignments in use by holders in Information technology. Proposal: for the role's owner, certify the review with every assignment kept.
- `SEPV-8199`: the system holds no such privileged access review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The role's owner decides which assignments stay and certifies the review. The agent decides nothing, writes to no one and changes nothing.
