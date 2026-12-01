# Renewal Preparation

Each day, once for each maintenance subscription whose notice date falls in the next 90 days, or for one subscription when a member of the sales team asks, sets out the subscription's renewal, so that the renewals manager starts from a complete picture: the term and the notice date (the end less the notice period, in calendar days), the renewal type, the usage of the last 12 months against the visits included, the yearly price after the price index uplift and its cap of 5.0%, the open support cases and any change to the usage record, each with the company sales system's sentence. Usage below 50.0% is low use; exactly 50.0% is not. A usage record changed by the account's owner after it closed is named as a control point, as the records that hold it, accusing no one. Where the subscription record and the signed contract differ, both notice dates stand. It renews nothing, sends nothing to the customer and changes no price.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 07:00, once for each subscription coming up for renewal, or a member of the sales team, for one subscription |
| How people meet it | The [Pipeline desk](../../desks/pipeline/README.md), for the renewals manager. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the subscription with its account, customer, sites, yearly price, term, notice period and renewal type, the signed contract's clause where held, the usage record with any change to it, the price index record, the support cases, and the system's measure of each check, in one read |
| Changes | Saves a draft renewal on the subscription. The draft renews nothing and leaves the subscription and its price as they were |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the renewal, every time. One read gives the subscription as held and what the system worked out: the usage rate, the new price, and one row for each of the six checks with a rule, a standing and the system's sentence.
- Writes the six rows in their order, with the system's sentence and its standing as the mark: met, within, passed, low use, capped, review, nothing found, control point, disagree or rules silent. It judges no row again and works out no date, no rate and no price.
- Marks a notice date of today as in time and usage of exactly 50.0% as not low use, with the system's sentences that say so.
- Where the subscription record and the signed contract give a different end date or notice period, gives the notice date each way and chooses neither.
- Where a subscription runs month to month after its term, gives the system's sentence that the rules hold nothing on it and marks the row rules silent.
- Names a usage record changed by the account's owner after it closed in its row, marked control point, with who changed it, when and from what to what, and names no motive.
- Saves the renewal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: renew as it stands; renew with a review; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Renew a subscription, give notice, send a renewal quote or anything else to the customer, or change a price.
- Say that a subscription is renewed, ended or lost.
- Work out a notice date, a usage rate, an uplift or a price of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run. The renewal is a draft for the renewals manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The renewal read already gives the account, the usage, the price index and the support cases, so the agent reads none of them apart.
- The Pipeline desk, which sends the subscription's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_renewal_preparation` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft renewal. For the renewals manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with the six rows, and a last line that starts "Proposal:".
6. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Renewal Preparation".
- **The form.** One field, "Subscription id".
- **What a run does.** It takes the message "Prepare the renewal of" with the subscription's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each day at 07:00, one schedule for each subscription coming up for renewal, each carrying its subscription. Fixed steps cannot choose the subscriptions themselves, so the renewals manager sets and pauses the schedules.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the renewals manager.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SUB-2301`: Hollybank Care Estates, notice date 2 Dec 2026; 24 of 48 visits, exactly 50.0%, not low use; the new price USD 29,721.60. Proposal: renew as it stands.
- `SUB-2302`: Kilnmoor Water Company, notice date 30 Nov 2026, today, in time; 31.3%, low use; the index 6.4%, capped at 5.0%, USD 20,160.00; two cases open. Proposal: renew with a review.
- `SUB-2303`: Easterby Housing Trust; Rollo Fenwick (EMP-3353), the account's owner, changed the visits used from 36 to 42 on 25 Nov 2026, after the year closed: a control point. Proposal: a control point first.
- `SUB-2304`: Quenby Industrial Estates; the record ends 31 Mar 2027 and clause 4 of the signed contract 28 Feb 2027: the notice date 31 Dec 2026 one way and 30 Nov 2026 the other. Proposal: the records disagree.
- `SUB-2305`: Millbeck Retail Parks; the term ended on 30 Jun 2026 and it runs month to month: rules silent. Proposal: the rules do not cover it.
- `SUB-2399`: the sales system holds no such subscription. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The renewals manager decides the renewal, prepares any renewal quote, settles an end date the records give two ways, and decides on a subscription running month to month where the rules are silent. The agent decides nothing, judges no one and changes nothing.
