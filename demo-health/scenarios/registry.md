## Registry (system: registry)

The registry is the fixed register every other system reads and none changes. It holds no case of its own: the cases of the access and inpatient systems below sit on it. Every operation reads. Eight operations: `list_patients`, `get_patient` (the MCP read), `list_practitioners`, `get_practitioner`, `list_locations`, `get_location`, `list_organisations`, `get_organisation`.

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

### What the reads work out

`get_patient` gives, under `added_by_the_organisation`, the age in whole years on the organisation date (a birthday on that date gives the new age), the date of birth written out, the cover in force on the organisation date with a sentence (a cover that ends on a date is in force on that date), the practice by name and a sentence on the flag. For PAT-1106 the sentence is "PAT-1106 has no cover in force on 30 Nov 2026. The last cover, with Tallowby Mutual Health (ORG-503), ended on 25 Nov 2026." For PAT-1105 the age is 16.

A record not held answers 404 with the id written out: "No patient with id PAT-1199. The register holds no patient with that id. Nothing else was looked up." The same for a practitioner, a location and an organisation. A search matches any word over the id and the name; an empty search answers 200 with an empty list and the sentence of what was looked for.
