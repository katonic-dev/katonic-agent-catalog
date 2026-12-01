## Table row

| customer | /customer | Customers, accounts on the usage points of the network model, bills with their lines and the reads they were made from, payments, the tariffs and service terms TS-1 to TS-14, payment arrangement requests, the arrangement policy PA-1 to PA-6 and the hardship register, with each bill's comparison and each request's measure against the policy worked out | 14 |

## Things to know

- `get_bill_comparison` gives a whole high bill case in one call: the bill before and the bill of the same period a year before (nearest start within 31 days), the change of each charge in USD and percent, the use the estimated bills missed, the split of a period across a change of rate, and the meter's flags read from the meter system (continuous flow days, a read that differs from the bill's). `points_worked_out` gives each point a standing in the words of the marks. A daily average that moved by 15 percent or less, exactly 15 included, is about the same.
- `get_arrangement_request` measures the account against PA-1 to PA-6, each with a standing and a sentence, and works out the options for 6, 12 and 26 fortnightly instalments; the last instalment takes the rounding, the TS-11 fee of USD 10.00 is added to the first where it applies, and the first falls on the date asked when within 14 days, otherwise on the 14th day. A balance of exactly USD 50.00 may be paid by arrangement.
- `search_tariff_sections` matches any word, a plural matches its singular, and lists all fourteen sections when empty. The same texts are documents in `utilities/library/tariffs/`, written by `tools/make_tariff_documents.py` and kept in step by `tests/test_tariff_documents.py`.
- Every bill is made from two reads the meter system holds, priced from its account's tariff section. BIL-5104's closing read (18,402) differs from the meter system's (18,240) on purpose.
- An explanation or an assessment is a draft; nothing changes a bill, gives a credit, agrees an arrangement, waives a fee or disconnects anyone.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn and gives the bill's id as its item id; `arrangement-request` adds PAR-7151 onwards from three rotating templates (exactly USD 50.00 owed; no first date asked; monthly instalments asked).
