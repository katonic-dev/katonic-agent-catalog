## Table row

| registry | /registry | The fixed city register: 25 premises with district, zone, heritage flag, adjoining premises and heritage consents; 23 businesses with owner, beneficial owners and history; 30 residents with the registry's vulnerability flag and its reason; six staff; money owed to the authority with the days past due worked out | 9 |

## Things to know

- The register is fixed and every other system reads it; no operation changes it. Every registry operation reads.
- Money owed comes with its standing on the authority date (paid; unpaid, not past due; unpaid past due) and the days past its due date. A debt due on the authority date is not past its due date.
- The vulnerability flag and its reason are records of the registry, never a judgement.
- A later part adds records by adding to the list its kind's function returns in `seed_registry.py` (`premises_records`, `resident_records`, `business_records`, `interest_declaration_records`, ...).

## Where the built service differs from government/spec/01-permits-and-licensing.md

- Plain records added so that no case stands alone: premises PRM-1144 to PRM-1149, businesses BUS-2144 to BUS-2146, residents RES-3144 to RES-3149 (RES-3148 Quentin Hale carries the flag "lives alone, aged over 80"), and OWE-1512 (BUS-2125, paid). Corrected sentence: "**Premises added.** ... PRM-1144 to PRM-1149 (plain shops and houses in Kiln Quarter, Ferry Row, Saltmarsh and Northgate)."
- The owners of BUS-2135 to BUS-2143 have names: RES-3135 Mabry Fenn, RES-3136 Ottilie Shand, RES-3137 Garrick Lowe, RES-3138 Perrin Asquith, RES-3139 Sabine Coyle, RES-3142 Elspeth Varga, RES-3143 Tobin Rhys.
- Each premises names its adjoining premises (BR-9 reads them), and PRM-1104 holds heritage consent HC-1104-A for restaurant use, issued 3 Aug 2026 (day 119), on the premises record.
- OWE-1501 is paid on day 112, which is before its due date on day 108: "OWE-1501 BUS-2101, fine, USD 150, due 14 Aug 2026, paid on 10 Aug 2026."
