# Gifts and Conflicts Declaration Review

Reads a week's gift, hospitality and conflict declarations and prepares the review, so that the compliance officer decides what is raised from a complete picture: one row for each declaration with the other party as the vendor and customer lists hold it, the value against the threshold, the approval on file and any live tender that names the party, each with the sentence of the company's compliance system. It reaches no view about the person who made a declaration.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when the week's declarations are gathered for review |
| How people meet it | Work Room, Automations, with the form; the compliance officer reads the result |
| Reads from | The company's compliance system: the week as gathered, the declarations, the thresholds, the vendor and customer lists and the tenders, in one read |
| Changes | Saves a draft declaration review. The declarations, the lists and the tenders are unchanged; no declaration is approved. |

## What it does

- Reads the week, every time. One read gives the week as gathered (its end, its declarations) and what the system worked out: one standing and one sentence for each declaration.
- Writes one row for each declaration, with the system's sentence and its standing as the mark: live tender, missing approval, over threshold or within.
- Gives the other party as the vendor or customer list holds it.
- Gives the value against the threshold, and the approval on file.
- Names the live tender where the other party is a bidder.
- Saves the declaration review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve or decline a declaration.
- Reach a view about the person who made a declaration.
- Write to the declarant, the manager or a bidder.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the compliance system's fields and sentences.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft declaration review. For the compliance officer. Nothing approved.", a five-column table (#, Declaration, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Gifts and Conflicts Declaration Review".
- **The form.** One field, "Declaration week": the declaration week's id.
- **What else starts it.** A webhook. When the week's declarations are gathered for review, the arrival `declaration-week` calls the workflow's webhook with the declaration week's id. On the simulated company, `POST /admin/simulate/declaration-week` makes one arrive, numbered from `RXGW-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXGW-9101`: A dinner from the galvaniser that is bidding in the open galvanising tender: flagged whatever the value. Proposal: for the compliance officer, a declaration names a bidder in a live tender: tell the tender's owner.
- `RXGW-9102`: Trade show hospitality for a customer, approved; a haulier's hamper over the gift threshold, not approved. Proposal: for the compliance officer, ask the declarant's manager to approve or decline each declaration missing approval.
- `RXGW-9103`: An IT analyst declares a family member works at the data centre provider: no approval yet. Proposal: for the compliance officer, ask the declarant's manager to approve or decline each declaration missing approval.
- `RXGW-9104`: A seminar lunch at exactly the hospitality threshold, and a voucher from a cleaner whose tender has closed. Proposal: for the compliance officer, check the declarations over threshold against their approvals.
- `RXGW-9105`: A box of chocolates from a customer: within threshold. Proposal: for the compliance officer, every declaration of the week is within threshold: nothing to raise.
- `RXGW-9199`: the system holds no such declaration week. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The compliance officer decides what is raised with a tender's owner, and the declarant's manager approves or declines. The agent decides nothing, writes to no one and changes nothing.
