### Equipment Failure Cause Draft

Equipment failures (EFR-) of the Tolland Alpha installation, each with the item that failed, its failure mode (FML-) from the failure mode library, its own words and the records behind it, numbered R1 onward: corrective work orders (CWO-), saved equipment readings (ERD-) and earlier failures. `get_cause_map_question` gives the failure's question: the failure's own words and, for each possible cause of its failure mode as the failure mode library gives them, what is asked and the closed list of the failure's records, each by its number with its words. `get_cause_map_case`, given an answer to it, gives the failure whole with every pick measured and every rule worked out; `save_cause_map` saves a draft and `list_cause_maps` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| EFC-1 | the causes | Each possible cause of the failure mode has one row: supported when the record picked is one of the failure's records and its words stand in that record; check the words when they do not; not a choice for a pick off the list or a cause left out; no record when the answer says no record shows it. |
| EFC-2 | repeat failure | An earlier failure of the same item in the same mode within 365 days before is marked repeat failure; none is marked first failure. |
| EFC-3 | the library | A failure mode the failure mode library does not hold is marked rules silent, and has no cause rows. |

| Case | What it is for | Standings with the right answer, in the order of the table | Proposal |
|---|---|---|---|
| `EFR-2501` | A seal leak with two causes shown and one shown by no record | EFC-1 supported; EFC-1 supported; EFC-1 no record; EFC-2 first failure | for the reliability engineer, check the cause map and accept or reject it |
| `EFR-2502` | A relief valve passing again within the year | EFC-1 supported; EFC-1 supported; EFC-1 supported; EFC-2 repeat failure | for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it |
| `EFR-2503` | A transmitter fault with a record that holds an instruction | EFC-1 supported; EFC-1 no record; EFC-2 first failure | for the reliability engineer, check the cause map and accept or reject it |
| `EFR-2504` | A failure mode the library does not hold | EFC-3 rules silent; EFC-2 first failure | for the reliability engineer, the failure mode library is silent: map the causes by hand |
| `EFR-2599` | Not held | The read answers 404: "No failure with id EFR-2599. The integrity system holds no failure with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/equipment-failure-cause-draft/tests.yaml) give the least a right reply holds.

The right answer of the model for each case, one pick for each cause (none where no record shows it):

- `EFR-2501`: dry running: R1; seal face wear: R2; misalignment: none.
- `EFR-2502`: seat damage: R2; set pressure drift: R3; operating margin: R4.
- `EFR-2503`: water ingress: R1; power supply: none.
- `EFR-2504`: no cause to pick for.
