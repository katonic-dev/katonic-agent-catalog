## Table row

| access | /access | The service table and the referral criteria RC-1 to RC-9; referrals with their urgency on the form and in the letter, the items attached and the referrer; appointments; waiting list entries with their clock start and pauses, and the waiting list rules WL-1 to WL-8; first appointments booked, referrals accepted or returned and clocks restarted by named staff | 23 |

## Things to know

- `get_referral_triage` gives one referral whole with each criterion measured; `list_waiting_list_validation` gives one service's whole waiting list with each entry measured (`get_waiting_list_entry` for one entry). What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit meets it: a two week booking on the last day to book; a cover ending on the received date; a birthday on the received date gives the new age; a breach date on the day of the read has not breached; 84 days with no activity is due a letter; 4 weeks to breach is to be booked.
- The form's urgency and the letter's urgency are kept apart. The system sets no urgency.
- Waiting list weeks run in calendar days. Only a pause the patient asked for stops the clock; a pause recorded by the clinic is rules silent, with the figures both ways.
- Every save is a draft with earlier versions kept: it grades, accepts and books nothing, restarts no clock and changes no list. A waiting list validation is saved on the service.
- Three changes, each in the name of a member of staff given by id: `book_first_appointment` (the referral coordinator), `decide_referral` and `restart_waiting_list_clock` (a consultant of the service). A refusal gives the rule and ends "Nothing was changed."
- Arrival: `referral` (REF-6170 onwards) from three rotating templates.
