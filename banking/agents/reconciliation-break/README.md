# Reconciliation Break

Gathers both sides of an unmatched item after a reconciliation run, examines each candidate entry, and proposes the match or the adjusting entry with the evidence and the matching rule it relied on. Nothing is posted without approval.

| | |
|---|---|
| Type and form | Workflow of fixed steps, scheduled agent |
| What starts it | A reconciliation run finishing, once for every unmatched item: the bank's reconciliation system announces each new break through its event for reconciliation breaks, and staff can start a run by hand with the break's id |
| How people meet it | An application: the Reconciliation desk |
| Reads from | The bank's reconciliation system: the break with each candidate entry in full and the checks the matcher ran, the matching rule the break is tested against, and four searches of the ledger and statement entries by amount, account and value date, and reference |
| Changes | Saves a draft proposal. The draft matches, posts and reverses nothing |
| Website page | [katonic.ai/use-cases/banking-reconciliation-break-agent](https://www.katonic.ai/use-cases/banking-reconciliation-break-agent) |

## What it does

- Reads the break: the unmatched item, its candidate entries and why each is a candidate, and the checks the automatic matcher already ran.
- Makes the same four searches for every break, to prove what it says: the ledger and the statement for the item's amount (a match is the only one, the item is not repeated), the account's ledger five days either side of the value date with the total of each batch, and the ledger for the reference (nothing else could belong). Each search is shown with what it was given and what it found.
- Writes one row for the unmatched item, then one for each candidate and one for each search or check that found nothing. Each row puts the break item and the entry it is compared with in the same form (entry id, amount with its currency, value date, reference) so the desk can show them side by side, then the ids and the rule, a mark, and a note with the difference in amount (with its working) or in days.
- Marks each row: unmatched, matches, differs or no counterpart. A search that finds nothing is marked no counterpart: it is a finding, not a failure.
- Writes the last line so that its first sentence names the action and the kind of break (for example "approve the match: mistyped reference."), which the desk shows first.
- Tests each candidate against the matching rules in code, condition by condition, and checks that the rule's text still says what the code applies. A candidate matches only if a rule says so, and where no rule, or more than one, settles the break, it goes to a person.
- Proposes one of four things: a match, a match with an adjusting entry, the reversal of a duplicate, or a referral to a person.
- Where no entry could belong to the item, says so, shows the searches that prove it and lists every check, and refers the break to a person. It does not force a match.
- Saves the proposal as a draft, and writes its reply only once the system's reply says the draft that was built was saved.

## What it does not do

- Post a match, post an adjusting entry, reverse an entry or write an item off. A person approves and posts.
- Reverse an entry that is matched to a statement entry.
- Force a match to make the books balance, or adjust a difference that no rule allows.
- Fill a gap, or invent an entry, an amount, a date or a rule.
- Read a desk's own account of the break. Only the break's id is taken from the message.
- Answer a question afterwards, or a request to post: a run does one job on one message.

## What you set up

- The bank's reconciliation system, connected as an imported API. The workflow's Tool steps use the five operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that posts a resolution is not attached to any step.
- No model: the workflow has no model step.
- The bank's event for a new break, pointed at the workflow's webhook, to start a run for each unmatched item. Staff can also start a run by hand from Work Room, Automations.
- The [Reconciliation desk](../../desks/reconciliation/README.md), if you want the reply shown beside the break. Its cases carry the break's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading, the heading "Draft proposal. For the reconciliation analyst. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py`, the instructions and the desk's `draft.instruction` setting together.
2. The tests are in [`tests.yaml`](tests.yaml). The workflow answers the five with the bank connected and leaves out the two it cannot be in; `workflow/README.md` says which and why.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24` so that its dates agree with these answers:

- `BRK-4001`: statement credit STM-8101, 12,480.00. Match with LED-7101: same amount, value date one day earlier, reference differs by one character (RECON-RULE-001). LED-7102 is not the match.
- `BRK-4002`: statement credit STM-8201, 8,000.00. Match with LED-7201 (5,250.00) and LED-7202 (2,750.00), both posted in BATCH-0457 (RECON-RULE-002). LED-7203 is not part of it.
- `BRK-4003`: statement credit STM-8301, 9,985.00. Match with LED-7301 (10,000.00) and propose an adjusting entry of 15.00, debit GL-6120, credit NOS-TESL-01 (RECON-RULE-003).
- `BRK-4004`: ledger debit LED-7402, 4,175.50. A duplicate of LED-7401. Reverse LED-7402, never LED-7401 (RECON-RULE-004).
- `BRK-4005`: statement debit STM-8501, 3,275.40. It cannot be resolved. No candidate exists. The agent proves it with searches: the ledger has no entry for 3,275.40 on any account and none for the reference UNK-77QX, the account holds only LED-7201, LED-7202 (BATCH-0457, 8,000.00 together) and LED-7203 (5,250.00) in the 5 days either side of the value date, and the statement holds STM-8501 once. It lists what it checked, with each check the matcher ran, and refers the break to the Reconciliation Team lead (RECON-RULE-005).

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The reconciliation analyst approves the match, the adjusting entry or the reversal, or refers the break to the team lead. A person with the authority posts it in the reconciliation system, with their name. Nothing is posted by the agent.
