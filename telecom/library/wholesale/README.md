# Wholesale documents (simulated)

Larkstone Telecom's standard terms for its three kinds of agreement with a partner operator, the checklist every review of an agreement covers, and four documents of the partners: three agreements sent for review and one settlement statement. Larkstone Telecom and every partner operator are simulated. Nothing here describes a real operator, a real agreement, a real rate or a real country.

| Document | Where it goes | Files |
|---|---|---|
| STD-1 Standard roaming terms | knowledge source | [Markdown](std-1-roaming-standard-terms.md), [PDF](std-1-roaming-standard-terms.pdf) |
| STD-2 Standard interconnect terms | knowledge source | [Markdown](std-2-interconnect-standard-terms.md), [PDF](std-2-interconnect-standard-terms.pdf) |
| STD-3 Standard wholesale access terms | knowledge source | [Markdown](std-3-wholesale-access-standard-terms.md), [PDF](std-3-wholesale-access-standard-terms.pdf) |
| The review checklist | knowledge source | [Markdown](review-checklist.md), [PDF](review-checklist.pdf) |
| AGR-5301 Roaming agreement between Larkstone Telecom and Tessaly Mobile | uploaded in a conversation | [Markdown](agr-5301-tessaly-mobile-agreement.md), [PDF](agr-5301-tessaly-mobile-agreement.pdf) |
| AGR-5302 Interconnect agreement between Larkstone Telecom and Corran Networks | uploaded in a conversation | [Markdown](agr-5302-corran-networks-agreement.md), [PDF](agr-5302-corran-networks-agreement.pdf) |
| AGR-5303 Wholesale access agreement between Larkstone Telecom and Vale and Hythe Fibre | uploaded in a conversation | [Markdown](agr-5303-vale-and-hythe-fibre-agreement.md), [PDF](agr-5303-vale-and-hythe-fibre-agreement.pdf) |
| STM-5401 Settlement statement of Halden Telecom, October 2026 | uploaded in a conversation | [Markdown](stm-5401-halden-telecom-settlement-statement.md), [PDF](stm-5401-halden-telecom-settlement-statement.pdf) |

## Why they are here

The simulated operator serves each of these texts as numbered records through its wholesale system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. Wholesale Agreement Review answers from the standard terms and the checklist: put the four documents marked "knowledge source" in a knowledge source to try it with documents. The agreements and the statement are the partners' documents, which a person uploads in a conversation, as the agents' tests with documents do.

Three things in the texts are kept on purpose. STD-1, the roaming terms, has no clause on a party that comes under new ownership. AGR-5301 refers in clause 11 to a Schedule C that is not part of it. And clause 5 of AGR-5303 and paragraph 4 of its Schedule 1 give two payment periods. A document holds the words of the record and no figure the system works out: the measure of a statement against the operator's own records is the wholesale system's, and is in no document.

The files are written from the operator's own data by [`demo-operator/tools/make_wholesale_documents.py`](../../../demo-operator/tools/make_wholesale_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
