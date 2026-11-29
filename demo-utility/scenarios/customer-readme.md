## Table row

| customer | /customer | Customers, accounts on the usage points of the network model, bills with their lines and the reads they were made from, payments, the tariffs and service terms TS-1 to TS-14, payment arrangement requests, the arrangement policy PA-1 to PA-6 and the hardship register, with each bill's comparison and each request's measure against the policy worked out | 14 |

## Things to know

- `get_bill_comparison` gives a whole high bill case in one call: the bill before and the bill of the same period a year before (nearest start within 31 days), the change of each charge in USD and percent, the use the estimated bills missed, the split of a period across a change of rate, and the meter's flags read from the meter system (continuous flow days, a read that differs from the bill's). `points_worked_out` gives each point a standing in the words of the marks. A daily average that moved by 15 percent or less, exactly 15 included, is about the same.
- `get_arrangement_request` measures the account against PA-1 to PA-6, each with a standing and a sentence, and works out the options for 6, 12 and 26 fortnightly instalments; the last instalment takes the rounding, the TS-11 fee of USD 10.00 is added to the first where it applies, and the first falls on the date asked when within 14 days, otherwise on the 14th day. A balance of exactly USD 50.00 may be paid by arrangement.
- `search_tariff_sections` matches any word, a plural matches its singular, and lists all fourteen sections when empty. The same texts are documents in `utilities/library/tariffs/`, written by `tools/make_tariff_documents.py` and kept in step by `tests/test_tariff_documents.py`.
- Every bill is made from two reads the meter system holds, priced from its account's tariff section. BIL-5104's closing read (18,402) differs from the meter system's (18,240) on purpose.
- An explanation or an assessment is a draft; nothing changes a bill, gives a credit, agrees an arrangement, waives a fee or disconnects anyone.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn and gives the bill's id as its item id; `arrangement-request` adds PAR-7151 onwards from three rotating templates (exactly USD 50.00 owed; no first date asked; monthly instalments asked).

## Where the built service differs from the spec

- utilities/spec/02-customer-care-and-billing.md, BIL-5101: the bill before is BIL-5109 and the two estimated bills are BIL-5108 (92 days) and BIL-5109 (61 days). Corrected row: "| BIL-5101 | Electricity, ACC-3001 at UP-4103. USD 412.30 for 92 days against 198.40 for 61 days on BIL-5109. BIL-5108 and BIL-5109 were made from estimated reads; this one from an actual read, which catches up the 242 kWh they missed | Explained by the catch-up and the longer period, each with the system's figures. Proposal: explained |"
- BIL-5102: the continuous flow events are MEV-5551 to MEV-5591, from 16 Oct 2026 to 25 Nov 2026; the bill before is BIL-5113 (38 cubic metres against 118).
- BIL-5103: the split is 15 days and 32 cubic metres at USD 1.05, 46 days and 99 cubic metres at USD 1.24; the change adds USD 18.81. Corrected cell: "Use about the same (131 cubic metres against 128); the unit rate rose from USD 1.05 to USD 1.24 on 1 Oct 2026 (TS-4)."
- PAR-7101: the balance is two bills, BIL-5130 (part paid) and BIL-5131; one missed payment; the hardship register entry is HR-01.
- PAR-7102: the account has a third broken arrangement, ARR-3007-1, outside the 12 months; PA-3 counts 2.
- PAR-7104: PA-3 is met on its limit (one broken arrangement in 12 months); the options are shown without the arrangement fee, which waits on the team leader.
- Added to the spec, Agent 8, Reads: "The arrangement fee of USD 10.00 (TS-11) is added to the first instalment for a customer not on the hardship register."
- Added to the spec, Agent 9: "TS-4 says gas has no peak hours, so the follow-up 'and for gas?' is answered from TS-4 whether it follows the peak hours or the late payment fee question."
- utilities/spec/00-utility-and-rules.md, the ids table: hardship register entries HR-01 and up, payments PMT-6001 and up, enquiries ENQ-1 and up, arrangements ARR-<account>-<n>; and the bill ids BIL-5150 to BIL-5159 and BIL-5175 to BIL-5198 are free (the arrivals add no bill).
