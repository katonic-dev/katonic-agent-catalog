### Escalations to the senior analyst

An analyst who cannot finish a case hands it to the senior analyst with a note in free text. The escalation holds the note beside the case, and the case's playbook says what evidence it must hold and what response steps it has. The cases are SEES-9101 to SEES-9103, on the cases SEC-6201, SEC-6204 and SEC-6203. Security Case Escalation Summary works here: a model reads the note, and the system lists the evidence held and missing.

`get_escalation_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_escalation_question` gives the analyst's note and the three closed lists; `get_escalation_review` takes the model's answer as JSON text and measures it. `get_escalation_rules` gives the rules, the reasons and the open questions. The right answers below are the picks a right model gives; a pick whose words are not in the note is check the words, and a pick off its list or missing is not a choice.

#### The escalation rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-ES-1 | Why it is escalated: The one reason the analyst's note gives for handing the case up, from the company's reasons for escalation. | None. |
| SE-ES-2 | What was tried: The one response step of the case's playbook the note says the analyst took, or none stated. | None. |
| SE-ES-3 | The open question: The one question the note leaves for the senior analyst, or none stated. | None. |
| SE-ES-4 | Evidence held: Every piece of evidence on the case, by the playbook's code, with its source. | None. |
| SE-ES-5 | Evidence missing: Every piece of evidence the case's playbook requires that the case does not hold. | A piece of evidence is held only when the case holds it under the playbook's code. |

#### Security Case Escalation Summary

Table heading `Escalation summary. For the senior analyst. A draft, not a handover.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `not a choice`, `check the words`, `missing`, `none stated`, `stated`, `held`, `complete`. Proposals, the first that applies: `for the senior analyst, a pick is missing or not on its list: read the analyst's note for that part`; `for the senior analyst, check the words a pick rests on against the analyst's note, then take the case`; `for the senior analyst, take the case, with the missing evidence to collect first`; otherwise `for the senior analyst, take the case`. Saved with `save_escalation_summary` (draft); `list_escalation_summaries` lists the drafts. The agent's folder is [security/agents/security-case-escalation-summary](../security/agents/security-case-escalation-summary/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEES-9101 | A decision beyond the analyst, with one piece of evidence missing. | SEES-9101 on SEC-6201, playbook SEPB-3; the case holds E1, E2 and E3. | SE-ES-2 stated: "S1 of SEPB-3: Decide with the incident lead whether the host is taken off the network. The analyst wrote: "I asked the incident lead whether the host comes off the network"." SE-ES-5 missing: "Missing from the case: E4, the host's owner and its criticality." To settle first: SE-ES-5. Proposal: `for the senior analyst, take the case, with the missing evidence to collect first`. |
| SEES-9102 | Evidence that cannot be collected, two pieces missing. | SEES-9102 on SEC-6204, playbook SEPB-2; the case holds E1 and E2. | SE-ES-5 missing: "Missing from the case: E3, every recipient of the same mail; E4, sign-ins of the clicking account after the click." To settle first: SE-ES-5. Proposal: `for the senior analyst, take the case, with the missing evidence to collect first`. |
| SEES-9103 | Every piece of evidence held and no step taken. | SEES-9103 on SEC-6203, playbook SEPB-1; the case holds E1 to E4. | The note gives the reason and the case holds every piece of evidence its playbook requires. SE-ES-2 none stated: "The note says no response step of SEPB-1 was taken, by the answer given." SE-ES-5 complete: "Nothing the playbook SEPB-1 requires is missing from the case." Proposal: `for the senior analyst, take the case`. |

- `get_escalation_review` with `SEES-9099` answers 404: "No escalation with id SEES-9099. Security monitoring holds no escalation with that id. Nothing else was looked up and nothing was saved."
