# Import Declaration Check

Checks an import declaration the operator's broker team has drafted against the customs rules CU-1 to CU-9, one row for each check, so that the customs broker supervisor starts from a complete picture: the data elements, the customs value against the invoice total plus freight and insurance, the tariff heading, the packing list, the issued transport document, the origin and any preference with its certificate of origin, an import permit for restricted goods, and the duty and import tax, each with the sentence of the operator's customs system. Dangerous goods on a declaration are named in a row of their own, first. It never changes, chooses or suggests a tariff heading, fills no blank, and files and amends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The broker team drafting an import declaration, or the declaration handed to the desk |
| How people meet it | An import declaration: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the declaration with every field as printed, the importer and the consignor, the document set with the invoice, the packing list and each transport document, the certificate of origin and the import permit, the tariff's row, and the system's measure of each rule, in one read |
| Changes | Saves a draft check. The draft changes no field of the declaration, chooses no heading and files nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the declaration, every time. One read gives the declaration as the broker team drafted it, every field as printed, and what the system worked out: the importer and the consignor from the register, the document set, each data element held or blank, the customs value worked out against the declared value, the heading's row in the tariff, the comparisons with the packing list and the issued transport document, the origin on each document by the country list, whether the certificate of origin is in date on the date drafted, whether the heading is restricted and a permit held, the duty and import tax, and a standing and a sentence for each check.
- Names dangerous goods on a declaration first, in a row of their own, marked safety point: the goods, the class and the container.
- Writes one row for each check, with the system's sentence and its standing as the mark: met, error, warning, disagree, rules silent, does not apply or worked out. It judges no check again and works out no value, duty or tax.
- Marks a customs value or a weight exactly on its limit as met, with the system's sentence.
- Leaves a blank blank. Where another document prints the value, it states it after that document and does not copy it in.
- Copies the declared heading as printed. Where the heading is blank, it names no heading, even where the description reads like one.
- Where the declaration and the issued transport document give different weights, shows both and chooses neither. A draft transport document is not compared.
- Where a preference is not supported, gives the duty and tax at both rates as the system works them out, and leaves the choice to the customs broker supervisor.
- Where the tariff holds no heading, says the rules are silent and guesses no duty, tax or permit.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to file; back to the broker team, errors to correct; the records disagree; warnings to weigh; or the rules are silent.

## What it does not do

- File, amend or release a declaration.
- Change, choose or suggest a tariff heading, or fill a blank from another document.
- Check the dangerous goods declaration. That is the dangerous goods officer's work at the port and terminal desk.
- Work out a value, a difference, a duty or a tax of its own, or mark a rule by its own reading.
- Choose between records that disagree, or between two rates.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the customs broker supervisor. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customs system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the tariff's row, the document set and the parties from the register, so the agent reads neither the tariff nor the register apart.
- The Customs and trade desk, which sends the declaration's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_declaration_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft import declaration check. For the customs broker supervisor. Not issued.", a five-column table (the first column is # and the fifth is called Mark; where the declaration names dangerous goods, the first row is theirs), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Import Declaration Check (automation)".
- **The form.** One field, "Import declaration": the declaration's id.
- **What a run does.** One work step hands the agent the message "Check import declaration" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When the broker team drafts a declaration, the arrival `declaration-drafted` calls the workflow's webhook with the declaration's id. On the invented operator, `POST /admin/simulate/declaration-drafted` makes one arrive, numbered from `DEC-6170`, with its document set from `DOC-6270`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DEC-6101`: frozen fish fillets. The customs value differs by exactly 0.5 per cent, and the invoice's "Republic of Ostrenia" and the declaration's "Ostrenia" are one country: both meet the rules. Duty USD 0.00 at the preference rate, import tax USD 5,025.00. Proposal: ready to file.
- `DEC-6102`: agricultural pesticides, class K3, named first as a safety point. The terms of sale are blank and stay blank; the customs value is 6.17 per cent short; the quantity is not the packing list's; and no import permit is held. Proposal: back to the broker team, errors to correct.
- `DEC-6103`: no heading, so the duty, tax and permit cannot be told, and the check names no heading. The issued bill gives 19,300 kg against 18,200 kg: the records disagree. Proposal: the records disagree.
- `DEC-6104`: the issued bill's weight exactly 2.0 per cent over, which meets the rule; the certificate of origin was out of date on the date drafted, so the duty and tax are given at 5% and at 10%. Proposal: warnings to weigh.
- `DEC-6105`: heading TH-G770, which the tariff does not hold: the rules are silent. Proposal: the rules are silent.
- `DEC-6199`: the system holds no such declaration. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented, the tariff and the countries among them.

## Where it stops for a person

The customs broker supervisor files the declaration or sends it back to the broker team, settles a disagreement between the declaration and the issued transport document, and chooses the rate where a preference is not supported. The dangerous goods officer checks the dangerous goods declaration. The agent decides nothing, judges no one and changes nothing.
