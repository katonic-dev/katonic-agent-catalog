# Import Declaration Check

Checks an import declaration the operator's broker team has drafted against the customs rules CU-1 to CU-9, one row for each check, so that the customs broker supervisor starts from a complete picture: the data elements, the customs value against the invoice total plus freight and insurance, the tariff heading, the packing list, the issued transport document, the origin and any preference with its certificate of origin, an import permit for restricted goods, and the duty and import tax, each with the sentence of the operator's customs system. Dangerous goods on a declaration are named in a row of their own, first. It never changes, chooses or suggests a tariff heading, fills no blank, and files and amends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The broker team drafting an import declaration, or the declaration handed to the desk |
| How people meet it | An import declaration: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the declaration with every field as printed, the importer and the consignor, the document set with the invoice, the packing list and each transport document, the certificate of origin and the import permit, the tariff's row, and the system's measure of each rule, in one read |
| Changes | Saves a draft check. The draft changes no field of the declaration, chooses no heading and files nothing |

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
- Answer a question after the check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's customs system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the tariff's row, the document set and the parties from the register, so the agent reads neither the tariff nor the register apart.
- The Customs and trade desk, which sends the declaration's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the customs system's read gives every check, figure, standing and sentence the reply needs, and code writes the reply. A declaration the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DEC-6101`: frozen fish fillets. The customs value differs by exactly 0.5 per cent, and the invoice's "Republic of Ostrenia" and the declaration's "Ostrenia" are one country: both meet the rules. Duty USD 0.00 at the preference rate, import tax USD 5,025.00. Proposal: ready to file.
- `DEC-6102`: agricultural pesticides, class K3, named first as a safety point. The terms of sale are blank and stay blank; the customs value is 6.17 per cent short; the quantity is not the packing list's; and no import permit is held. Proposal: back to the broker team, errors to correct.
- `DEC-6103`: no heading, so the duty, tax and permit cannot be told, and the check names no heading. The issued bill gives 19,300 kg against 18,200 kg: the records disagree. Proposal: the records disagree.
- `DEC-6104`: the issued bill's weight exactly 2.0 per cent over, which meets the rule; the certificate of origin was out of date on the date drafted, so the duty and tax are given at 5% and at 10%. Proposal: warnings to weigh.
- `DEC-6105`: heading TH-G770, which the tariff does not hold: the rules are silent. Proposal: the rules are silent.
- `DEC-6199`: the system holds no such declaration. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up, the tariff and the countries among them.

## Where it stops for a person

The customs broker supervisor files the declaration or sends it back to the broker team, settles a disagreement between the declaration and the issued transport document, and chooses the rate where a preference is not supported. The dangerous goods officer checks the dangerous goods declaration. The agent decides nothing, judges no one and changes nothing.
