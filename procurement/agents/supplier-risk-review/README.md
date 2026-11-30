# Supplier Risk Review

For one vendor, sets out its risk entries and the records around them, so that the procurement lead starts from a complete picture: each certificate or insurance entry near or past expiry, the vendor's share of its category's spend, a change of payment terms asked or applied and a bank detail change applied, each open quality incident, the latest credit rating as the rating service recorded it, and an entry of a kind the rules do not cover, each with the level the company procurement system gives it (act, watch or clear) and its sentence, then the band the levels give. An open bank change request is named as a control point in a row of its own, as the record that holds it, accusing no one and saying nothing of who sent it. It blocks no supplier, changes no terms and writes to no one.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each month, once for each vendor with an open risk entry, or the vendor handed to the desk |
| How people meet it | A supplier risk review: the Supplier desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the vendor's risk entries with their documents, its bank details and bank change requests from payables, its category spend, and the system's level, band and measure of each risk and check, in one read |
| Changes | Saves a draft risk review on the vendor. The draft blocks no supplier and changes no terms |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the vendor's risk record, every time. One read gives the records as held (the vendor with its terms, every risk entry open and closed with its documents, the bank details and bank change requests, the category and its spend rows) and what the system worked out: each expiry's days and level by each record, the share and its level, the changes in the 90 days up to today, the open incidents with their days open, the latest rating and its level, the open requests, the band, and a standing and a sentence for each risk and check.
- Writes one row for each risk and check the system gives, with the system's sentence and its standing as the mark: act, watch, clear, nothing found, control point, disagree or rules silent, and the band as the last row. It judges no row again and works out no count of days, share, level or band.
- Marks an expiry on the 61st day and a share of exactly 70.0% as clear, with the system's sentence.
- Where the certificate on file and the insurer's letter give a different expiry, gives the level and the band each way and chooses neither.
- Where an entry is of a kind the rules do not cover, such as a change of owner, marks it rules silent and judges neither the supplier nor its owners.
- Names an open bank change request in a row of its own, marked control point, with the record that holds it, and says nothing of who sent it.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no action; watch; act now; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Block a supplier, stop or hold its payments, change its terms or bank details, or record an action on the risk register.
- Write to the supplier, the insurer, the bank or anyone else.
- Say who sent a bank change request or why, or give more than the last four digits of an account.
- Work out a count of days, a share, a level or a band of its own, or mark a row by its own reading.
- Judge a person, a supplier or its owners, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the procurement lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The risk read already gives the vendor's bank details and bank change requests from payables and its category spend, so the agent reads neither payables nor the register apart.
- The Supplier desk, which sends the vendor's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_supplier_risk_review` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier risk review. For the procurement lead. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Risk or check cell is never a dash) with one row for each risk and check and the band last, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Supplier Risk Review (automation)".
- **The form.** One field, "Vendor": the vendor's id.
- **What a run does.** It takes the message "Review supplier risk for" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each month on the first working day at 07:00, one schedule for each vendor with an open risk entry.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `VEN-504`: insurance expiring on the 61st day and a share of exactly 70.0%, both clear. Proposal: no action.
- `VEN-520`: a change of terms asked 14 days ago and a quality incident open 12 days, two watch. Proposal: watch.
- `VEN-503`: insurance expiring in 20 days, act, and the only vendor in its category, watch. Proposal: act now.
- `VEN-501`: a bank change request received on 28 Nov 2026 and not yet decided: a control point. Proposal: a control point first.
- `VEN-507`: the certificate on file gives 45 days, watch, and the insurer's letter 15 days, act: disagree. Proposal: the records disagree.
- `VEN-511`: a change of owner, which the rules do not cover, and a rating of C. Proposal: the rules do not cover it.
- `VEN-599`: the register holds no such vendor. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The procurement lead decides the supplier risk action, settles a disagreement between two records of an entry, and decides on an entry the rules do not cover. The agent decides nothing, judges no one and changes nothing.
