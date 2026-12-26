# Note for README.md: who decides in the master data hub system

Things to know

- `get_masterdata_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- `decide_match_pair` merges a pair of master records or keeps it apart in the name of the steward, and `decide_code_list_version` takes or holds a new version of a code list in the name of its owner. Both are changes, given to no agent. No record is deleted, no table changes, and a new version is not loaded. `SCENARIOS.md` gives the cases, DTMB-304, DTRL-604 and DTRL-605.
