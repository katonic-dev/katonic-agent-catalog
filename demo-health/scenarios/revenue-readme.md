## Table row

| revenue | /revenue | Coverage with the payers' eligibility replies; prior authorisation requests with the payers' rules PR-1 to PR-9; claims with their lines and claim responses with the payers' reason codes, fee tables, filing limits and the denial rules DN-1 to DN-7; coding queries with the encounters' documents and codes, the HX- code table and the coding rules CO-1 to CO-6; patient bills with the billing rules BL-1 to BL-7, and letters | 30 |

## Things to know

- One read gives each whole case: `get_authorisation_check`, `get_denial_review_case`, `get_coding_query_case`, `get_bill_explanation_case`. What the system worked out sits under `added_by_the_organisation`, with a standing per rule in the words of the marks and `proposal_the_rules_give`. `get_prior_authorisation`, `get_claim`, `get_coding_query` and `get_bill` give the record as held.
- A value exactly on a limit falls one way: a coverage is active on its last day; units equal to the limit are within it; the last date of a filing limit is in time; a calendar-day limit is not moved; an open coding query on its 7th working day is not overdue; a balance of exactly USD 200.00 opens instalments. Working days leave out the holidays of Meridia, and the sentence names the holiday passed over.
- A pended request or claim line is open, never refused. A reason code not in the payer's table is rules silent, with the code as sent and no meaning invented.
- The amount above the agreed fee is carried by the organisation under the contract and is never owed by the patient. Instalments are the balance divided by 6, rounded up to the cent, the last instalment what remains.
- Every save is a draft with earlier versions kept. The one change, `send_patient_letter`, needs `sent_by` and a saved draft letter, and is refused with 409 and "No draft letter is saved for this bill. Nothing was sent." without one. A draft letter takes an id from LTR-8621 upward; a letter sent from LTR-8601 upward.
- Arrivals: `procedure-booked` (PA-8170 onwards), `claim-response-denial` (CLM-8270 with CRS-8370 onwards), `coding-query-raised` (CQ-8470 onwards) and `bill-question` (BIL-8570 onwards), each from three rotating templates.

## Where the built service differs from healthcare/spec/02-revenue-cycle.md

- The reads have more operations around them. Corrected sentences: agent 1 "**Reads.** `get_authorisation_check` (and `get_payer_rules`, `get_coverage`; `get_prior_authorisation` gives the request as held). `list_authorisation_requests` finds a request; it is a GET, so its summary carries no (reads only)." The same holds for `list_claims` and `list_coding_queries`. Agent 2 also has `get_claim`, `get_claim_response` and `get_payer_tables`; agent 3 `get_coding_query` and `get_code_table_and_coding_rules`; agent 4 `get_bill`, `list_bills`, `get_billing_rules`, `list_letters_sent` and `get_letter`. Each save has a list of its drafts: `list_authorisation_checks`, `list_denial_reviews`, `list_coding_query_reviews`, `list_patient_letters`.
- PA-8104 (self-pay): the right answer reads "PR-1 to PR-7 do not apply. Referral agrees." The service still measures PR-5 and gives it met. Corrected sentence: "PR-1 to PR-4, PR-6 and PR-7 do not apply; PR-5 met, the referral agrees; PR-8 recorded."
- COV-8010 is not used: the cases need eighteen coverage records. COV-8001 to COV-8005 sit under the prior authorisation cases, COV-8006 to COV-8009 under the coding patients PAT-1161 to PAT-1164, COV-8011 to COV-8015 under the claims and COV-8021 to COV-8024 under the bills.
- The patient's question is read against the topics the billing desk logs with it (`topics_logged_by_the_billing_desk`), and the billing rules list the topics they answer. "The patient asks something the policy does not cover" is a topic outside that list: BIL-8505's "a reduction of the bill".
- The plain records add CLM-8217 with CRS-8317 (the claim CLM-8216 corrects, denied MHF-12) and BIL-8512 (the bill LTR-8602 was sent for). PA-8114 runs from 29 Oct 2026 to 28 Nov 2026.
- Fee table entries beyond those the area file names (ORG-501 HX-PE420 and HX-PE425, ORG-502 HX-PL020, ORG-503 HX-PL020 and HX-PE425) are added so that every claim line has an agreed fee to compare.
- The treating clinicians of ENC-7195 are PRC-292 and PRC-291, so the final discharge summary by PRC-291 is a document a code can rest on (CO-1).
- The registry's patient covers of the new patients run open; the revenue system's coverage records carry the last days and the eligibility replies the cases turn on.
