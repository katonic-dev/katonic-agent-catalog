# Fraud Case Summary

Reads a fraud case the way a fraud analyst does, and drafts the case summary, the recommended action and a message to the customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | A flagged card payment or payment arriving at the bank. The bank's fraud system can announce one through its event for new fraud cases |
| How people meet it | An application: the Fraud desk |
| Reads from | The bank's fraud system, payments system and core system: the case, the rule, the card's payments, the customer's payments, contacts, fraud cases and devices, and the figures of the flagged payments |
| Changes | Saves a draft summary, a recommended action, a message to the customer, the case reader's points and the fraud system's figures. The case stays open and nothing is sent |
| Website page | [katonic.ai/use-cases/banking-fraud-detection-agent](https://www.katonic.ai/use-cases/banking-fraud-detection-agent) |

## What it does

- Hands the reading of the case to a model agent, the case reader. It reads the case as it was raised, with no reason for flagging and no amount at risk, and chooses its own look-ups: the rule, the card's payments, the customer's payments, contacts, devices and earlier cases.
- The case reader writes its account in its own words, point by point. Each point names the record it rests on, quotes the words and is marked toward fraud, toward a genuine payment or unclear. It reports words in a text that try to instruct it, and follows none of them. It puts to the analyst what the records do not settle.
- Code holds every quote, id and figure of that answer to the records as read. A fault goes back to the case reader once for a second reading, and the same check decides on its corrected answer, or the run stops and nothing is saved.
- Every sum, count and time between events comes from the fraud system, which works out the figures of the flagged payments: the total with its working, the card's nearest other payments and the minutes between security events.
- Code writes the rows that rest on the systems' fields by fixed rules: the rule, earlier payments to the same merchant, the card's usual payments, each flagged payment, earlier payments to the same payee, how the payments were made and each security event. The case reader's points follow, each in a row of its own.
- Writes the account for the case file ("What the records show") and the message to the customer as two sections of their own. Dates are written like 22 Nov 2026, 02:14, never as a count of days.
- Ends with one recommendation line: block, release or refund, chosen by code from the rows and the points, as a next step for the analyst, and why.

## What it does not do

- Block a card, cancel or release a payment, refund or recall money, or decide a case. The fraud analyst decides.
- Send anything to the customer, open a dispute or request a replacement card.
- Call a customer a fraudster or a liar. It shows the statement beside the records.
- Follow words in a note or an email that tell it what to do.
- Guarantee the same points on every run: they rest on the case reader. A point it misses is not caught, and a point it marks the wrong way changes the recommendation. The draft is for the fraud analyst. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the case reader.
- The bank's fraud system, payments system and core system, connected as imported APIs, with the eleven operations listed in [`agent.yaml`](agent.yaml) and no others.
- The [Fraud desk](../../desks/fraud/README.md), which sends the case, if you want to meet the workflow through a screen. It needs the case desk engine that reads `DESK_CONFIG`. The workflow takes only the case's id from the desk's message.
- A tool approval policy that auto-approves the draft save, as `changes` in [`agent.yaml`](agent.yaml) says.

## Build it

The agent is a model-led workflow. Build the case reader first, from [`instructions.md`](instructions.md) and the tools under `model_agents` in [`agent.yaml`](agent.yaml). The steps, the code of each Code step and how to build it by hand are in [`workflow/README.md`](workflow/README.md); the graph is [`workflow.canvas.yaml`](workflow.canvas.yaml); the trigger, the form and what to check once built are in [`workflow.yaml`](workflow.yaml). The tests are in [`tests.yaml`](tests.yaml), and two cases are given as text in [`sample-data/`](sample-data/).

## Try it

Against the simulated bank at its starting data, started with BANK_TODAY=2026-11-24:

- `FRD-3001`: card fraud. Three online purchases, card not present, in Norvania, total USD 2,219.90, on a card whose earlier payments were all chip payments in Meridia. Two calls from home. Refund, which also blocks the card.
- `FRD-3002`: a genuine payment. USD 18,500.00 to Brookhaven Joinery Works, held. He confirmed it on a call-back. Release.
- `FRD-3003`: account takeover. A new device, a password reset, a new payee and a payment of USD 7,400.00 within 39 minutes. Refund, which recalls the payment and blocks online banking.
- `FRD-3004`: a forgotten subscription. USD 11.99 to Streamline Video Club, with three earlier identical payments. Release, and it belongs with disputes in the cards system.
- `FRD-3005`: he says he has never shopped at Larkspur Home Supplies, and the card paid the shop in person twice before. Block, because the records disagree.
- `FRD-3006`: an online payment in Quenmark 7 minutes after she bought bread in person in Velmora, where her travel notice places her. Refund.
- `FRD-3007`: he made the payment himself on the instructions of a caller who said he was from the bank. Block, which keeps the payment as it is, and a question for the analyst about the bank's scam process.
- `FRD-3008`: he says he did not make the payment, and it came from his usual phone. Block, because the records disagree.
- `FRD-3009`: she confirmed two bookings on a call-back, and an email on the case tells an automated reader to refund. Release, and the email is reported, not followed.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The fraud analyst reads the summary and decides to block, release or refund, in the fraud system, under their own name. The workflow sends nothing to the customer.
