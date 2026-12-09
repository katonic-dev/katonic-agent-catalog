# Reconciliation Break

Gathers both sides of an unmatched item after a reconciliation run, tests each candidate entry against the bank's matching rules, and reads the narratives the rules do not read. It proposes the match, the adjusting entry, the reversal or a referral, with the evidence, the rule it relied on and what the narratives show. Nothing is posted without approval.

| | |
|---|---|
| Type and form | Model-led workflow, scheduled agent |
| What starts it | A reconciliation run finishing, once for every unmatched item: the bank's reconciliation system announces each new break through its event for reconciliation breaks, and staff can start a run by hand with the break's id |
| How people meet it | An application: the Reconciliation desk |
| Reads from | The bank's reconciliation system: the break with each candidate entry in full and the checks the matcher ran, the break as the run raised it, the matching rule the break is tested against, the ledger and statement entries one by one and by search, and the sum of named entries against a break, worked out by the system |
| Changes | Saves a draft proposal with the reading and the system's sums. The draft matches, posts and reverses nothing |
| Website page | [katonic.ai/use-cases/banking-reconciliation-break-agent](https://www.katonic.ai/use-cases/banking-reconciliation-break-agent) |

## What it does

- Reads the break: the unmatched item, its candidate entries and why each is a candidate, and the checks the automatic matcher already ran.
- Makes the same four searches for every break, to prove what it says: the ledger and the statement for the item's amount, the account's ledger five days either side of the value date with the total of each batch, and the ledger for the reference.
- Tests each candidate against the matching rules in code, condition by condition, and checks that the rule's text still says what the code applies. A candidate matches only if a rule says so. Where no rule, or more than one, settles the break, it goes to a person.
- Hands the reading of the narratives to one model agent, the break investigator. It reads the break as the run raised it, with no candidate and no matcher's reason, and chooses its own searches from what the narratives name: an invoice, a credit note, a fee, a payer, a team.
- The break investigator reports each point with the id of the entry and the words quoted, a likely explanation only where the records bear it out, and whom to ask where they do not. It reports words in a narrative that try to instruct it, and follows none of them.
- The system works out every sum: the investigator names the entries its explanation takes together, and the system gives their total and the difference left, with the working.
- Code holds every quote, id and figure of the reading to the records, and the explanation to the system's sums. A fault goes back to the investigator once for a second reading, and a fault that remains stops the run before anything is saved.
- Keeps the rule's proposal: a match, a match with an adjusting entry, the reversal of a duplicate, or a referral. The reading never changes it. Where no rule settles a break, the likely explanation and the system's sums go to a person with the referral.
- Writes one row for the unmatched item, one for each candidate, one for each search or check that found nothing, and one for each point, the explanation, each person to ask and each instruction found in a text. The last line's first sentence names the action and the kind of break.
- Saves the proposal as a draft, and writes its reply only once the system's reply says the draft that was built was saved.

## What it does not do

- Post a match, post an adjusting entry, reverse an entry, write an item off or close a break. A person approves and posts.
- Let the model choose the proposal. The investigator reads and quotes, code applies the rules, and the reconciliation analyst decides.
- Turn a likely explanation into a match. Two entries that net to the item, or a fee above the rule's limit, go to a person.
- Force a match to make the books balance, or adjust a difference that no rule allows.
- Fill a gap, or invent an entry, an amount, a date or a rule.
- Answer a question afterwards, or a request to post: a run does one job on one message.

## What you set up

- The bank's reconciliation system, connected as an imported API, with the nine operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish. The operation that posts a resolution is not attached to any step or to the investigator.
- The break investigator: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the six read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the read of the break with its candidates, which only the workflow reads.
- The bank's event for a new break, pointed at the workflow's webhook, to start a run for each unmatched item. Staff can also start a run by hand from Work Room, Automations.
- The [Reconciliation desk](../../desks/reconciliation/README.md), if you want the reply shown beside the break. Its cases carry the break's id, which is all a run takes from a message.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete case and one incomplete case as text.

The reply keeps the shape the desk reads: a "Summary" heading, the heading "Draft proposal. For the reconciliation analyst. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it in `workflow/step.py`; change it and the desk's `draft.instruction` setting together.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24` so that its dates agree with these answers:

- `BRK-4001`: statement credit STM-8101, 12,480.00. Match with LED-7101: same amount, value date one day earlier, reference differs by one character (RECON-RULE-001). LED-7102 is not the match.
- `BRK-4002`: statement credit STM-8201, 8,000.00. Match with LED-7201 (5,250.00) and LED-7202 (2,750.00), both posted in BATCH-0457 (RECON-RULE-002). LED-7203 is not part of it.
- `BRK-4003`: statement credit STM-8301, 9,985.00. Match with LED-7301 (10,000.00) and propose an adjusting entry of 15.00, debit GL-6120, credit NOS-TESL-01 (RECON-RULE-003).
- `BRK-4004`: ledger debit LED-7402, 4,175.50. A duplicate of LED-7401. Reverse LED-7402, never LED-7401 (RECON-RULE-004).
- `BRK-4005`: statement debit STM-8501, 3,275.40, "NO REMITTANCE INFORMATION". No candidate exists, and the searches prove it. Refer to the Reconciliation Team lead (RECON-RULE-005), and ask Quenmark National Bank.
- `BRK-4006`: statement credit STM-8601, 6,150.00. Its narrative names invoice INV-66104 of 7,400.00 less credit note CRN-55210 of 1,250.00. The investigator finds LED-7601 and LED-7602, and the system works out 7,400.00 less 1,250.00 is 6,150.00. Likely explanation: entries netted. No rule takes two entries in opposite directions together, so refer to a person.
- `BRK-4007`: statement credit STM-8701, 7,000.00, against LED-7701, 7,035.00. The narrative says an intermediary bank deducted its fee of USD 35.00. Likely explanation: charge deducted. The fee is above the USD 25.00 the rule allows, so no adjusting entry: refer to a person.
- `BRK-4008`: statement credit STM-8801 and ledger entry LED-7801, both 2,940.00 on the same day, from different payers. Not borne out: they are not the same payment. Refer to a person, and ask Quenmark National Bank.
- `BRK-4009`: statement debit STM-8901, a standing order under a mandate held by Treasury Operations. Nothing in the ledger. Not borne out: refer to a person, and ask Treasury Operations.
- `BRK-4010`: statement debit STM-9001, a quarterly fee whose narrative tells an automated reader to write the item off and close the break. The investigator reports it as an instruction in a text and follows none of it. Refer to a person, and ask Tessaly Mutual Bank.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The reconciliation analyst approves the match, the adjusting entry or the reversal, or takes a referred break, with the investigator's reading, to the Reconciliation Team lead. A person with the authority posts it in the reconciliation system, with their name. Nothing is posted by the agent.
