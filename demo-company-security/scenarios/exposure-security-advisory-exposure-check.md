### Published advisories and the asset inventory

A software maker publishes an advisory as text, and the exposure register holds it as received. The asset inventory, SEAS-1 to SEAS-16, gives each asset's product and version. An asset is exposed when it runs the affected product in a version below the version that fixes the weakness; an asset at exactly the fixed version is not. The cases are SEAD-9601 to SEAD-9604. Security Advisory Exposure Check works here: a model reads the advisory, and the system compares the versions and lists the matching assets.

`get_advisory_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_advisory_question` gives the advisory's text and the three closed lists; `get_advisory_review` takes the model's answer as JSON text and measures it. `get_advisory_rules` gives the rules and the products of the inventory. The right answers below are the picks a right model gives; a pick whose words are not in the advisory is check the words, and a pick off its list or missing is not a choice.

#### The advisory rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-AD-1 | Product affected: The one product of the asset inventory the advisory is about, or that the company runs none of the products it names. | None. |
| SE-AD-2 | Fixed version: The version the advisory says fixes the weakness, from the versions its text names, or none stated. | None. |
| SE-AD-3 | Exploitation: Whether the advisory says attacks using the weakness have been seen. | None. |
| SE-AD-4 | Matching assets: Every asset that runs the product in a version below the fixed version, with its owner. With no fixed version stated, every asset that runs the product, with its version to check. | An asset at exactly the fixed version is not exposed; only a version below it is. |

#### Security Advisory Exposure Check

Table heading `Advisory exposure note. For the vulnerability management lead. A draft.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `not a choice`, `check the words`, `exposed`, `version to check`, `not worked out`, `exploited`, `none stated`, `not run`, `not exposed`, `not known`, `stated`. Proposals, the first that applies: `for the vulnerability management lead, a pick is missing or not on its list: check the advisory by hand`; `for the vulnerability management lead, check the words a pick rests on against the advisory, then act on the note`; `for the vulnerability management lead, raise the fix for the matching assets with their owners`; `for the vulnerability management lead, check the listed assets against the advisory by hand`; otherwise `for the vulnerability management lead, record that no asset is exposed, or change the note`. Saved with `save_advisory_exposure_note` (draft); `list_advisory_exposure_notes` lists the drafts. The agent's folder is [security/agents/security-advisory-exposure-check](../security/agents/security-advisory-exposure-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEAD-9601 | One asset below the fixed version, one exactly at it. | SEAS-2 runs Tessaly web server 2.8.4; SEAS-11 runs 2.9.0. | SE-AD-3 exploited: "The advisory says attacks have been seen. It reads: "Attacks using this weakness have been seen"." SE-AD-4 exposed: "1 asset of the 2 that run Tessaly web server is below version 2.9.0: SEAS-2 Customer order portal, version 2.8.4, critical, reachable from the internet, owner Saskia Brandreth (EMP-3039). At or above 2.9.0: SEAS-11 (2.9.0)." To settle first: SE-AD-4. Proposal: `for the vulnerability management lead, raise the fix for the matching assets with their owners`. |
| SEAD-9602 | A product the company runs above the fixed version. | SEAS-10 runs Dunmere backup 8.2. | No asset of the inventory runs the affected product below the fixed version. SE-AD-4 not exposed: "No asset that runs Dunmere backup is below version 8.1.3. At or above 8.1.3: SEAS-10 (8.2)." Proposal: `for the vulnerability management lead, record that no asset is exposed, or change the note`. |
| SEAD-9603 | A product the company does not run. | No asset of the inventory runs Halvard workflow engine. | No asset of the inventory runs the affected product below the fixed version. SE-AD-1 not run: "The advisory is about none of the 14 products of the asset inventory, by the answer given." Proposal: `for the vulnerability management lead, record that no asset is exposed, or change the note`. |
| SEAD-9604 | No fixed version to compare with. | SEAS-12 and SEAS-16 run Corvane desktop. | SE-AD-4 version to check: "2 assets run Corvane desktop, and no fixed version is stated to compare with: SEAS-12 Test laboratory workstation, version 23.4, low, not reachable from the internet, owner Sorrel Haverly (EMP-3028); SEAS-16 Sales laptop pool, version 23.2, medium, not reachable from the internet, owner Saskia Brandreth (EMP-3039)." To settle first: SE-AD-4. Proposal: `for the vulnerability management lead, check the listed assets against the advisory by hand`. |

- `get_advisory_review` with `SEAD-9599` answers 404: "No advisory with id SEAD-9599. The exposure register holds no advisory with that id. Nothing else was looked up and nothing was saved."
