### Joiner requests

A joiner request is what IT holds once HR's notice of a starter arrives: the starter, the hiring manager, any extras the hiring manager asked for, the account if one is made, the stock devices set aside, and any earlier account of the same person. The cases are JNR-6101 to JNR-6106, for the six people of the register who start after the company date. The accounts made so far, USR-3131, USR-3132 and USR-3135, and CNA-412, the earlier contractor account of Gawen Trebilcock, are in the directory beside the others. A request that arrives is HR's revised notice for one of these starters: it has no device set aside on it, and a device set aside on the starter's first request is theirs to issue. Joiner Access and Device Pack works here.

`get_joiner_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_joiner_rules` gives the rules and the most working days before the start date an account may be made.

#### The joiner rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-JN-1 | The account's timing: The starter's account is made no earlier than 5 working days before the start date, and stays disabled until the start date. (ITP-7) | An account made exactly 5 working days before the start date keeps to it. |
| IT-JN-2 | The role profile's groups: The starter receives the groups of the role profile of their department, and no other group without an access request. (ITP-7, ITP-6) | None. |
| IT-JN-3 | The role profile's software: The starter receives the software of the role profile, from seats free, and no other software without an access request. (ITP-7, ITP-14) | None. |
| IT-JN-4 | The role profile's devices: The starter receives a device of each model the role profile names, from stock not set aside for anyone else. (ITP-7) | None. |
| IT-JN-5 | An earlier account: A person who rejoins does not get an earlier account back until the IT manager has checked what it still holds. (ITP-7) | None. |

#### Joiner Access and Device Pack

Table heading `Draft joiner pack. For the identity administrator and the IT asset manager. Not issued.`, columns `| # | Rule | What the request shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the identity administrator, put right what is not met before the start date`; `for the identity administrator, complete what is missing before the start date`; otherwise `for the identity administrator, every rule met`. Saved with `save_joiner_pack` (draft); `list_joiner_packs` lists the drafts. The agent's folder is [it/agents/joiner-access-and-device-pack](../it/agents/joiner-access-and-device-pack/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| JNR-6101 | Every rule met. | Aldous Pengelly (EMP-3132), warehouse operative, account USR-3132 made 2 working days before the start date and disabled, DVC-9009 set aside. | Every rule that applies is met. Proposal: `for the identity administrator, every rule met`. |
| JNR-6102 | An account enabled early. | Ottoline Rouse (EMP-3135), IT support analyst, account USR-3135 made 3 working days before the start date and enabled, DVC-9004 set aside. | IT-JN-1 not met: "USR-3135 is enabled, and the start date, 3 Dec 2026, has not come: the account stays disabled until then." Proposal: `for the identity administrator, put right what is not met before the start date`. |
| JNR-6103 | Exactly on the limit of 5 working days. | Kenver Doust (EMP-3131), field technician, account USR-3131 made exactly 5 working days before the start date, disabled; DVC-9005 and DVC-9007 set aside. | Every rule that applies is met. IT-JN-1 met: "USR-3131 was made on 30 Nov 2026, 5 working days before the start date, 7 Dec 2026, exactly the 5 working days, which keeps to it, and is disabled." Proposal: `for the identity administrator, every rule met`. |
| JNR-6104 | Extras beyond the role profile. | Caradoc Venning (EMP-3134), account manager, no account yet; Saskia Brandreth (EMP-3039) asked for GRP-49 and SWP-2 with no access request. | IT-JN-2 not met: "The hiring manager, Saskia Brandreth (EMP-3039), asked for GRP-49 File share: Finance as well, which RLP-20 Sales office does not give, and no access request is on JNR-6104." IT-JN-3 not met: "The hiring manager, Saskia Brandreth (EMP-3039), asked for SWP-2 PDF editor as well, which RLP-20 Sales office does not give, and no access request is on JNR-6104." Proposal: `for the identity administrator, put right what is not met before the start date`. |
| JNR-6105 | No device free in stock. | Briony Clemow (EMP-3133), quality inspector, role profile RLP-16 with MDL-2; the only MDL-2 in stock, DVC-9004, is set aside for JNR-6102. | IT-JN-4 missing: "No Engineering laptop, 16-inch (MDL-2) is free in stock: DVC-9004, set aside for JNR-6102." Proposal: `for the identity administrator, complete what is missing before the start date`. |
| JNR-6106 | An earlier contractor account. | Gawen Trebilcock (EMP-3136), driver, no account yet, DVC-9006 set aside; CNA-412, the contractor account held before, disabled since it ended. | IT-JN-5 rules silent: "The directory holds CNA-412 Gawen Trebilcock (contractor), a contractor account of the same person, disabled since 31 Dec 2024. The rules speak of a person who rejoins, and say nothing of a former contractor who starts as an employee." To settle first: IT-JN-5. Proposal: `for the IT manager, the rules do not cover it`. |

- `get_joiner_request_review` with `JNR-6199` answers 404: "No joiner request with id JNR-6199. The identity system holds no joiner request with that id. Nothing else was looked up and nothing was saved."
