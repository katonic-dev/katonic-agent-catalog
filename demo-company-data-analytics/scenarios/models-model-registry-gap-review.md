### Model registry gap reviews

The model operations system holds a registry entry for each model version (DTRG-1 to DTRG-6), the validations (DTVA-1 to DTVA-4) and the deployments (DTDP-1 to DTDP-7) to production, a pilot and staging. A review is opened for one environment. The cases are DTGP-501 to DTGP-503. Model Registry Gap Review works here.

`get_registry_gap_review` gives the whole case in one call, with one measure for each deployed registry entry under `added_by_the_company`. `get_registry_gap_rules` gives the rules; `list_model_deployments` gives the deployments.

#### Model Registry Gap Review

Table heading `Draft registry gap list. For the machine learning lead. Not decided.`, columns `| # | Registry entry | Gaps and what is on file | Source | Mark |`, one row for each deployed registry entry. Marks: `complete`, `gaps`. Proposals, the first that applies: `for the machine learning lead, decide what is done about each entry with gaps`; otherwise `for the machine learning lead, note the review: no entry has a gap`. Saved with `save_registry_gap_list` (draft); `list_registry_gap_lists` lists the drafts. The agent's folder is [data-analytics/agents/model-registry-gap-review](../data-analytics/agents/model-registry-gap-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTGP-501 | Gaps in production. | DTGP-501; DTRG-1 to DTRG-4 deployed by DTDP-1 to DTDP-4. | DTRG-1 complete: "In production since 7 Sep 2026 (DTDP-1). No gap. On file: owned by Petroc Angwin (EMP-3730); validated by Gweniver Hendra (EMP-3729) on 6 Sep 2026 (DTVA-1); model record signed on 11 Sep 2026." DTRG-2 gaps: "In production since 17 Aug 2026 (DTDP-2). Gaps: no signed model record (DT-RG-3). On file: owned by Morvoren Keverne (EMP-3736); validated by Gweniver Hendra (EMP-3729) on 12 Aug 2026 (DTVA-2)." DTRG-3 gaps: "In production since 6 Oct 2026 (DTDP-3). Gaps: no validation on file, which production needs (DT-RG-2); no signed model record (DT-RG-3). On file: owned by Petroc Angwin (EMP-3730)." DTRG-4 gaps: "In production since 21 Sep 2026 (DTDP-4). Gaps: no owner (DT-RG-1). On file: validated by Gweniver Hendra (EMP-3729) on 19 Sep 2026 (DTVA-3); model record signed on 21 Sep 2026." Proposal: `for the machine learning lead, decide what is done about each entry with gaps`. |
| DTGP-502 | Nothing missing. | DTGP-502; DTDP-5 and DTDP-6. | No deployed entry has a gap. Proposal: `for the machine learning lead, note the review: no entry has a gap`. |
| DTGP-503 | No validation in staging. | DTGP-503; DTRG-6 deployed by DTDP-7. | No deployed entry has a gap. DTRG-6 complete: "In staging since 18 Nov 2026 (DTDP-7). No gap. On file: owned by Petroc Angwin (EMP-3730); not validated, which staging does not need; model record signed on 10 Nov 2026." Proposal: `for the machine learning lead, note the review: no entry has a gap`. |

- `get_registry_gap_review` with `DTGP-499` answers 404: "No registry gap review with id DTGP-499. The model operations system holds no registry gap review with that id. Nothing else was looked up and nothing was saved."
