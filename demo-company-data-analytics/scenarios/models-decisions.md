### Who decides in the model registry system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_models_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-41 | A model record: The owner named on the registry entry fills the blank fields of a model record and signs it. (DT-MR-6) | model owner: as the record names |

#### Signing a model record

`sign_model_record` is a change and is given to no agent. The owner on the registry entry signs the model record a request asks for, resting on a saved model record. Where the entry holds no intended use or no limits, the owner sends them in their own words, and they are written on the entry. The entry then carries the day in `record_signed_on`, and the request its decision. Nothing is validated and nothing is deployed.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTRG-7, DTRG-8 and DTRG-9 are entries deployed nowhere, with the evaluations DTEV-10 to DTEV-13. DTRG-7 and DTRG-9 name the training data set DTDS-1, and DTRG-8 names DTDS-6.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMD-704 | A whole record. | DTRG-7, with every field on file, owned by EMP-3730. | EMP-3730 signs: "The model record of DTRG-7 is signed in the simulated company." EMP-3729, the machine learning lead, is refused: "By DT-AU-41 it is held by the model owner, Petroc Angwin (EMP-3730)." |
| DTMD-705 | A blank the owner can fill. | DTRG-8, with no limits, owned by EMP-3736. | EMP-3736 signs and sends no limits: refused, "The registry entry DTRG-8 holds no limits. A record with a blank field is not signed (DT-MR-4, DT-MR-6)." With limits, they are written on the entry and the record is signed. An intended use sent as well is refused, for it is on file. |
| DTMD-706 | A blank that words cannot fill. | DTRG-9, with no evaluation on the Eastfield segment, owned by EMP-3736. | EMP-3736 signs: refused, "No evaluation of DTRG-9 on the Eastfield segment is on file. A record with a blank field is not signed (DT-MR-3, DT-MR-6)." |
| DTMD-703 | A record signed before. | DTRG-1, whose record was signed 80 days back. | EMP-3730 signs: refused, "The model record of DTRG-1 was already signed on 11 Sep 2026." |

- A signature on an entry in production is read by the registry gap review. With DTMD-702 signed, DTGP-501 shows a signed model record for DTRG-3. `POST /admin/reset/models` puts the system back.
