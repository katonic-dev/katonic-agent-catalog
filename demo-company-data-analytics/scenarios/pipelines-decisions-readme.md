# Note for README.md: who decides in the pipelines and data quality system

Things to know

- `get_pipelines_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Four operations of this system are changes, made in the name of a member of staff and given to no agent: `decide_schema_change`, `send_change_notice`, `decide_check_proposal` and `close_quality_incident`. An approval opens a notice from DTCN-791, and a check switched on is a monitor from DTN-91. No pipeline runs, no table is altered and no message leaves.
- The changes are tried on the records DTS-608 to DTS-613, DTCN-704 to DTCN-706, DTQ-505, DTQ-506, DTI-406 and DTI-407, which no agent's case uses. A decision on another record changes what an agent reads: `POST /admin/reset/pipelines` gives the start back.
