# Stalled Deal List

Each Monday, once for each account owner, or for one owner when a member of the sales team asks, lists every open opportunity of the owner in order of close date, so that the sales director starts from a complete picture: the stage, the close date, the last activity and the days since it against the stage's limit (qualify 21, propose 14, negotiate 10), each with the company sales system's sentence. A close date that has passed, an activity recorded more than 7 days after its date, the activities and the calendar giving a different last date, and a deal on hold at the customer's request each take the mark the rules give. A late record is named as a control point, as the records that hold it, accusing no one. It contacts no one and changes no deal.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:00, once for each account owner, or a member of the sales team, for one owner |
| How people meet it | The [Pipeline desk](../../desks/pipeline/README.md), for the sales director. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the owner from the register, each open opportunity with its stage, close date, activities and the calendar's meeting records, and the system's measure of each, in one read |
| Changes | Saves a draft stalled deal list, kept as STL-<owner>-<date>. The draft contacts no one and leaves every deal as it was |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the list, every time. One read gives the list's id, the owner and the company's date, then what the system worked out: each open opportunity in order of close date with its stage, close date, last activity and days since it, and one row for each with a rule, a standing and the system's sentence.
- Writes one row for each opportunity, with the system's sentence and its standing as the mark: active, stalled, close date passed, nothing found, control point, disagree or rules silent. It judges no row again and works out no day, no date and no limit.
- Marks days exactly at the stage's limit as active, with the system's sentence that says so.
- Where the activities and the calendar's meeting record give a different last date, shows the days each way and chooses neither.
- Where a deal is on hold at the customer's request, gives the system's sentence that the rules hold nothing on its days and marks the row rules silent.
- Names an activity recorded more than 7 days after its date in its opportunity's row, marked control point, with both dates, and names no motive.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing stalled; deals to follow up; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Contact an owner or a customer, chase a deal, or change a deal's stage, close date or next step.
- Say that a deal is lost, won, dead or safe.
- Work out a count of days, a limit or a date of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run. The list is a draft for the sales director. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The list read already gives the owner from the register and every opportunity with its activities and meeting records, so the agent reads neither the register nor the opportunities apart.
- The Pipeline desk, which sends the owner's employee id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_stalled_deal_list` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft stalled deal list. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Opportunity cell is never a dash) with one row for each open opportunity, and a last line that starts "Proposal:".
6. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Stalled Deal List".
- **The form.** One field, "Account owner (employee id)".
- **What a run does.** It takes the message "List the stalled deals of" with the owner's employee id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each Monday at 07:00, one schedule for each of the five account owners, each carrying its owner. On the invented company, whose date is pinned at 30 November 2026 (a Monday), each run is the list for that day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the sales director.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `EMP-3040`: four open opportunities, all active; OPP-1514 is 10 days since its last activity, exactly the limit for negotiate, which is not stalled. Proposal: nothing stalled.
- `EMP-3041`: OPP-1502's close date of 25 Nov 2026 has passed, and OPP-1542 is 12 days since its last activity against 10. Proposal: deals to follow up.
- `EMP-3351`: ACT-1621, a call dated 18 Nov 2026, was recorded on 29 Nov 2026, 11 days after its date: OPP-1503 at a control point. Proposal: a control point first.
- `EMP-3352`: OPP-1512 is 13 days by the activities and 4 days by the calendar's CAL-4412: disagree. Proposal: the records disagree.
- `EMP-3353`: OPP-1505 is on hold at the customer's request: rules silent. Proposal: the rules do not cover it.
- `EMP-3399`: the register holds no such owner. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales director decides which deals are followed up and with whom, settles a disagreement between the activities and the calendar, and decides on a deal on hold where the rules are silent. The agent decides nothing, judges no one and changes nothing.
