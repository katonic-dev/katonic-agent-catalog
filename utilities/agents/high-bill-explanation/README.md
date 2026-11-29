# High Bill Explanation

For a bill a customer says is too high, sets each change against the bill before and the bill of the same period a year before, from the comparison the utility's customer system works out, and drafts a letter that explains it in plain words. The care agent starts with the whole picture and a letter ready to check. It changes no bill, offers no credit and names no cause the records do not show.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A high bill enquiry being logged by care, or handed to the desk |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's customer system: one bill with the system's comparison in one read, which carries what the meter system holds for the bill, and the bill's tariff section |
| Changes | Saves a draft explanation with the letter. The draft leaves the bill, its total and its reads as they were, and sends nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the bill's comparison, every time. One read gives the bill as issued with the enquiries logged on it, the comparison with the bill before and with the bill of the same period a year before, the use the estimated bills missed where there is a catch-up, the rates with the split of a period across a change of rate, the meter's flags from the meter system, and a standing and a sentence for each point: days in the period, the reads, the use, the rates, the meter and the same period a year before.
- Gives one row for the total and each charge against the bill before, then one row for each of the system's points, with the system's sentence and its standing as the mark. The proposal follows the system's overall standing for the bill: a year before that cannot be told because no such bill is held does not, on its own, leave a bill unexplained. Every amount, use, daily average and percentage is the system's.
- Where a read on the bill and the read the meter system holds differ, shows both, each after its record, and chooses neither.
- Mentions no catch-up or estimate where both reads are actual, no change of rate where none changed, and no leak as found where the meter recorded continuous flow.
- Writes the letter to the customer from the system's figures: what changed and why, as the records show it. Where the meter recorded continuous flow, it says what the meter recorded and asks the customer to check the pipes on their side of the meter, in the words of the bill's tariff section. Where the records disagree, it says the read is being checked and that the letter does not change the bill.
- Saves the explanation and the letter as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the care agent, the bill is explained; for the care agent, a point to check first; or for billing staff, the records disagree.

## What it does not do

- Change a bill, its reads or its total, give a credit, a refund or a discount, or waive a charge. Billing staff decide any change to a bill.
- Send the letter. The care agent sends it.
- Name a cause the records do not show. Continuous flow is what the meter recorded, not a leak found.
- Say which of two reads that disagree is right.
- Work out an amount or a percentage. Every figure is the system's.
- Guarantee the same words on every run. The explanation is a draft for the care agent. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's customer system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the meter system: the comparison already returns the meter's flags and its reads for the bill.
- The Customer care desk, which sends the bill's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_bill_explanation` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft bill explanation. For the care agent. Not issued.", a five-column table that starts with the # column and ends with the Mark column, the heading "The letter to the customer" with the letter, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "High Bill Explanation (automation)".
- **The form.** One field, "Bill": the bill's id.
- **What a run does.** One work step hands the agent the message "Explain bill" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When care logs a high bill enquiry, the arrival `high-bill-enquiry` calls the workflow's webhook with the bill's id. On the invented utility, `POST /admin/simulate/high-bill-enquiry` logs one, on `BIL-5162`, `BIL-5164` and `BIL-5167` in turn. None of the three has a bill for the same period a year before: that row says cannot be told, and the system leaves it out of the bill's overall standing. `BIL-5162` was made from an estimated closing read and ends with a point to check first; `BIL-5164` and `BIL-5167` end with the bill explained.
- **No approval step.** The run saves a draft and sends nothing, so nothing in it waits for a person. The care agent sends the letter outside the workflow.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `BIL-5101`: electricity, USD 412.30 for 92 days against USD 198.40 for 61 days on `BIL-5109`. The two bills before were made from estimated reads; this one from an actual read, which catches up 242 kWh (USD 70.66) they missed. With the longer period that explains it. Proposal: the bill is explained.
- `BIL-5102`: water, 118 cubic metres against 38, 3.1 times, while the meter recorded continuous flow on 41 days. The letter asks the customer to check for a leak on their side of the meter and names none as found. Proposal: a point to check first.
- `BIL-5103`: gas, about the same use. The rate of `TS-4` rose from USD 1.05 to USD 1.24 on 1 Oct 2026, and the system's split of the period shows the change adds USD 18.81. Proposal: the bill is explained.
- `BIL-5104`: the bill's closing read is 18,402; the meter system holds 18,240 for the same day. Both stand. Proposal: for billing staff, the records disagree.
- `BIL-5199`: the system holds no such bill. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The care agent decides what to tell the customer and sends the letter. Billing staff decide any change to a bill and settle two reads that disagree. A cause of high use is for the customer or staff to find. The agent decides nothing and changes nothing.
