# Sole-Source Justification Check

Checks a request to buy from one supplier without competition, one row for each check, so that the category manager starts from a complete picture: the reason given against the four reasons the rules allow, the evidence the reason needs and whether it is held, the market check, the value against the limit, who recorded the market check and who decides, the earlier sole sources to the same supplier, and the supplier in the register, each with the company procurement system's sentence. Earlier sole sources that together with this one pass the limit are named as a control point in a row of their own, as the records that hold it, accusing no one. It approves nothing and asks no supplier for anything.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A sole-source request being submitted, or the request handed to the desk |
| How people meet it | A sole-source request: the Requisitions and sourcing desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the request with its requester, category manager, supplier, value, term, reason, evidence and market check, the earlier sole sources to the same supplier and the system's measure of each check, in one read |
| Changes | Saves a draft sole-source check. The draft approves nothing and leaves the request in its state |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as held (the requester from the register, the time submitted, the category manager, the supplier, what is to be bought, the value and term, the reason given, each piece of evidence, every record that gives the value, and the market check) and what the system worked out: whether the reason is one of the four, the evidence it needs, the days from each dated piece of evidence to the request, the value against the limit by each record, the earlier sole sources with the total, and a standing and a sentence for each check.
- Writes one row for each check the system measures, with the system's sentence and its standing as the mark: met, not met, over the limit, control point, nothing found, does not apply, disagree or rules silent. It counts no days, adds up no values and judges no row again.
- Marks a maker's letter exactly 365 days old, and a value exactly on the limit, as met, with the system's sentence.
- Where the request form and the supplier's quote give a different value, shows both and chooses neither.
- Where the reason given is not one of the four, marks it rules silent and fits it to none.
- Names earlier sole sources that together pass the limit, a market check recorded by the requester, and a requester who is the category manager, each in a row of its own, marked control point, with the records that hold it, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the justification is complete; back to the requester for evidence; to the buyer for a request for quotation; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve or refuse a sole-source request, start a request for quotation or invite a supplier.
- Ask a supplier or a requester for evidence.
- Count days, add up values or work out an amount over of its own, or mark a row by its own reading.
- Judge a person or a supplier, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the category manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the requester from the register, the purchase order and goods receipt behind a continuation, and the earlier sole sources, so the agent reads neither the register nor payables apart.
- The Requisitions and sourcing desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_sole_source_check` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft sole-source check. For the category manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
6. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Sole-Source Justification Check (automation)".
- **The form.** One field, "Sole-source request": the request's id.
- **What a run does.** It takes the message "Check sole-source request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A webhook. When a sole-source request is submitted, the arrival `sole-source-request` calls the workflow's webhook with the request's id. On the invented company, `POST /admin/simulate/sole-source-request` makes one arrive, numbered from `SSR-7970`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SSR-7901`: a die rebuild from its maker, with the maker's letter exactly 365 days old, a market check by a buyer and a value exactly USD 100,000.00, both within. Proposal: the justification is complete.
- `SSR-7902`: parts to fit installed analysers, with no maker's statement and no market check. Proposal: back to the requester for evidence.
- `SSR-7903`: a stage of a project whose earlier order is received in full, USD 64,000.00 over the limit. Proposal: to the buyer for a request for quotation.
- `SSR-7904`: an urgent repair within its limit, but with two earlier sole sources to the same supplier together USD 104,500.00: a control point. Proposal: a control point first.
- `SSR-7905`: the request form gives USD 23,500.00, within the urgent-need limit, and the supplier's quote USD 26,320.00, over it: disagree. Proposal: the records disagree.
- `SSR-7906`: a supplier the customer's contract names, which is not one of the four reasons: rules silent. Proposal: the rules do not cover it.
- `SSR-7999`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The category manager named on the request approves or refuses it, settles a disagreement between two records of the value, and decides where the rules are silent. A buyer runs a request for quotation where the value is over the limit. The agent decides nothing, judges no one and changes nothing.
