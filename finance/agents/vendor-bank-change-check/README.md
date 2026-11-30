# Vendor Bank Change Check

Checks a request to change a vendor's bank details when it is logged, so that the vendor master team lead starts from a complete picture: the change asked first, as a control point in a row of its own, then one row for each vendor rule VB-1 to VB-9 with the fraud signal the records hold or the company's payables system's sentence that none is held: how the request came, the callback to the number on file, the new account's country, a payment due soon, an earlier change, the sender's email domain, the account holder, two records that disagree and what the request asks. It gives only the last four digits of any account and says that the signals are records to weigh, which say nothing about who sent the request or why. It changes no bank detail, holds no payment and calls no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A bank detail change request being logged, or the request handed to the desk |
| How people meet it | A bank change request: the Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the request with how it came, its documents and its callback records, the vendor from the register, the account on file, the phone number on file, the open invoices with the working days to their due dates, the earlier changes and the system's measure of each rule, in one read |
| Changes | Saves a draft bank change check. The draft changes no bank detail, holds no payment and leaves the request open |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as held (the vendor, how it came, when, the sender's address, what it asks, each document with the account it gives, each callback) and what the system worked out: the vendor's country and email domain, the account on file, the phone number on file, the open invoices with the working days to each, the changes applied in the last 90 days, and a standing and a sentence for the change asked and each rule.
- Writes the change asked first, marked control point, with the account on file and each account asked for, by the last four digits only.
- Writes one row for each rule, VB-1 to VB-9, with the system's sentence and its standing as the mark: signal, not seen, met, not met, does not apply, disagree or rules silent. It judges no rule again and works out no working days.
- Marks a payment due on the 6th working day after today as not seen, a change applied exactly 90 days ago as a signal and one applied 91 days ago as not seen, with the system's sentence.
- Where the signed form and the email text give different accounts, shows both and chooses neither.
- Where the rules hold nothing for the request, such as a request to add a second account, marks the rule rules silent.
- Says in the summary that the signals are records to weigh and say nothing about who sent the request or why.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no signal found; signals to weigh; back to the vendor master team for a callback to the number on file; the records disagree; or the rules do not cover it.

## What it does not do

- Apply, change or refuse a bank detail, or hold or release a payment.
- Call a vendor, or anyone else.
- Give more of an account than its last four digits.
- Say who sent a request or why, call a request a fraud, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the vendor master team lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the vendor, the account on file, the open invoices and the earlier changes, so the agent reads neither the register nor the rules apart.
- The Payables desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_bank_change_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft bank change check. For the vendor master team lead. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Signal cell is never a dash, and the change asked row's Rule cell is "-") with the change asked and one row for each rule, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Vendor Bank Change Check (automation)".
- **The form.** One field, "Bank change request": the request's id.
- **What a run does.** One work step hands the agent the message "Check bank change request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a bank detail change request is logged, the arrival `bank-change-request` calls the workflow's webhook with the request's id. On the invented company, `POST /admin/simulate/bank-change-request` makes one arrive, numbered from `BCR-7470`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `BCR-7401`: by email from a domain one letter off the one on file, a new account in another country, a payment due in 2 working days, and a callback to the number in the email's signature, not the number on file. Proposal: back to the vendor master team for a callback to the number on file.
- `BCR-7402`: an earlier change exactly 90 days ago, a signal; a payment due on the 6th working day, not one. Proposal: signals to weigh.
- `BCR-7403`: an earlier change 91 days ago, one over the limit, and nothing else. Proposal: no signal found.
- `BCR-7404`: the signed form gives the account ending 4471, the email text the account ending 4417: disagree. Proposal: the records disagree.
- `BCR-7405`: a request to add a second account, not to replace the one on file: rules silent. Proposal: the rules do not cover it.
- `BCR-7499`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The vendor master team lead decides on a bank detail change and settles a disagreement between two records. The agent decides nothing, says nothing about who sent a request, judges no one and changes nothing.
