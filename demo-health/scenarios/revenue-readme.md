## Table row

| revenue | /revenue | Coverage with the payers' eligibility replies; prior authorisation requests with the payers' rules PR-1 to PR-9; claims with their lines and claim responses with the payers' reason codes, fee tables, filing limits and the denial rules DN-1 to DN-7; coding queries with the encounters' documents and codes, the HX- code table and the coding rules CO-1 to CO-6; patient bills with the billing rules BL-1 to BL-7, and letters | 30 |

## Things to know

- One read gives each whole case: `get_authorisation_check`, `get_denial_review_case`, `get_coding_query_case`, `get_bill_explanation_case`. What the system worked out sits under `added_by_the_organisation`, with a standing per rule in the words of the marks and `proposal_the_rules_give`. `get_prior_authorisation`, `get_claim`, `get_coding_query` and `get_bill` give the record as held.
- A value exactly on a limit falls one way: a coverage is active on its last day; units equal to the limit are within it; the last date of a filing limit is in time; a calendar-day limit is not moved; an open coding query on its 7th working day is not overdue; a balance of exactly USD 200.00 opens instalments. Working days leave out the holidays of Meridia, and the sentence names the holiday passed over.
- A pended request or claim line is open, never refused. A reason code not in the payer's table is rules silent, with the code as sent and no meaning invented.
- The amount above the agreed fee is carried by the organisation under the contract and is never owed by the patient. Instalments are the balance divided by 6, rounded up to the cent, the last instalment what remains.
- Every save is a draft with earlier versions kept. The one change, `send_patient_letter`, needs `sent_by` and a saved draft letter, and is refused with 409 and "No draft letter is saved for this bill. Nothing was sent." without one. A draft letter takes an id from LTR-8621 upward; a letter sent from LTR-8601 upward.
- Arrivals: `procedure-booked` (PA-8170 onwards), `claim-response-denial` (CLM-8270 with CRS-8370 onwards), `coding-query-raised` (CQ-8470 onwards) and `bill-question` (BIL-8570 onwards), each from three rotating templates.
