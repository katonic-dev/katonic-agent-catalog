## Table row

| registry | /registry | The fixed register every system reads: 76 parties (PTY-1101 to PTY-1140 from group 1, PTY-1150 to PTY-1169 from group 2, PTY-1170 to PTY-1185 from group 3), the simulated countries QO, QV and QW, with their kind (shipping lines, a vessel operator, customers, customs brokers, road and rail carriers), 20 vessels with length overall and maximum draught, the six berths with their limits, the ten yard blocks, the bonded warehouse, nine depots and the simulated location codes, 21 drivers (DRV-601 to DRV-620 and DRV-640) and 20 vehicles, the 17 members of staff who decide (STF-901 to STF-917) with their roles, and a container number check | 13 |

## Things to know

- The register is fixed: no operation writes. Later groups add their parties, countries, drivers and vehicles by appending to the lists in `seed_registry.py`; the helpers other systems import (`party_of`, `vessel_of`, `location_of`, `driver_of`, `vehicle_of`, `name_of`, `named`) read with `.get`.
- The members of staff and the decision rules DA-1 to DA-14 are in `seed_authority.py`. The checks a change made in a person's name shares (the person and the role, the limit of the role, a decision made once, the saved draft it rests on, the entry kept on the record) are in `systems/decisions.py`.
- `check_digit` and `read_container_number` in `seed_registry.py` work out a container number's check digit the standard way; `check_container_number` gives the same through the service.
- The terminal holds 10 quay cranes; only the ten yard blocks listed are held of BLK-A1 to BLK-F9; the location codes use QM, a code kept for user assignment.
