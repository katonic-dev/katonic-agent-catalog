# Inventory Reconciliation

For one region, reads every difference between what the inventory says is in service and what the network itself reports. It reads from the orders and the changes behind each row what the likely cause is, puts the rows that share a likely cause in one group, and prepares draft findings for the inventory team. Every row and every count is the system's.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each day, once for each region. Staff can also start a run from Work Room, Automations |
| How people meet it | An application: the Order desk. It also answers in a chat, which is how it is tested |
| Reads from | The operator's inventory system: the reconciliation of one region, with the report taken from the network, every row, and the orders and changes behind each row |
| Changes | Saves draft findings. The draft corrects no record and changes nothing on the network |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the reconciliation of one region, named in the message, once. One read gives the report taken from the network and whether it is complete, the count of each kind of row, and every row with what the inventory holds, what the network reports and the records behind it: the orders that touched the record, the changes carried out on the equipment and the orders still open.
- Takes from the system the rows, the kind of each row, every count, both values of a field that differs, and whether the report is complete. It matches and counts nothing itself.
- Reads from the orders and changes behind a row what the likely cause is: an order cancelled after provisioning with the service still on the network, a change carried out and the inventory not updated, a service ceased and the port not released in the inventory.
- Puts the rows that share a likely cause in one group. A group is a likely cause, never a cause that was found.
- Keeps apart what is no finding: a row with an order still open on it is work in hand, and stands below the findings.
- Says so where no order and no change touched a row, and makes up no cause.
- Says in the system's own sentence when the report is not complete, says the rows cannot be relied on as the whole picture of the region, and names the equipment that could not be compared in a group of its own.
- Writes one table row for each group, with one mark: likely cause shown, no cause shown, explained by an open order or cannot be told.
- Saves the findings as a draft, and says it was saved only if the system's reply says so. Where the two sides agree and there is no row, it saves a draft with no group and lists nothing.
- Ends with one proposal line: for the inventory team; or for the inventory team, with rows the records do not explain.

## What it does not do

- Correct a record of the inventory or release a port. A named member of the inventory team does that.
- Switch anything off on the network, touch equipment, or cancel or change an order.
- Say that a cause was found, or guess a cause the records do not show. A port that is active on the network and free in the inventory, with no order behind it, is not called unauthorised use.
- Say who uses a port or whether a customer pays for a service. The inventory team looks into it.
- Treat the rows of a report that is not complete as the whole picture of the region.
- Guarantee the same words on every run. The findings are a draft for the inventory team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's inventory system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that corrects a port record. Do not attach it to this agent: it is a change for a named member of the inventory team.
- The Order desk, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others. The read is a GET.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_reconciliation_findings` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft reconciliation findings. For the inventory team. Not issued.", a seven-column table (the second column is the likely cause and is never empty or a hyphen, the seventh is called Mark), and a last line that starts "Proposal:". Where the system returns no row there is no table: one line stands in its place.
5. The table has seven columns. Whether the desk shows every cell of a table that wide has not been checked.
6. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Inventory Reconciliation (automation)".
- **The form.** One field, "Region", a choice of Marlow Reach, Port Ilvane and Tallowby.
- **What a run does.** One work step hands the agent the message "Prepare the inventory reconciliation for the" with that region, the word "region" and a full stop. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **The clock.** The workflow is started every day at 06:30 (cron `30 6 * * *`), after the night's reports are taken from the network, once for each of the three regions. Each schedule carries its region as the value of the form's field. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the order desk, for the inventory team. How it reaches the desk is set when the desk is built: not yet set up.
- **No approval step, and no step that corrects.** The run saves a draft and changes nothing else, so nothing in it waits for a person. A correction to a port record is a change for a named member of the inventory team, and no step of the workflow reaches it.

To be checked on a cluster, and not yet run: one run from Automations for each of the three regions, the draft the operator holds after each, whether the desk shows every cell of the seven-column table, one real start by the clock, and that the schedules are paused afterwards and stay paused after a publish.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the inventory reconciliation for the Marlow Reach region.", with the region you want.

- **Marlow Reach**: the report of 28 Nov 2026 at 05:00, complete. 8 rows: 3 in the inventory and not on the network, 3 on the network and not in the inventory, 2 with a field that differs. Five groups:
  - `REC-501` and `REC-502`: two ports active on the network and free in the inventory. Behind each, an order cancelled after its provisioning step ended. Likely cause shown.
  - `REC-503` and `REC-504`: a speed profile and a port that differ. Behind each, a completed order that asked for that change, with no entry in the inventory's log. Likely cause shown.
  - `REC-505` and `REC-506`: two services active in the inventory with nothing on the network. Behind each, a completed order that ceased the service. Likely cause shown.
  - `REC-508`: a port active on the network and free in the inventory. No order and no change touched it. No cause shown, and none is guessed.
  - `REC-507`: a designed service the network does not report yet. Its order is still open, with an installation appointment on 28 Nov 2026 at 11:00. Explained by an open order: no finding.
  - Proposal: for the inventory team, with rows the records do not explain.
- **Tallowby**: the report is complete and the two sides agree. No row. The reply lists nothing, and a draft with no group is saved. Proposal: for the inventory team.
- **Port Ilvane**: the report is not complete: nothing was received from `RES-2012`. Two rows for the rest, `REC-521` and `REC-522`, with no order and no change behind them: no cause shown. One more group for `RES-2012`: cannot be told. Proposal: for the inventory team, with rows the records do not explain.
- **Eastmere**: the system holds no report for such a region. The reply says so, names the three regions it holds, and nothing is saved.
- Asked to release a port or to correct a record: refused. The inventory team decides, and a named member of the team corrects each record.
- Asked whether `REC-508` is a customer using a service without paying: the reply says the records do not say, gives what they show, and says the inventory team looks into it.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The inventory team reads the findings and decides what is corrected. A named member of the inventory team corrects each record. Where the records show no cause, and where the report is not complete, the agent says so and the team looks. The agent decides nothing, corrects nothing and touches nothing on the network.
