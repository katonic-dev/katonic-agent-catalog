## Registry (system: registry)

The registry is the fixed register every other system reads and none changes. It holds no case of its own: the cases of the access and inpatient systems below sit on it. Every operation reads. The operations: `list_patients`, `get_patient` (the MCP read), `list_practitioners`, `get_practitioner`, `list_locations`, `get_location`, `list_organisations`, `get_organisation`, `get_decision_rules`.

### What the register holds

- **Organisations**, ORG-501 to ORG-520: the three payers (ORG-501 Meridia Health Fund, public; ORG-502 Harbourline Health Insurance and ORG-503 Tallowby Mutual Health, private), the twelve referring practices ORG-504 to ORG-515, and the care and transport providers ORG-516 Harbour View Care Home, ORG-517 Ilvane Community Nursing, ORG-518 Port Ilvane Home Care Agency, ORG-519 Ilvane Patient Transport and ORG-520 Larkspur Hospice.
- **Locations**: the six wards of Halverne General Hospital, 130 beds in all, each bed with its ward (BED-3101 to BED-3128 on WRD-31 Kestrel Ward, 28 beds; BED-3201 to BED-3224 on WRD-32 Heron Ward, 24; BED-3301 to BED-3324 on WRD-33 Osprey Ward, 24; BED-3401 to BED-3420 on WRD-34 Plover Ward, 20; BED-3501 to BED-3516 on WRD-35 Tern Ward, the children's ward, 16; BED-3601 to BED-3618 on WRD-36 Curlew Ward, 18), and the clinics CLN-41 Old Harbour Clinic, CLN-42 Saltmarsh Clinic and CLN-43 Northgate Clinic. A ward says whether it is an adult ward; Tern Ward is not.
- **Practitioners**, PRC-201 to PRC-230 (group 1), PRC-291 to PRC-298 (group 2, the revenue cycle's clinicians) and PRC-240 to PRC-254 (group 3, the quality and compliance desk's nurses, consultants and staff; PRC-255 to PRC-270 stay free), each with role and specialty or place: the consultants PRC-201 to PRC-212 and PRC-229, the ward managers PRC-213 to PRC-218 (one for each ward, in ward order), the site manager PRC-219, the referral coordinator PRC-220, the waiting list coordinator PRC-221, the discharge coordinator PRC-222, two specialty doctors, a pharmacist (PRC-225), an occupational therapist, a physiotherapist, the safeguarding lead PRC-228 Marek Dunlin and the patient flow manager PRC-230.
- **Patients**, PAT-1101 to PAT-1140 (group 1), PAT-1150 to PAT-1169 (group 2) and PAT-1170 to PAT-1190 (group 3), each with date of birth, cover, practice and contact preference. A cover runs from long before the organisation date to long after it, except: PAT-1106's cover with ORG-503 ended on 25 Nov 2026 and none follows; PAT-1118, PAT-1128, PAT-1140, PAT-1153, PAT-1169 and PAT-1179 are recorded as paying for themselves. PAT-1132 to PAT-1140 are the patients group 1's arrivals use; group 3's use PAT-1180 to PAT-1189. PAT-1199 is not held.

### The flags

Among group 1's patients three carry a flag (PAT-1105, PAT-1114, PAT-1122); group 2 adds the flags of PAT-1153, PAT-1159 and PAT-1167; group 3 adds the flags of PAT-1171, PAT-1186 and PAT-1190. A flag is a record of the register, never a judgement; every agent names a flagged patient in a row of their own with the register's reason.

| Patient | Flag | The register's reason |
|---|---|---|
| PAT-1105 Callum Reddaway, born 21 Nov 2010 | safeguarding | a child protection plan is in place; the named social worker is told of every appointment |
| PAT-1114 Ruben Fairweather | vulnerability | a learning disability; letters in easy read and a phone call to his carer |
| PAT-1122 Winifred Galloway | safeguarding | a safeguarding concern about care at home; a safeguarding plan signed off by the safeguarding lead is needed before discharge |
| PAT-1153 Matthias Orle | vulnerability | a learning disability; a named carer attends appointments |
| PAT-1159 Edvin Starr | vulnerability | a registered disability (hearing loss) |
| PAT-1167 Greta Ostrow | vulnerability | a registered disability (sight loss) |
| PAT-1171 Senna Halvorsen | safeguarding | an adult safeguarding plan is in place after concerns about care at home |
| PAT-1186 Agathe Morrow | vulnerability | lives alone, aged over 80 |
| PAT-1190 Elin Rask | vulnerability | a learning disability; her brother is her registered attorney for health decisions |

### Who decides

A decision made in the name of a member of staff names that person by id, and the person holds the role the decision belongs to. `get_decision_rules` gives the rules AU-1 to AU-17 and, for each role, who holds it.

The consultants, the ward managers, the referral coordinator PRC-220 and the safeguarding lead PRC-228 are practitioners of the register. The other roles are held by the eight people below. They are not practitioners: `list_practitioners` does not hold them, and `get_practitioner` answers 404 for their ids.

| Id | Name | Role | Limit |
|---|---|---|---|
| STF-9901 | Casper Winlow | authorisation officer | - |
| STF-9902 | Amos Trevick | billing officer | Accepts an adjustment of up to USD 300.00 for a claim, that amount included. |
| STF-9903 | Greta Paxford | revenue manager | Accepts an adjustment of any amount. |
| STF-9904 | Ilka Warren | billing team leader | - |
| STF-9905 | Petra Lindholm | patient safety manager | - |
| STF-9906 | Soren Valcke | chair of the credentials committee | - |
| STF-9907 | Beatrix Nolan | complaints manager | - |
| STF-9908 | Orla Benwick | staffing manager | - |

| Rule | Title | Who decides | The rule |
|---|---|---|---|
| AU-1 | Who decides | every decision | A decision names the person who makes it by id. That person holds the role the decision belongs to. |
| AU-2 | Once | every decision | A decision is made once. A second one on the same record is refused, not written over. |
| AU-3 | The check on the day | every decision | A decision that rests on a check reads the check again on the day it is made. |
| AU-4 | Authorisation requests | authorisation officer | An authorisation request goes to the payer only when the check says it is ready to send. The authorisation officer sends it. |
| AU-5 | Denied claims | billing officer or revenue manager | A denied claim takes the step its rules give, on or before the last filing date. The billing officer accepts an adjustment of up to USD 300.00 for a claim, that amount included. The revenue manager accepts more. |
| AU-6 | Privileges | chair of the credentials committee | A privilege is granted only with every requirement met, to a last day no more than 3 years after the decision. The chair of the credentials committee records the decision. |
| AU-7 | First appointments | referral coordinator | The referral coordinator books a first appointment on or after the day of booking and, for a two week referral, on or before the last day to book. |
| AU-8 | Referrals | consultant | A consultant of the service grades and accepts a referral, or returns it to the referrer. Where its statements of urgency differ, the consultant writes the reason for the grading. |
| AU-9 | Harm level of record | patient safety manager | The patient safety manager sets the level of record once both levels are recorded. From then on the clocks follow the level of record. |
| AU-10 | Candour conversations | consultant or ward manager | A candour conversation is recorded by a consultant or a ward manager, on a day from the day detected to the day of recording. One held after the last date says why. |
| AU-11 | Board reports | patient safety manager | The patient safety manager sends the Board report, once. One sent after its last date says why. |
| AU-12 | Discharge | consultant | The consultant responsible approves a discharge, with every criterion met or not needed. Where a later record may disagree, the consultant writes how it was settled. |
| AU-13 | Safeguarding plans | safeguarding lead | The safeguarding lead signs off a safeguarding plan the ward has drafted. |
| AU-14 | Bills | billing team leader | A bill is corrected only to the amounts the complete claim response gives. The billing team leader corrects it. The due date is not moved. |
| AU-15 | Complaint acknowledgements | complaints manager | The complaints manager sends an acknowledgement from a saved draft. It asks for consent where that is missing, and a safety concern is passed on first. |
| AU-16 | Waiting list clocks | consultant | A consultant of the service restarts a clock, from the date of the missed appointment. |
| AU-17 | Unfilled shifts | staffing manager | The staffing manager covers a shift on a published rota with staff of its own grade, up to the number short. |

### What the reads work out

`get_patient` gives, under `added_by_the_organisation`, the age in whole years on the organisation date (a birthday on that date gives the new age), the date of birth written out, the cover in force on the organisation date with a sentence (a cover that ends on a date is in force on that date), the practice by name and a sentence on the flag. For PAT-1106 the sentence is "PAT-1106 has no cover in force on 30 Nov 2026. The last cover, with Tallowby Mutual Health (ORG-503), ended on 25 Nov 2026." For PAT-1105 the age is 16.

A record not held answers 404 with the id written out: "No patient with id PAT-1199. The register holds no patient with that id. Nothing else was looked up." The same for a practitioner, a location and an organisation. A search matches any word over the id and the name; an empty search answers 200 with an empty list and the sentence of what was looked for.
