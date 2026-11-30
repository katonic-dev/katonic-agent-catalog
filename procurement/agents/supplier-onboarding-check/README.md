# Supplier Onboarding Check

Checks a prospective supplier's onboarding check when it is submitted, one row for each check, so that the procurement lead starts from a complete picture: the documents held and their expiry dates, the insurance cover, the screening record as the screening service recorded it, the bank's letter confirming the account, any vendor or other prospective supplier already holding the same account, any declaration of interest that names an owner or the registered address, and the country of registration, each with the company procurement system's sentence. A screening result other than no match, a shared account and a matching declaration are each named as a control point in a row of its own, as the record that holds it, accusing no one. Every account is given by its last four digits only. It onboards no supplier, blocks none and asks the supplier for nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An onboarding check being submitted, or the check handed to the desk |
| How people meet it | A supplier onboarding check: the Supplier desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the check with the prospective supplier, its documents, screening record and bank's letter, the accounts held elsewhere, the declarations of interest found and the system's measure of each check, in one read |
| Changes | Saves a draft onboarding check. The draft onboards no supplier and leaves the check in its state |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the check, every time. One read gives the check as held (who submitted it and when, the prospective supplier with its owners, address, sponsor and the bank account on the form, each document with its expiry and cover, the screening record and the bank's letter) and what the system worked out: each expiry against the 30th day after today, the cover against USD 1,000,000.00, the screening record's age, the letter against the legal name and the form, every vendor or other prospective supplier holding the same account, every declaration of interest naming an owner or the address, the country, and a standing and a sentence for each check.
- Writes one row for each check the system measures, with the system's sentence and its standing as the mark: met, not met, nothing found, control point, disagree or rules silent. It judges no row again and works out no count of days, shortfall or age.
- Marks a document expiring exactly on the 30th day, a cover of exactly USD 1,000,000.00 and a screening record exactly 30 days old as met, with the system's sentence.
- Where the onboarding form and the bank's letter give different accounts, shows both and chooses neither.
- Where the supplier is registered in a country the rules do not cover, marks the row rules silent.
- Quotes a screening result other than no match in the service's words, marked control point, and does not weigh it.
- Names an account already held by a vendor or another prospective supplier, and a declaration of interest that names an owner or the address, each in a row of its own, marked control point, with the record that holds it, and says nothing of an employee beyond the declaration.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to decide; back to the supplier onboarding officer to complete the record; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Onboard, refuse or block a supplier, or add a vendor to the register.
- Ask a supplier for a document, a letter or anything else.
- Say whether a screening match is a true match, or give more than the last four digits of an account.
- Work out a count of days, a shortfall or the age of a record of its own, or mark a row by its own reading.
- Judge a person or a supplier, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the procurement lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the vendors and other prospective suppliers holding the same account and the declarations of interest that match, so the agent reads neither payables nor the declarations apart.
- The Supplier desk, which sends the check's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_onboarding_check` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier onboarding check. For the procurement lead. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Supplier Onboarding Check (automation)".
- **The form.** One field, "Supplier onboarding check": the check's id.
- **What a run does.** It takes the message "Check supplier onboarding" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A webhook. When an onboarding check is submitted, the arrival `supplier-onboarding` calls the workflow's webhook with the check's id. On the invented company, `POST /admin/simulate/supplier-onboarding` makes one arrive, numbered from `SOB-8270`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SOB-8201`: every row met, with the insurance expiring exactly on the 30th day, a cover of exactly USD 1,000,000.00 and a screening record exactly 30 days old; a declaration names a person with a close name, not the owner. Proposal: ready to decide.
- `SOB-8202`: no code of conduct acceptance, a tax certificate expiring before the 30th day, a cover short by USD 250,000.00 and a screening record 31 days old. Proposal: back to the supplier onboarding officer to complete the record.
- `SOB-8203`: the account ending 9151 is the account on file for a vendor in the register, and a declaration of interest names the owner: two control points. Proposal: a control point first.
- `SOB-8204`: the form gives the account ending 3370 and the bank's letter the account ending 3307: disagree. Proposal: the records disagree.
- `SOB-8205`: registered in a country the rules do not cover, and a possible screening match quoted as the service recorded it. Proposal: the rules do not cover it.
- `SOB-8299`: the system holds no such check. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The procurement lead decides on the supplier's onboarding, settles a disagreement between two records of the check, decides where the rules are silent, and weighs a screening result. The supplier onboarding officer completes the record when it goes back. The agent decides nothing, judges no one and changes nothing.
