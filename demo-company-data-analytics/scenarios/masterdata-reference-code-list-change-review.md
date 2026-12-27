### Reference code list reviews

The master data hub holds three external code lists (DTCL-1 to DTCL-3), each with its version in use and a new version, the internal code list (DTIC-1 to DTIC-13) that maps the company's codes to them, and where each internal code is held (DTCU-1 to DTCU-7). A review is opened when a new version arrives. The cases are DTRL-601 to DTRL-603. Reference Code List Change Review works here.

`get_code_list_review` gives the whole case in one call, with one measure for each changed code under `added_by_the_company`. `get_code_list_rules` gives the rules; `list_code_lists` gives the code lists.

#### Reference Code List Change Review

Table heading `Draft code list change list. For the reference data owner. Not decided.`, columns `| # | Code | What changes and who uses it | Source | Mark |`, one row for each changed code. Marks: `added`, `renamed`, `retired`, `retired in use`. Proposals, the first that applies: `for the reference data owner, decide what each retired code still in use becomes before the new version is taken`; otherwise `for the reference data owner, take or hold the new version from the changes listed`. Saved with `save_code_change_list` (draft); `list_code_change_lists` lists the drafts. The agent's folder is [data-analytics/agents/reference-code-list-change-review](../data-analytics/agents/reference-code-list-change-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRL-601 | A retired code in use. | DTRL-601 for DTCL-1, v3 to v4; DTCU-1 to DTCU-3 and DTCU-7. | NA retired in use: "NA No access is in v3 and not in v4. The internal code "no access" maps to it: 212 rows of DTT-19 Outcome hold "no access". Tables that use it: DTT-19 and DTT-20; dashboards: DTB-3 and DTB-6." PO renamed: "PO is "Parts ordered" in v3 and "Awaiting parts" in v4. The internal code "parts ordered" maps to it: 640 rows of DTT-19 Outcome hold "parts ordered". Tables that use it: DTT-19 and DTT-20; dashboards: DTB-3 and DTB-6." CA added: "CA Cancelled by customer is new in v4. No internal code maps to it." Proposal: `for the reference data owner, decide what each retired code still in use becomes before the new version is taken`. |
| DTRL-602 | Only an addition. | DTRL-602 for DTCL-2, v1 to v2. | No retired code is still in use. PB added: "PB Public body is new in v2. No internal code maps to it." Proposal: `for the reference data owner, take or hold the new version from the changes listed`. |
| DTRL-603 | A retired code not in use. | DTRL-603 for DTCL-3, v5 to v6; DTCU-6. | No retired code is still in use. SU retired: "SU Suspense is in v5 and not in v6. The internal code "suspense" maps to it, and no table holds it." EX renamed: "EX is "Expense" in v5 and "Operating expense" in v6. The internal code "expense" maps to it: 48,210 rows of DTT-15 AccountCode hold "expense". Tables that use it: DTT-15 and DTT-16; dashboards: DTB-4." Proposal: `for the reference data owner, take or hold the new version from the changes listed`. |

- `get_code_list_review` with `DTRL-499` answers 404: "No code list review with id DTRL-499. The master data hub holds no code list review with that id. Nothing else was looked up and nothing was saved."
