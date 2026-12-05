# Catalogue documents (simulated)

The published terms, the plans with their add-ons, and the roaming zones and rates of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real plan, a real price or a real country.

| Document | Files |
|---|---|
| The published terms | [Markdown](published-terms.md), [PDF](published-terms.pdf) |
| Plans and add-ons | [Markdown](plans-and-add-ons.md), [PDF](plans-and-add-ons.pdf) |
| Roaming zones and rates | [Markdown](roaming-zones-and-rates.md), [PDF](roaming-zones-and-rates.pdf) |

## Why they are here

The simulated operator serves each of these texts as numbered records through its catalogue system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. These files are the same texts as documents, for trying an agent with the terms, and then the catalogue too, in a knowledge source.

Three things in the texts are kept on purpose. The plan Mobile Classic is withdrawn and is listed as withdrawn. The record of Home Fibre 1000 gives a minimum term that differs from the clause on minimum terms, and neither is corrected. And the texts say nothing about some ordinary matters, so that "the documents do not say" has real cases. A cost is not in any document: the catalogue system works a roaming cost out.

The files are written from the operator's own data by [`demo-operator/tools/make_catalogue_documents.py`](../../../demo-operator/tools/make_catalogue_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
