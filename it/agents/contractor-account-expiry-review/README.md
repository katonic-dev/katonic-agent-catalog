# Contractor Account Expiry Review

Reads one weekly contractor scan, every enabled contractor account one department sponsors, and lists each account with a mark, so that the identity administrator acts from a complete picture: in order; ask the sponsor where the end date is 10 working days away or less with no extension, or a date runs past 6 months; disable where the end date has passed with no extension made before it; and rules silent where the sponsor is leaving first, each with the sentence of the company's identity system. It disables and extends nothing, and asks no sponsor.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when the weekly scan of a department's contractor accounts finishes |
| How people meet it | Work Room, Automations, with the form; the identity administrator reads the result |
| Reads from | The company's identity system: the contractor scan as run, and every enabled contractor account the department sponsors with the system's measure, in one read |
| Changes | Saves a draft contractor expiry review. The scan and the accounts are unchanged; nothing is disabled or extended, and no sponsor is asked. |

## What it does

- Reads the contractor scan, every time. One read gives the scan as run (the department, when it ran) and what the system worked out: the facts, and one standing and one sentence for each enabled contractor account, with its end date and any extension.
- Writes one row for each account in the system's order with the system's sentence and its standing as the mark: in order, ask the sponsor, disable or rules silent. It works out no date.
- Marks an account ending exactly 10 working days after the review for the sponsor to be asked, and an extension of exactly 6 months as at most 6 months.
- Marks an account whose extension came after its end date as one to disable.
- Marks an account whose sponsor leaves before its end date as a case the rules hold nothing for.
- Saves the contractor expiry review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Disable or extend an account.
- Write to a sponsor or name a new one.
- Weigh whether a contractor is still needed.
- Work out a date of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft contractor expiry review. For the identity administrator. Not issued.", a five-column table (#, Account, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Contractor Account Expiry Review".
- **The form.** One field, "Contractor scan": the contractor scan's id.
- **What else starts it.** A webhook. When the identity system finishes the weekly scan of a department's contractor accounts, the arrival `contractor-scan` calls the workflow's webhook with the contractor scan's id. On the simulated company, `POST /admin/simulate/contractor-scan` makes one arrive, numbered from `CXS-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CXS-6701`: Three driver accounts: one ended last week and still enabled, one ending in 3 working days with no extension, one in order. Proposal: for the identity administrator, disable the accounts past their end date.
- `CXS-6702`: Two IT contractors: one extended by exactly 6 months, which is in order, and one whose extension asks for 7 months: ask the sponsor. Proposal: for the identity administrator, ask the sponsors.
- `CXS-6703`: Two planning contractors, one sponsored by a service planner who leaves before the account ends: the rules hold nothing on that. Proposal: for the IT manager, the rules do not cover an account.
- `CXS-6704`: Two plant engineering contractors: one extended a day after it ended, so to disable, and one ending exactly 10 working days after the review: ask the sponsor. Proposal: for the identity administrator, disable the accounts past their end date.
- `CXS-6705`: Two sales contractors, each ending within 6 months and months away: every account in order. Proposal: for the identity administrator, every account in order.
- `CXS-6799`: the system holds no such contractor scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity administrator disables the accounts and asks the sponsors, and each sponsor decides whether to extend an account. The IT manager decides where the contractor rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
