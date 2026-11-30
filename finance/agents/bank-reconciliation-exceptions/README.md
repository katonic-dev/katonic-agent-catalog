# Bank Reconciliation Exceptions

For one bank account and one statement date, sets out each bank line the system did not match and each ledger item not yet on the statement, so that the treasury accountant starts from a complete picture before clearing them: the one candidate with an identical reference and the differences, a bank fee with no entry, an unknown receipt, a timing difference within its days or overdue, a transfer between the company's own accounts seen on one side only, a match a person made between amounts that differ, and the unexplained difference the system works out, each with the sentence of the company's ledger. A transfer on one side only is named in a row of its own, as the record that holds it, accusing no one. It matches nothing, enters nothing and says whose a receipt is to no one.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day at 07:00, one run for each of the five bank accounts, for the statement of the working day before, or the treasury accountant |
| How people meet it | A bank reconciliation: the Close and controls desk. The treasury accountant can also start it from Work Room, Automations |
| Reads from | The company's ledger: the account with its last four digits, the statement with its lines, the ledger's balance, the open ledger items, the matches a person made, the later statements and the system's measure of each exception and the unexplained difference, in one read |
| Changes | Saves a draft bank reconciliation review. The draft matches nothing and enters nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the account on the statement date, every time. One read gives the statement as held (the opening balance, each line with the bank's reference and text, and the printed closing balance), the ledger's balance at the end of the day, every ledger item not yet matched, every match a person made that holds a difference and the statements held after the date, and what the system worked out: a standing and a sentence for each unmatched line, each open item, each transfer's other side, each match by a person, the closing balance where the two figures differ and the unexplained difference, with the count of lines it matched.
- Writes one row for each exception, in the system's order, and the unexplained difference last, with the system's sentence and its standing as the mark: candidate, entry needed, unknown receipt, within days, overdue, one side only, amounts differ, zero, unexplained, disagree or rules silent. Lines the system matched take no row. It judges no row again and works out no balance, last day or count of working days.
- Marks a cheque whose last day is after the statement date, and a cheque that cleared early in the next month inside its days, as within days, as the system does: neither is a finding.
- Offers only the ledger item with the identical reference as a candidate, and gives no payer for an unknown receipt.
- Where the printed closing balance and the opening balance plus the lines differ, shows both, with the unexplained difference worked out each way, and chooses neither.
- Where the rules hold nothing for a line, such as a payment the bank returned, marks it rules silent and gives the line the bank's text names.
- Names a transfer seen on one side only in a row of its own, marked one side only, and a match a person made between amounts that differ with both amounts, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: reconciled; items to clear; an unexplained difference to find; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Match a line to an item, enter or post an item, or say whose a receipt is.
- Post an amount to make an account reconcile. A difference is explained, never forced.
- Offer an item on amount, date or party alone.
- Work out a balance, a difference, a last day or a count of working days of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the treasury accountant. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The reconciliation read already gives the account, the statements held after the date and every rule worked out, so the agent lists neither the accounts nor the statements apart.
- The Close and controls desk, which sends the account and the date, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_bank_reconciliation_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft bank reconciliation exceptions. For the treasury accountant. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Item cell is never a dash) with one row for each exception and the unexplained difference last, and a last line that starts "Proposal:".
5. The sixteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Bank Reconciliation Exceptions (automation)".
- **The form.** Two fields: "Bank account", one of the five accounts, and "Statement date (leave empty for the latest)", written as day, short month and year.
- **What a run does.** One work step hands the agent the message "Review bank reconciliation exceptions for account" with the account and "on" with the date. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each working day at 07:00: five schedules, one for each account, each leaving the date empty. The ledger reads an empty date as the latest statement held before the company's date, so on a Monday the run reviews the Friday before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each account test, the draft the company holds after each, one run with the date left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `1010` on `27 Nov 2026`, or the date left empty on 30 Nov 2026: a direct debit USD 45.00 apart, a bank fee with no entry, an unknown receipt and a cheque 4 working days overdue; a cheque within its days. Proposal: items to clear.
- `1010` on `30 Oct 2026`: a batch matched to two payments and a cheque that cleared early in the next month. Proposal: reconciled.
- `1030` on `26 Nov 2026` and `1035` on `27 Nov 2026`: a transfer to the payroll account seen on one side only. Proposal: a control point first.
- `1015` on `27 Nov 2026`: an unknown receipt and a match made between amounts USD 150.00 apart, USD 150.00 unexplained. Proposal: an unexplained difference to find.
- `1040` on `27 Nov 2026`: the printed closing balance USD 440.00 away from the lines. Proposal: the records disagree.
- `1030` on `27 Nov 2026`: a payment the bank returned. Proposal: the rules do not cover it.
- `1099`, and `1010` on `28 Nov 2026`: not held. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The treasury accountant matches and enters items, finds whose an unknown receipt is, settles a disagreement between two records and decides when an account is reconciled. The agent decides nothing, judges no one and changes nothing.
