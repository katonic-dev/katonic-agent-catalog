### Interest checks of agendas

The council system also holds the register of members' interests (MIR-4801 to MIR-4814) and the agendas of four meetings to come (AGD-4701 to AGD-4704). A register entry keeps the member, the kind of interest, what it is in (a business or a premises of the registry by its id, or a district for a member's home, kept without the address) and the day it was registered. An agenda keeps the committee, the meeting date, the members who sit on it and its items, each with the businesses, premises and districts it concerns. Councillor Interest Agenda Check works here.

`get_agenda_interest_check` gives an agenda whole in one call, read against the register entries of the members who sit on the committee, as parts each with a sentence, a source and a standing (on file, none found, possible interest, in the area, not on the register): the meeting with its members; for each item, each entry that names a business or a premises the item concerns (possible interest) or a district it covers (in the area), or the item with none found; then each member with no register entry. Every entry's sentence ends "No finding is made." `save_agenda_interest_check` saves a draft and `list_agenda_interest_checks` lists the drafts.

#### Councillor Interest Agenda Check

Table heading `Draft interest check. For the monitoring officer. No finding is made about any member.` Columns `| # | Meeting, item or member | What the records show | Source | Standing |`. Proposals, the first that holds: `for the monitoring officer, members sit on the committee with no register entry: obtain them before the meeting`; `for the monitoring officer, possible interests are listed: check each with the member before the meeting`; `for the monitoring officer, interests in the area are listed: check whether any is close enough to matter`; `for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting`.

| Case | What it is for | Right answer |
|---|---|---|
| AGD-4701 | Nothing found. | The Transport Committee on 18 Dec 2026, six members. Item 1, Cleaning of the bus shelters, and item 2, Taxi licence fees for the coming year: none found. Proposal: nothing to raise. |
| AGD-4702 | Possible interests. | Item 1, Grant to the Ferry Row youth club: Councillor Osric Blume, a trustee of BUS-2168 Ferry Row Youth Club (MIR-4803). Item 2, Lease of 14 Quay Street as a youth drop-in: Councillor Bram Hollis, land owned, PRM-1104 14 Quay Street (MIR-4810). Item 3: none found. Proposal: possible interests. |
| AGD-4703 | An interest in the area. | Item 1, Kiln Quarter conservation area appraisal: Councillor Hana Marsh, home in Kiln Quarter, the district the item covers (MIR-4805). Proposal: interests in the area. |
| AGD-4704 | A member not on the register. | Councillor Wren Tallis sits on the Finance and Resources Committee and has no entry in the register. Both items: none found. Proposal: members not on the register. |
| AGD-4799 | An agenda the system does not hold. | 404 that names AGD-4799 and says nothing was saved. |

#### Things to know

- A check is a draft with earlier versions kept. No finding is made about any member, and neither the register nor the agenda changes.
- Only the register entries of members who sit on the committee are read: Councillor Petra Vane's employment with BUS-2108 is on the register and touches no item of AGD-4701.
