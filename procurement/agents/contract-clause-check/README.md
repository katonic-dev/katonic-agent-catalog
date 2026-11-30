# Contract Clause Check

Checks a draft contract when it is submitted for review against the company's standard clause library, one row for each check, so that the procurement lead starts from a complete picture: the clauses the library requires for the contract's kind, present or missing; the company's liability cap, the payment terms, an automatic renewal and a price adjustment, each met or a deviation with the figure the company procurement system works out; each clause the library does not hold; and the company's signatory, each with the system's sentence. A signatory who is the person who submitted the draft is named as a control point in a row of its own, as the record that holds it, accusing no one. It changes no clause, signs nothing and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A draft contract being submitted for review, or the draft handed to the desk |
| How people meet it | The Contracts desk, for the procurement lead. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the draft with its supplier, kind, value, term, signature block, clauses and schedules, the standard clause library, and the system's measure of each check, in one read |
| Changes | Saves a draft clause check. The draft changes no clause and leaves the contract a draft |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the draft, every time. One read gives the draft as held (the supplier from the register, its kind, what it covers, its entities, its yearly value, its term and renewal, who submitted it and when, the signature block, each clause with the standard clause it follows and each schedule with its figures) and what the system worked out: the clauses the library requires for the kind, present and missing, the liability cap in percent of the yearly value, the payment days each way where a clause and a schedule disagree, the renewal, the clauses outside the library, and a standing and a sentence for each check.
- Writes one row for each check in the order of the table, with the system's sentence and its standing as the mark: present, missing, within, met, deviation, does not apply, nothing found, control point, disagree or rules silent. It judges no row again and works out no percentage, no amount over and no count of days.
- Marks a liability cap equal to the yearly value within, and payment of exactly 30 days met, with the system's sentences.
- Gives each missing clause a row of its own, with its standard clause and title.
- Where a clause and a schedule give different payment terms, shows both and chooses neither.
- Where a clause covers a subject the library does not hold, gives the system's sentence with the clause's words and marks the row rules silent.
- Names a signatory who submitted the draft in a row of its own, marked control point, with the record, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the clauses follow the library; back to the category manager, required clauses missing; deviations to decide; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change, add, accept or refuse a clause, or accept a deviation.
- Sign a contract, or write to a supplier.
- Work out a percentage, an amount over, a count of days or months or a count of clauses of its own, or mark a row by its own reading.
- Say whether a clause the library does not hold is allowed.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the procurement lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the supplier, the submitter and the signatory from the register and the whole library, so the agent reads neither the register nor the library apart.
- The Contracts desk, which sends the draft contract's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_clause_check` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft clause check. For the procurement lead. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Clause or check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
6. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Contract Clause Check (automation)".
- **The form.** One field, "Draft contract": the contract's id.
- **What a run does.** It takes the message "Check the clauses of draft contract" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A webhook. When a draft contract is submitted for review, the arrival `contract-draft` calls the workflow's webhook with the draft's id. On the invented company, `POST /admin/simulate/contract-draft` makes one arrive, numbered from `CTR-8670`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the procurement lead.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CTR-8650`: a goods draft with the 20 required clauses, a liability cap exactly the yearly value and payment exactly 30 days, both within the library. Proposal: the clauses follow the library.
- `CTR-8651`: a services draft with two required clauses missing. Proposal: back to the category manager, required clauses missing.
- `CTR-8652`: a liability cap of 150.0%, payment in 14 days and renewal for 24 months: three deviations. Proposal: deviations to decide.
- `CTR-8653`: the person who submitted the draft is named as the company's signatory: a control point in a row of its own. Proposal: a control point first.
- `CTR-8654`: a clause gives payment in 21 days and the pricing schedule net 30: disagree. Proposal: the records disagree.
- `CTR-8655`: a publicity clause the library does not hold: rules silent. Proposal: the rules do not cover it.
- `CTR-8699`: the system holds no such contract. Two sentences, and nothing is saved. `CTR-8601`, an active contract, gets the system's sentence, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The procurement lead decides each deviation, settles a disagreement between a clause and a schedule, and decides where the library is silent. A missing clause goes back to the category manager. The agent decides nothing, judges no one and changes nothing.
