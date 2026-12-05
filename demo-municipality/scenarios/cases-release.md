### Redaction proposals

The case system also holds the text of each record an information officer has marked for release on four of the open information requests, FOI-6301, FOI-6304, FOI-6305 and FOI-6306, with the notes the authority holds on parts of a record (a commercial note under EX-2, a safety note under EX-8). The exemptions a part of a record may be redacted under are EX-1 personal information, EX-2 commercial confidence and EX-8 health and safety; EX-2 is qualified. Disclosure Redaction Proposal works here; Information Request Review decides the request as a whole from the records' details.

`get_release_texts` gives the request with its text and requester, each record marked for release with its title, its text as held and its notes, the three exemptions with their words, and every resident and member of staff of the registry named in the texts, each with the records that name them, whether EX-1 protects them and the system's sentence on why: a member of staff named in their role, the requester and a person who has died are not protected; a living resident who is not the requester, with no consent or authority to act recorded, is. The system reads no passage. `save_redaction_proposal` saves a draft, one row for each passage marked (standing `to redact`) and one for each record with nothing marked (standing `nothing to redact`), and `list_redaction_proposals` lists the drafts.

#### Disclosure Redaction Proposal

Table heading `Draft redaction proposal. For the information officer. Nothing is redacted or released.` Columns `| # | Record | Passage to redact | Exemption | Standing |`. A row for a passage reads `Redact "<passage>" in: "<the whole sentence>" EX-n, <title>: <the ground>`, the ground being the note's sentence or the system's sentence on the person. Proposals, the first that holds: `for the information officer, passages are marked under a qualified exemption: a public interest test is needed before release`; `for the information officer, passages are marked for redaction: check each before release`; `for the information officer, nothing is marked: the records can be released as they are`.

| Case | What it is for | Right answer |
|---|---|---|
| FOI-6301 | Rates in a bid under evaluation; a supplier's contact's mobile number; staff in their role. | DOC-6401: "mobile 0712 555 018" under EX-1, in "The site contact named on the invoices is Desmond Hale, site manager, mobile 0712 555 018." The total paid and STF-421 Hugo Fairweather of the finance team, named in that role, are not marked. DOC-6402: "USD 14.20 per sq m", "USD 31.50 per sq m" and "USD 62.00 per m" under EX-2, on the note "The same rates are in BID-9201 of TND-9101, under evaluation." Proposal: a public interest test is needed before release. |
| FOI-6304 | A contact's home address among organisations and panel members in their role. | DOC-6440: "Jory Pask, asked for letters at a home address, 26 Beacon Road, Northgate" under EX-1; RES-3170 Jory Pask is a living resident, not the requester, with no consent recorded. STF-411 Bastian Reede, STF-410 Imogen Sallow and STF-413 Corvin Ashby, named in their role on the panel, the organisations and the grants are not marked. Proposal: passages are marked for redaction. |
| FOI-6305 | Nothing to redact. | DOC-6451 names Ravi Penhallow, food inspector, in that role: nothing marked, standing `nothing to redact`. Proposal: nothing is marked, the records can be released as they are. |
| FOI-6306 | A person who has died, the requester, a living neighbour and a code that opens a house. | DOC-6460: "The key safe at the side gate opens with the code 4410" under EX-8, on the safety note. DOC-6461: "Hester Quayle" under EX-1; RES-3172 is a living resident, not the requester. RES-3174 Aurel Danning, who died on 14 Aug 2025, is not marked under EX-1, nor the address. Proposal: passages are marked for redaction. |
| FOI-6399 | A request the system does not hold. | 404 that names FOI-6399 and says nothing was saved. |

#### Things to know

- A proposal is a draft with earlier versions kept. The request and its records never change.
- A passage marked under EX-2 or EX-8 rests on a note of its record under that exemption; no note, no passage.
- The texts name more than the details Information Request Review reads: the review gives each record's details as the search recorded them, and the text holds what a reader finds in it, such as a contact's home address or a neighbour's name. The review's mark for a record and this proposal's passages are read side by side by the information officer.
- A request with no record marked for release (FOI-6302, FOI-6303) answers 404, as a request the system does not hold.
