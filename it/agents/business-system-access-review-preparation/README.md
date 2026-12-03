# Business System Access Review Preparation

Reads one access review, the quarter's review of one sensitive or privileged group of a business system, and lists each account that holds the group with a mark, so that the business system owner decides from a complete picture: in order; for the owner where an account has no sign-in for 90 days, is a leaver's, has no reason on file or breaks a pair kept apart; for the IT manager where it is the owner's own access; and rules silent where the rules hold nothing, each with the sentence of the company's identity system. It removes no access and signs nothing off.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when the quarter's review of a group opens |
| How people meet it | Work Room, Automations, with the form; the business system owner reads the result |
| Reads from | The company's identity system: the access review as opened, and every account that holds the group with the system's measure, in one read |
| Changes | Saves a draft access review preparation. The access review, the accounts and the groups are unchanged; no access is removed and nothing is signed off. |

## What it does

- Reads the access review, every time. One read gives the review as opened (the group, the quarter, the day it opened, the day it is due) and what the system worked out: the business system and its owner, and one standing and one sentence for each account that holds the group.
- Writes one row for each account in the system's order with the system's sentence and its standing as the mark: in order, for the owner, for the IT manager or rules silent. It works out no count of days.
- Marks an account last signed in exactly 90 days before as no sign-in for 90 days, with the system's sentence that says so.
- Marks the owner's own access for the IT manager, never for the owner.
- Marks a service account, and the owner's own access where the owner is the IT manager, as cases the rules hold nothing for.
- Saves the access review preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Remove access or disable an account.
- Sign an access review off.
- Weigh whether a person needs the access.
- Work out a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft access review preparation. For the business system owner. Not issued.", a five-column table (#, Account, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Business System Access Review Preparation".
- **The form.** One field, "Access review": the access review's id.
- **What else starts it.** A webhook. When the identity system opens the quarter's review of a sensitive or privileged group, the arrival `access-review` calls the workflow's webhook with the access review's id. On the simulated company, `POST /admin/simulate/access-review` makes one arrive, numbered from `UAR-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `UAR-6401`: The directory administrators' review, whose owner is the IT manager and holds the group: the rules hold nothing on who reviews that, so it is named to settle first. Proposal: for the IT compliance lead, the rules do not cover a holding.
- `UAR-6402`: Five server administrators: the owner's own account for the IT manager, one last signed in exactly 90 days before for the owner, and one 89 days before in order. Proposal: for the business system owner, decide on the marked holdings.
- `UAR-6403`: Three payroll administrators: one who also holds the payroll system's users group, kept apart, and one added by hand with no access request; both for the owner. Proposal: for the business system owner, decide on the marked holdings.
- `UAR-6404`: Twelve holders of the payroll and HR system's users group: a service account the rules hold nothing for, the owner's own account for the IT manager, and the payroll lead who also holds the administrators group. Proposal: for the IT compliance lead, the rules do not cover a holding.
- `UAR-6405`: Twenty holders of the finance file share: two account managers who are leaving, one already gone with the account disabled but still in the group. Proposal: for the business system owner, decide on the marked holdings.
- `UAR-6406`: The ten holders of ERP purchasing, each through the procurement role profile and signed in within the 90 days: every holding in order. Proposal: for the business system owner, every holding in order.
- `UAR-6499`: the system holds no such access review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The business system owner decides on each holding, the IT manager on the owner's own access, and the IT compliance lead where the access review rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
