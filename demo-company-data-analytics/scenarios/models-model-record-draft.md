### Model record requests

The model operations system holds a registry entry for each model version (DTRG-1 to DTRG-9), the training data sets (DTDS-1 to DTDS-6), the evaluations by segment (DTEV-1 to DTEV-13), the validations and the deployments. A request is opened when a model record is wanted for a version. The cases are DTMD-701 to DTMD-703. Model Record Draft works here.

`get_model_record_request` gives the whole case in one call, with one measure for each field of the record under `added_by_the_company`. `get_model_record_rules` gives the rules; `list_registry_entries` gives the registry.

#### Model Record Draft

Table heading `Draft model record. For the model owner. Not signed.`, columns `| # | Field | What the registry holds | Source | Mark |`, one row for each field of the record. Marks: `on file`, `blank`. Proposals, the first that applies: `for the model owner, fill each blank field before signing the record`; otherwise `for the model owner, read the record and sign it`. Saved with `save_model_record` (draft); `list_model_records` lists the drafts. The agent's folder is [data-analytics/agents/model-record-draft](../data-analytics/agents/model-record-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMD-701 | Two blank fields. | DTMD-701 for DTRG-2; DTEV-4 and DTEV-5; no limits. | DT-MR-2 on file: "DTDS-2 Delivered orders with customer details: 412,000 rows from 2 Aug 2024 to 2 Aug 2026, from DTT-11 and DTT-13, owned by Wilhelmina Corrow (EMP-3350)." DT-MR-3.3 blank: "No evaluation of DTRG-2 on the trade segment is on file." DT-MR-4 blank: "The registry entry DTRG-2 holds no limits." Proposal: `for the model owner, fill each blank field before signing the record`. |
| DTMD-702 | A blank intended use. | DTMD-702 for DTRG-3; DTEV-6 and DTEV-7. | DT-MR-1 blank: "The registry entry DTRG-3 holds no intended use." Proposal: `for the model owner, fill each blank field before signing the record`. |
| DTMD-703 | Nothing blank. | DTMD-703 for DTRG-1; DTEV-1 to DTEV-3. | Every field of the record is on file. DT-MR-3.3 on file: "The mean absolute percentage error on the Eastfield segment is 10.20, over 2,100 rows (DTEV-3)." Proposal: `for the model owner, read the record and sign it`. |

- `get_model_record_request` with `DTMD-499` answers 404: "No model record request with id DTMD-499. The model operations system holds no model record request with that id. Nothing else was looked up and nothing was saved."
