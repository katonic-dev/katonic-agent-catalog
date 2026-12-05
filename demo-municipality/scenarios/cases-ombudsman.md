### Ombudsman response packs

The case system also holds four enquiries from the ombudsman (OEQ-8101 to OEQ-8104), each about a complaint that has been through both stages, with what the enquiry asks for and the complaint's file: its dated events (the complaint received, the acknowledgement, the stage 1 reply, the request to go to stage 2, the stage 2 reply and the work the service recorded) and its documents, numbered D1, D2 and on within the file. The complaint rules give 10 working days for a stage 1 answer (CH-1) and 20 for a stage 2 answer (CH-2), counted with the public holidays of Meridia passed over. An officer is named by role only and the resident not at all. Ombudsman Enquiry Response Pack works here.

`get_ombudsman_enquiry_pack` gives an enquiry whole in one call as the parts of the response pack, each with a sentence, a source and a standing (on file, on time, late, held, not held, records disagree): the enquiry with the date the response is due, stage 1 (CH-1) and stage 2 (CH-2) with the working days each took, one chronology part for each dated event of the file in date order, and one part for each document the enquiry asks for, held or not held. A reply dated before the request it answers is records disagree: neither date is chosen and the working days are not counted. `save_ombudsman_pack_draft` saves a draft and `list_ombudsman_pack_drafts` lists the drafts.

#### Ombudsman Enquiry Response Pack

Table heading `Draft response pack. For the complaints manager. Not sent to the ombudsman.` Columns `| # | Part of the pack | What the records show | Source | Standing |`. Proposals, the first that holds: `for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman`; `for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the pack goes`; `for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter should say so`; `for the complaints manager, the pack is ready to check before it goes to the ombudsman`.

| Case | What it is for | Right answer |
|---|---|---|
| OEQ-8101 | A whole file, both stages in time, every document held. | About CFL-7601, a Waste complaint, the response due by 22 Dec 2026. Stage 1: 8 working days, within the 10 of CH-1. Stage 2: 15 working days, within the 20 of CH-2. Six chronology rows from 1 Sep 2026 to 7 Oct 2026. Every document asked for held, the records of the collection rounds as D6. Proposal: ready to check. |
| OEQ-8102 | A document asked for and not held. | The inspector's notes of the site visit: not held on the file. The chronology records the visit on 21 Sep 2026 and that no notes of it are held. Proposal: documents not held. |
| OEQ-8103 | A reply dated before the request it answers. | Stage 2: the stage 2 reply is dated 2 Oct 2026, before the request to go to stage 2 on 7 Oct 2026: records disagree, neither date chosen, the working days not counted. Proposal: the records disagree. |
| OEQ-8104 | A stage answered late. | Stage 1: the complaint received on 1 Oct 2026, the stage 1 reply on 22 Oct 2026: 14 working days, over the 10 of CH-1. Proposal: a stage was answered late. |
| OEQ-8199 | An enquiry the system does not hold. | 404 that names OEQ-8199 and says nothing was saved. |

#### Things to know

- A pack is a draft with earlier versions kept. Nothing is sent to the ombudsman and no complaint is changed.
- The asked-for chronology is the chronology parts themselves, so its row is on file.
