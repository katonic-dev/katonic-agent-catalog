# Privileged Group Change Review

Reads one group change review, the directory audit log's changes over a window, and matches each change to an administrator group to its access ticket, so that the identity security engineer sees every change with no ticket or with a ticket that does not match (another group, member or action, an approval outside the 7 days, or an approver whose own account was added), each in the sentence of the company's access security system. It reverses nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when the week's group change review is opened |
| How people meet it | Work Room, Automations, with the form; the identity security engineer reads the result |
| Reads from | The company's access security system: the review as held, and each change to an administrator group in its window matched to its ticket, in one read |
| Changes | Saves a draft group change list. The review, its changes and its tickets are unchanged; no change is reversed. |

## What it does

- Reads the review, every time. One read gives the review as held (its window) and what the system worked out: one standing and one sentence for each change to an administrator group.
- Writes one row for each change, in time order, with the system's sentence and its standing as the mark: no ticket, ticket does not match or matched.
- Holds a change exactly 7 days after its ticket's approval as matched, and one later as not.
- Flags a ticket approved by the person whose own account is added.
- Names the changes to other groups, which it does not review.
- Saves the group change list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Reverse a change, remove a member or change a ticket.
- Match a change by its own reading.
- Contact the person who made or approved a change.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft group change list. For the identity security engineer. Nothing reversed.", a five-column table (#, Change, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Privileged Group Change Review".
- **The form.** One field, "Group change review": the group change review's id.
- **What else starts it.** A webhook. When access security opens the week's group change review, the arrival `group-change-review` calls the workflow's webhook with the group change review's id. On the simulated company, `POST /admin/simulate/group-change-review` makes one arrive, numbered from `SEGR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEGR-8701`: A week with an administrator added with no ticket, beside a change to a report readers' group. Proposal: for the identity security engineer, ask who made each change marked no ticket, and decide whether it stands.
- `SEGR-8702`: A week with approvals exactly 7 days and 7 days and 1 hour before, a ticket for another group and a self-approval. Proposal: for the identity security engineer, check each change marked ticket does not match against its ticket, and decide whether it stands.
- `SEGR-8703`: A week where an administrator was added and another removed, each with its approved ticket. Proposal: for the identity security engineer, close the review with every change matched.
- `SEGR-8199`: the system holds no such group change review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity security engineer decides whether each change stands, and asks who made it where needed. The agent decides nothing, writes to no one and changes nothing.
