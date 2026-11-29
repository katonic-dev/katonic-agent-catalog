## Table row

| access | /access | The service table and the referral criteria RC-1 to RC-9; referrals with their urgency on the form and in the letter, the items attached and the referrer; appointments; waiting list entries with their clock start and pauses, and the waiting list rules WL-1 to WL-8 | 14 |

## Things to know

- `get_referral_triage` gives one referral whole with each criterion measured; `list_waiting_list_validation` gives one service's whole waiting list with each entry measured (`get_waiting_list_entry` for one entry). What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit meets it: a two week booking on the last day to book; a cover ending on the received date; a birthday on the received date gives the new age; a breach date on the day of the read has not breached; 84 days with no activity is due a letter; 4 weeks to breach is to be booked.
- The form's urgency and the letter's urgency are kept apart. The system sets no urgency.
- Waiting list weeks run in calendar days. Only a pause the patient asked for stops the clock; a pause recorded by the clinic is rules silent, with the figures both ways.
- Every save is a draft with earlier versions kept: nothing grades, accepts, books, restarts a clock or changes a list. A waiting list validation is saved on the service.
- Arrival: `referral` (REF-6170 onwards) from three rotating templates.

## Where the built service differs from healthcare/spec/01-patient-access-and-flow.md

- The reads have more operations around them. Corrected sentences: agent 1 "**Reads.** `get_referral_triage` (and `get_referral_criteria`; `get_referral` gives the referral as received). `list_referrals` finds a referral by patient, service, state or any word; it is a GET, so its summary carries no (reads only)." Agent 2 "**Reads.** `list_waiting_list_validation`, `get_waiting_list_entry` (and `get_waiting_list_rules`, `list_appointments`)." Each save has a list of its drafts: `list_referral_triages`, `list_saved_waiting_list_validations`.
- The waiting list reads also give `proposal_the_rules_give`, which follows the actions.
- A breached entry gives a negative weeks to breach, rounded down: WLE-6303 gives -2.
- Neurosurgery answers 404 with the sentence "No service with id neurosurgery. The service table holds no service called neurosurgery, so the organisation holds no waiting list for it. Nothing else was looked up and nothing was saved."
- The cardiology entries' last activities are the appointments APT-6211 to APT-6213. The referring practitioners are named with invented names (Dr Aled Penhallow and others).
- The referral arrival's paediatrics template uses PAT-1135 from ORG-507, since PAT-1132 already has REF-6115 open for paediatrics.
