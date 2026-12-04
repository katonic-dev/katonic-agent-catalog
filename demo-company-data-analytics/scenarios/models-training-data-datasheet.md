### Training data datasheet requests

The model operations system holds the training data sets (DTDS-1 to DTDS-4) used by the registry entries, and the data catalogue holds which columns are personal. A request is opened when a datasheet is wanted for a set. The cases are DTDH-601 to DTDH-603. Training Data Datasheet works here.

`get_datasheet_request` gives the whole case in one call, with one measure for each field of the datasheet under `added_by_the_company`. `get_datasheet_rules` gives the rules; `list_training_data_sets` gives the training data sets.

#### Training Data Datasheet

Table heading `Draft training data datasheet. For the data set owner. Not published.`, columns `| # | Field | What the records hold | Source | Mark |`, one row for each field of the datasheet. Marks: `on file`, `blank`, `personal data`, `no personal data`. Proposals, the first that applies: `for the data set owner, fill each blank field before the datasheet is published`; `for the data set owner, confirm with the privacy steward that the permitted uses cover the personal data`; otherwise `for the data set owner, read the datasheet and publish it`. Saved with `save_datasheet` (draft); `list_datasheets` lists the drafts. The agent's folder is [data-analytics/agents/training-data-datasheet](../data-analytics/agents/training-data-datasheet/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTDH-601 | Blanks and personal data. | DTDH-601 for DTDS-2; Email held as personal in DTT-13. | DT-DH-1 blank: "The training data set DTDS-2 holds no permitted uses." DT-DH-4 blank: "The training data set DTDS-2 holds no known gaps, not even none known." DT-DH-5 personal data: "The classification register holds Email of DTT-13 as personal." Proposal: `for the data set owner, fill each blank field before the datasheet is published`. |
| DTDH-602 | A blank collection. | DTDH-602 for DTDS-3. | DT-DH-3 blank: "The training data set DTDS-3 holds no word on how the data was collected." DT-DH-5 no personal data: "The classification register holds no column of the set as personal." Proposal: `for the data set owner, fill each blank field before the datasheet is published`. |
| DTDH-603 | Nothing blank. | DTDH-603 for DTDS-4. | Every field of the datasheet is on file and the set holds no personal data. DT-DH-4 on file: "None known." Proposal: `for the data set owner, read the datasheet and publish it`. |

- `get_datasheet_request` with `DTDH-499` answers 404: "No datasheet request with id DTDH-499. The model operations system holds no datasheet request with that id. Nothing else was looked up and nothing was saved."
