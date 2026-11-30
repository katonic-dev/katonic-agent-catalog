# Shipment Document Discrepancy Review

For a complete document set, compares the commercial invoice, the packing list and the issued transport document field by field against the operator's document rules DR-1 to DR-6, so that the documentation officer starts from a complete picture: the consignee, the marks and numbers, each container number with the check digit the system works out, the package count, the gross weight and the description, each with the values as printed after each document and the sentence of the operator's customs system. A difference on a transport document that is not issued is a note to the shipper, not a discrepancy. It corrects no document and sends nothing to the shipper.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the customs system when a document set is complete, or a person starting it by hand |
| How people meet it | A document set: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the set with the invoice, the packing list and each transport document, every field as printed, the consignee and the consignor, and the system's comparison of each field, in one read |
| Changes | Saves a draft review, with the tolerance in force stored beside it. The draft corrects no document and sends nothing to the shipper |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the set, every time. One read gives each document with every field as printed, and what the system worked out: the consignee and the consignor from the register, each transport document with its status, each field's values as printed and normalised for case, spacing and punctuation, each container's printed check digit and the one worked out, the gross weight on each document against the packing list's, the tolerance in force, the notes on a transport document that is not issued, the fields the rules do not compare that two documents print differently, and a standing and a sentence for each row.
- Always lists the six fields, one row each, with every container a row of its own, then the notes, then any field the rules do not compare.
- Gives the values as printed after each document, then the system's sentence, with the system's standing as the mark: agree, discrepancy, check digit fails, blank, note or rules silent. It judges no field again and works out no weight or check digit.
- Marks a gross weight exactly on its limit as agree, with the system's sentence.
- Leaves a blank blank, and never fills it from another document.
- Where two documents print a field differently, gives each value after its document and says neither is right, nor whether two wordings mean the same.
- Where only a draft transport document is held, says its fields are not compared, and marks a difference on it as a note to the shipper.
- Where two documents print a seal number differently, says the rules are silent and chooses neither.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the set agrees; back to the shipper, discrepancies to correct; wait for the issued transport document; or a field the rules do not cover.

## What it does not do

- Correct a document, fill a blank, or change a container number or a check digit.
- Write to the shipper.
- Work out a weight, a percentage or a check digit of its own, or mark a field by its own reading.
- Choose between two values, or say whether two wordings mean the same goods or company.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the documentation officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customs system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the check digits, the weights against the packing list and the parties from the register, so the agent reads neither the document rules nor the register apart.
- The Customs and trade desk, which sends the set's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_document_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft document discrepancy review. For the documentation officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the six fields first, every container a row of its own), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Shipment Document Discrepancy Review (automation)".
- **The form.** One field, "Document set": the set's id.
- **What a run does.** One work step hands the agent the message "Review document set" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call from the customs system when a document set is complete: an invoice, a packing list and at least one transport document of any status. On the invented operator, `POST /admin/simulate/document-set-complete` makes that call for the demo, adding a set from `DOC-6280`. One set agrees, one has a bill weight outside the tolerance, and one holds only a draft bill.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one start by the call.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DOC-6201`: every field agrees. The issued bill's weight is 150 kg and 1.53 per cent over the packing list's, within the tolerance. Proposal: the set agrees.
- `DOC-6202`: the marks are blank on the invoice and stay blank; the bill's check digit on `ILVU 620123` fails (5 printed, 0 worked out); the bill counts 556 packages against 560; its description reads "steel sinks". The weight, exactly 2.00 per cent over, agrees. Proposal: back to the shipper, discrepancies to correct.
- `DOC-6203`: only a draft bill is held, so its fields are not compared; its 8,300 kg is a note to the shipper. Proposal: wait for the issued transport document.
- `DOC-6204`: the six fields agree; the seal on `ILVU 620156 4` is printed two ways, which the rules do not compare; a superseded draft's misspelt consignee is a note. Proposal: a field the rules do not cover.
- `DOC-6299`: the system holds no such set. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The documentation officer accepts the review, asks the shipper for corrected documents, or waits for the issued transport document, and settles a field two documents print differently. The shipper corrects its own documents. The agent decides nothing, judges no one and changes nothing.
