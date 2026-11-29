# Asset Condition Review

For an inspection round that has closed, sets out for each asset what the inspection, the tests, the failures and the open work orders show, so that the asset manager sees at once where each asset stands: the health index the utility's assets system works out under the condition rules, and the one rule that applies with its mark. It raises no work order and changes no asset record.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | An inspection round closing, each month, or a member of the asset team |
| How people meet it | An application: the Assets and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's assets system: the inspection round with the condition of each asset worked out, in one read. That read carries the failures from the outage records, the open work orders and the life-support and priority customers each asset serves |
| Changes | Saves a draft review. The draft raises no work order and leaves the round and every asset record as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the inspection round, every time. One read gives the round as the inspector closed it (each asset, whether it was inspected, the findings with their grades and the reason an asset was not inspected) and, for each asset, the system's measures with a sentence: its class, place and age, its tests and whether they are rising, its failures over the last 36 months, its open work orders, its inspection and the days overdue, the health index, the one rule that applies and the rules set aside.
- Writes one row for each asset, in the order of the round, with the system's sentences and the rule it applied. The mark is the system's standing: replace, refurbish, monitor, inspection overdue or cannot be told. A customer's row is marked life support or priority customer. It judges no asset again.
- Where a rule comes ahead of the index (three or more bursts on a water main, an inspection overdue), gives the system's rule and names the rule set aside with the mark it would give.
- Keeps a rising test at a low index under monitor, with the system's sentence on why the rule for replacement does not fire.
- Names every open work order on an asset in that asset's row.
- Names each customer an asset serves that is registered for life support or as a priority customer in a row of its own, right after the asset's row, with the system's sentence and a mark of its own (life support or priority customer), and in the summary. These rows change no asset's mark and no proposal. The saved draft, which takes one row for each asset, carries each such customer in its asset's row.
- Where an asset's index cannot be told because a test its class needs is not held, gives no index and names the asset as the record to settle.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the asset manager, the round is reviewed; or a record to settle first.

## What it does not do

- Raise, plan or change a work order, or change an asset record or the round.
- Decide to replace, refurbish or retire an asset. It gives the system's mark for the asset manager.
- Give an index the system cannot tell, or mark an asset by its own reading of a finding or a test.
- Fill in a test result, a failure, an inspection or a work order the records do not hold.
- Guarantee the same words on every run. The review is a draft for the asset manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The round's read already gives each asset's failures, open work orders and rule, so the agent reads neither the outage system, the work orders nor the condition rules apart.
- The Assets and compliance desk, which sends the round's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_condition_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft condition review. For the asset manager. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each asset and a row of its own for each life-support or priority customer, and a last line that starts "Proposal:".
5. The eight tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Asset Condition Review (automation)".
- **The form.** One field, "Inspection round": the round's id.
- **What a run does.** One work step hands the agent the message "Review the condition of inspection round" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. The asset team closes a round each month, and the closing starts the run: the arrival `inspection-round-closed` calls the workflow's webhook with the round's id. On the invented utility, `POST /admin/simulate/inspection-round-closed` closes one, numbered from `INS-351`. Such a round holds one asset inspected on the utility date, which comes out monitor.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `INS-311`, six assets. `TX-622` replace under AC-1 (index 4, acetylene rising to 14.2 ppm). `PL-3307` monitor under AC-3, with the open work order `WO-9001` named. `WM-804` replace under AC-4 though its index is 3 (4 bursts in 36 months, one of them `OUT-7006`). `GOV-902` inspection overdue under AC-5, by the system's 47 days. `TX-624` cannot be told under AC-6 (no oil test held). `TX-621` monitor under AC-3: its oil test is rising, but at index 2 AC-1 does not fire. Three customers each get a row of their own: `UP-4105` (life support, on `TX-622`), `UP-4117` (life support, behind the fuse `PL-3307` stands below) and `UP-4121` (a priority customer of the zone of `WM-804`). Proposal: for the asset manager, a record to settle first.
- `INS-312`, three assets, all monitor under AC-3. `WM-805` has one burst in 36 months, so AC-4 does not apply. Proposal: for the asset manager, the round is reviewed.
- `INS-319`: the system holds no such round. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The asset manager decides what is done with each asset and raises the work. An asset whose index cannot be told waits for its test, which the asset manager arranges. The agent decides nothing and changes nothing.
