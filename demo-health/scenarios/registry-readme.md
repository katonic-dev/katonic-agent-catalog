## Table row

| registry | /registry | The fixed register every system reads: patients with date of birth, cover, practice, contact preference and the register's safeguarding or vulnerability flag; practitioners with role and specialty; the six wards, their 130 beds and the three clinics; the payers, referring practices and care and transport providers | 8 |

## Things to know

- Nine patients carry a flag: PAT-1105, PAT-1122 and PAT-1171 (safeguarding) and PAT-1114, PAT-1153, PAT-1159, PAT-1167, PAT-1186 and PAT-1190 (vulnerability). The reason is the register's own words, and an agent quotes it in a row of its own.
- A cover that ends on a date is in force on that date. PAT-1106's cover ended on 25 Nov 2026; PAT-1118, PAT-1128 and PAT-1140 pay for themselves.
- Later groups add their patients and practitioners by appending to the lists in `seed_registry.py` (group 2 PAT-1150 to PAT-1169 and PRC-291 to PRC-298; group 3 PAT-1170 to PAT-1190 and PRC-240 to PRC-254, with PRC-255 to PRC-270 free). The helpers other systems import read with `.get`.
