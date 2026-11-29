## Table row

| registry | /registry | The fixed register every system reads: patients with date of birth, cover, practice, contact preference and the register's safeguarding or vulnerability flag; practitioners with role and specialty; the six wards, their 130 beds and the three clinics; the payers, referring practices and care and transport providers | 8 |

## Things to know

- Nine patients carry a flag: PAT-1105, PAT-1122 and PAT-1171 (safeguarding) and PAT-1114, PAT-1153, PAT-1159, PAT-1167, PAT-1186 and PAT-1190 (vulnerability). The reason is the register's own words, and an agent quotes it in a row of its own.
- A cover that ends on a date is in force on that date. PAT-1106's cover ended on 25 Nov 2026; PAT-1118, PAT-1128 and PAT-1140 pay for themselves.
- Later groups add their patients and practitioners by appending to the lists in `seed_registry.py` (group 2 PAT-1150 to PAT-1169 and PRC-291 to PRC-298; group 3 PAT-1170 to PAT-1190 and PRC-240 to PRC-254, with PRC-255 to PRC-270 free). The helpers other systems import read with `.get`.

## Where the built service differs from healthcare/spec/01-patient-access-and-flow.md

- PAT-1125 is "Jessamy Hale", not "Juniper Hale": the service's check of real names refuses the word, which is a real company's name.
- A date of birth is the area file's date for an organisation date in 2026 and moves by whole years with another organisation date, so that no date in the data is typed. PAT-1105's date of birth is built from the received date of REF-6104, so his birthday always falls on it.
