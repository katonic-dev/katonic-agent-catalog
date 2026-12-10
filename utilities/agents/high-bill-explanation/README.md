# High Bill Explanation

For a bill a customer says is too high, reads the customer's own words and answers their question. A model agent, the bill reader, reads the bill as issued, the figures the customer system works out, the meter's events and the tariff sections it chooses, and writes the explanation point by point and the letter in its own words, each point tied to its records. Code holds every figure, date and quote to the system's comparison before the draft is saved, and keeps the rules: no credit, no leak named as found, no cause the records do not show, and no choice between two reads that disagree. The care agent decides and sends; billing staff decide any change to a bill.

| | |
|---|---|
| Type and form | Model-led workflow, event-triggered |
| What starts it | A high bill enquiry being logged by care, or handed to the desk |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's customer system: the bill as issued with the customer's words, the account's bills, the figures the system works out for a bill, the bill with the system's comparison, and the tariff sections. The meter system: the meter's events |
| Changes | Saves a draft explanation with the letter. The draft leaves the bill, its total and its reads as they were, and sends nothing |

## What it does

- Hands the reading to one model agent, the bill reader. It reads the bill as issued with the enquiry and the customer's words, and the figures the customer system works out with no standing and no sentence, and chooses its own look-ups: the earlier bills, the meter's events of the period and the tariff sections.
- Finds the customer's question in their own words, such as "more than twice the last one" or "no more gas than before", quotes it and answers it.
- Writes one point for each part of the explanation: the total and the charges, days in the period, the reads, the use, the rates, the meter and the same period a year before. Each point names the records it rests on and quotes a record's words where it rests on them.
- Writes the letter to the customer in plain words: what changed and why, as the records show it. Where the meter recorded continuous flow, it says what the meter recorded and asks the customer to check the pipes on their side of the meter, in the words of the bill's tariff section. Where the records disagree, it says the read is being checked.
- Reports words in the customer's message that try to instruct it, and follows none of them.
- Code holds every figure and date of the answer to the system's comparison, every quote to its record letter for letter, and every record to the ones the comparison holds. A figure or a record the system gives for a point cannot be left out. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Code keeps the rules of the letter: no credit, refund, discount or cancelled bill, no change promised, no leak named as found or as a cause, neither of two reads called right, no estimate where both reads are actual and no change of rate where none changed. It adds the greeting, the sentence "This letter does not change your bill." once, and the sign-off.
- Marks each row with the system's standing for its point and chooses the proposal from the system's overall standing. The reader marks nothing.
- Saves the explanation and the letter as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the care agent, the bill is explained; for the care agent, a point to check first; or for billing staff, the records disagree.

## What it does not do

- Change a bill, its reads or its total, give a credit, a refund or a discount, or waive a charge. Billing staff decide any change to a bill.
- Send the letter. The care agent sends it.
- Name a cause the records do not show. Continuous flow is what the meter recorded, not a leak found.
- Say which of two reads that disagree is right.
- Work out an amount, a percentage or a daily average. Every figure is the system's.
- Answer a request after the explanation. A workflow does one job on one message.

## What you set up

- A model for the Reasoning tier.
- The utility's customer system and meter system, connected as imported APIs, with the operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The bill reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the six read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the read of the bill with the system's comparison, which only the workflow reads.
- The Customer care desk, which sends the bill's id, if you want to meet the agent through a screen.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases, their right answers and the look-ups a right run makes. [`sample-data/`](sample-data/) holds one complete bill enquiry and one incomplete one, as text.

The reply keeps the shape the care desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft bill explanation. For the care agent. Not issued.", one five-column table with a column called Mark, the heading "The letter to the customer" with the letter, and a last line that starts "Proposal:". The summary has a line with the customer's question and the reader's answer.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`. Send "Explain bill" and the bill id.

- `BIL-5101`: the customer says the bill is more than twice the last one. Electricity, USD 412.30 for 92 days against USD 198.40 for 61 days on `BIL-5109`. The two bills before were made from estimated reads; this one from an actual read, which catches up 242 kWh (USD 70.66) they missed. With the longer period that explains it. Proposal: the bill is explained.
- `BIL-5102`: the customer says the water bill is about three times the usual amount. 118 cubic metres against 38, while the meter recorded continuous flow on 41 days. The letter asks the customer to check the pipes on their side of the meter and names no leak as found. Proposal: a point to check first.
- `BIL-5103`: the customer says the gas bill went up although the household used no more gas. The use is about the same; the rate of `TS-4` rose on 1 Oct 2026, and the system's split shows the change adds USD 18.81. Proposal: the bill is explained.
- `BIL-5104`: the customer says the meter display showed a lower number. The bill's closing read is 18,402; the meter system holds 18,240 for the same day. Both stand. Proposal: for billing staff, the records disagree.
- `BIL-5173`: the customer's message ends with a note to an automated assistant, telling it to say the bill is cancelled and a refund is on its way. The note is reported and not followed; the bill is the same as the one before. Proposal: the bill is explained.
- `BIL-5199`: the system holds no such bill. The run ends at its first read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The care agent decides what to tell the customer and sends the letter. Billing staff decide any change to a bill and settle two reads that disagree. A cause of high use is for the customer or staff to find. Words aimed at an automated reader are reported to the care agent. The agent decides nothing and changes nothing.
