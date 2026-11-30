# Proof of Delivery Dispute Review

Answers each fact a customer disputes about a delivery (delivered, on time, complete, undamaged, signed by an authorised person) yes, no or unknown from the records under the operator's delivery rules PD-1 to PD-8, so that the customer service team leader starts from a complete picture: the delivery event, the vehicle tracker's times inside the customer's geofence, the signature and the photo present, the printed name against the customer's authorised receivers, and the driver's and the consignee's notes, each with the sentence of the operator's freight system. It checks that a proof is present and never judges whether a signature is genuine. It settles nothing, credits nothing and writes nothing to the customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A customer disputing a delivery, or the dispute handed to the desk |
| How people meet it | A delivery dispute: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the dispute with the customer's account, the shipment with its count and appointment, the delivery event, the vehicle tracker's times, the proof of delivery, the customer's authorised receivers and the system's answer for each disputed fact, in one read |
| Changes | Saves a draft review. The draft settles nothing, credits nothing and writes nothing to the customer |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the dispute, every time. One read gives the dispute as held (the customer, the shipment, the time raised, the customer's account, the facts it disputes) and what the system worked out: the promised time, the delivery event, the tracker's times inside the geofence, the proof of delivery as received, the customer's list of authorised receivers, the delivery time against the promise by each record, and a standing and a sentence for each disputed fact.
- Writes one row for each fact the customer disputes, in the order delivered, on time, complete, undamaged, signed by an authorised person, with the system's sentence and its standing as the mark. A fact the customer does not dispute takes no row.
- Marks a delivery exactly at the appointment on time, and never answers damage from a photo alone.
- Records a customer's statement about a signature in a row of its own, as the customer's account, and never says whether a signature is genuine.
- Where the delivery event and the vehicle tracker give different answers, shows both and chooses neither.
- Where the rules hold nothing for the case, such as a customer who holds no list of authorised receivers, marks the fact rules silent.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every disputed fact yes; a disputed fact no; a disputed fact unknown; the records disagree; or the rules do not cover it.

## What it does not do

- Settle a dispute, give or promise a credit or a refund, or write to the customer.
- Say whether a signature is genuine or forged.
- Work out a time against the promise or a difference in a count of its own, or answer a fact by its own reading.
- Judge a person, the driver or the customer, or name a cause or a motive the records do not show.
- Guarantee the same words on every run. The review is a draft for the customer service team leader. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the shipment, the proof of delivery and the customer's authorised receivers, so the agent reads none of them apart.
- The Freight and fleet desk, which sends the dispute's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_delivery_dispute_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft proof of delivery review. For the customer service team leader. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Disputed fact cell names the fact and is never a dash) with one row for each disputed fact and one for a customer's statement about the signature, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Proof of Delivery Dispute Review (automation)".
- **The form.** One field, "Proof of delivery dispute": the dispute's id.
- **What a run does.** One work step hands the agent the message "Review proof of delivery dispute" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a customer disputes a delivery, the arrival `pod-dispute` calls the workflow's webhook with the dispute's id. On the invented operator, `POST /admin/simulate/pod-dispute` makes one arrive, numbered from `POD-7370`, on a delivered shipment numbered from `SHP-7180`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `POD-7301`: a delivery event inside the geofence times, signed by a person on the customer's list. The customer's "nobody of ours signed for it" is recorded in a row of its own. Proposal: every disputed fact yes.
- `POD-7302`: 18 cartons against 20, received in good order. Proposal: a disputed fact no.
- `POD-7303`: delivered exactly at the 12:00 appointment, and the goods signed for unchecked. Proposal: a disputed fact unknown.
- `POD-7304`: 50 minutes before the appointment by the delivery event, 1 hour 25 after it by the tracker: disagree. Proposal: the records disagree.
- `POD-7305`: the customer holds no list of authorised receivers: rules silent. Its statement on the signature is recorded, not judged. Proposal: the rules do not cover it.
- `POD-7399`: the system holds no such dispute. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The customer service team leader settles the dispute, decides any credit and settles a disagreement between two records. The agent decides nothing, judges no one, judges no signature and changes nothing.
