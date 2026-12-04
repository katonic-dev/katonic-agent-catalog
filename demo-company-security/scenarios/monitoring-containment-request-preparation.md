### Containment requests

An analyst who wants a host taken off the network or an account disabled records a containment ask on the case. The containment rules SE-CT-1 to SE-CT-4 say what a request holds before it goes to an approver, and the register of containment targets, SECG-1 to SECG-5, gives each target's criticality and owner. The cases are SECQ-9801 to SECQ-9803. Containment Request Preparation works here.

`get_containment_ask_request` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_containment_rules` gives the containment rules, the targets and the pieces of evidence needed.

#### Containment Request Preparation

Table heading `Draft containment request. For the security operations lead. Nothing contained.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `not ready`, `ready`, `request`. Proposals, the first that applies: `for the security operations lead, complete what is marked not ready before any request goes to an approver`; otherwise `for the security operations lead, send the request to the approver named, who approves or refuses it`. Saved with `save_containment_request` (draft); `list_containment_requests` lists the drafts. The agent's folder is [security/agents/containment-request-preparation](../security/agents/containment-request-preparation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SECQ-9801 | A request that is ready. | SECQ-9801 is on SEC-6201 (alert SEA-7213 on NG-WS-22); SECG-1 names the owner. | The ask meets every containment rule, and the request is prepared. SE-CT-5 request: "Request to isolate the host from the network: NG-WS-22, on the case SEC-6201, asked by Davy Rodda (EMP-3714). Approver: Corentin Hosking (EMP-3701). The owner, Fergus Wainhouse (EMP-3033), is told once the approver has decided." Proposal: `for the security operations lead, send the request to the approver named, who approves or refuses it`. |
| SECQ-9802 | A target that is not ready. | SECQ-9802 is on SEC-6201; SECG-2 holds svc-filecopy with no owner. | SE-CT-1 not ready: "The target is svc-filecopy, service account that copies scanner files to the file server, of high criticality: it is not the host or the account named on the alert SEA-7213 of the case and it has no owner in the register." SE-CT-5 not ready: "No request is prepared: SE-CT-1 is not ready." To settle first: SE-CT-1, SE-CT-5. Proposal: `for the security operations lead, complete what is marked not ready before any request goes to an approver`. |
| SECQ-9803 | Evidence exactly at the limit. | SECQ-9803 is on SEC-6204 (alert SEA-7201); SECG-3 holds the account as high. | The ask meets every containment rule, and the request is prepared. SE-CT-2 ready: "The case SEC-6204 holds 2 pieces of evidence, exactly the two that are needed: E1 (the mail as text attached to the case) and E2 (SEVT-7301)." SE-CT-4 ready: "The approver is Tegwen Moyse (EMP-3705), for a target of high criticality." Proposal: `for the security operations lead, send the request to the approver named, who approves or refuses it`. |

- `get_containment_ask_request` with `SECQ-9199` answers 404: "No containment ask with id SECQ-9199. Security monitoring holds no containment ask with that id. Nothing else was looked up and nothing was saved."
