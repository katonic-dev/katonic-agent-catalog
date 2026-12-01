## Table row

| registry | /registry | The fixed city register: 25 premises with district, zone, heritage flag, adjoining premises and heritage consents; 23 businesses with owner, beneficial owners and history; 30 residents with the registry's vulnerability flag and its reason; six staff; money owed to the authority with the days past due worked out | 9 |

## Things to know

- The register is fixed and every other system reads it; no operation changes it. Every registry operation reads.
- Money owed comes with its standing on the authority date (paid; unpaid, not past due; unpaid past due) and the days past its due date. A debt due on the authority date is not past its due date.
- The vulnerability flag and its reason are records of the registry, never a judgement.
- A later part adds records by adding to the list its kind's function returns in `seed_registry.py` (`premises_records`, `resident_records`, `business_records`, `interest_declaration_records`, ...).
