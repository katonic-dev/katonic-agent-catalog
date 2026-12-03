### Fixed Asset Addition Check

`get_fixed_asset_check` (path `invoice_id`, CAP-4101) gives one capital invoice whole; `save_fixed_asset_check` saves the check as a draft and `list_fixed_asset_checks` lists the drafts. A capital invoice is a vendor invoice whose lines the requester has coded, before it is posted, either to 1700 plant and equipment or to an expense account; each line gives what it is (an item, a repair or an upgrade), its cost before tax, the useful life given in years or none, and an asset reference where lines make one asset.

#### The capitalisation rules

| Rule | What it says |
|---|---|
| FA-1 | An item is capitalised to 1700 when its cost is USD 5,000.00 or more (exactly USD 5,000.00 included) and its useful life is more than one year. |
| FA-2 | An item below USD 5,000.00, or with a life of one year or less, is expensed. |
| FA-3 | Lines with the same asset reference count as one item: their costs are added first. |
| FA-4 | A repair is expensed whatever it costs; an upgrade follows FA-1 and FA-2. |
| FA-5 | A line with no useful life given cannot be told under FA-1 and FA-2. |
| FA-6 | The financial accountant recodes a line before posting; the check moves nothing. |

FP-23 of the finance policy restates FA-1 to FA-6 word for word. Marks: `capitalised rightly`, `expensed rightly`, `should be capitalised`, `should be expensed`, `cannot tell`. Proposal, the first that holds: any `cannot tell`, "for the financial accountant, lines that cannot be told first"; any `should be capitalised` or `should be expensed`, "for the financial accountant, recode before posting"; otherwise "for the financial accountant, coded rightly".

| Invoice | Right answer |
|---|---|
| CAP-4101, Ingleby IT Services (VEN-526), IIT-6120, 12 Nov 2026, ENT-1, USD 11,050.00 | Line 1, rack server, USD 5,000.00, 5 years, coded 1700: exactly the threshold, capitalised rightly (the rule that must not fire). Line 2, call-out repair, USD 650.00, coded 6400: expensed rightly (FA-4). Line 3, one-year software licence, USD 5,400.00, coded 6550: life one year or less, expensed rightly (FA-2). Proposal: coded rightly |
| CAP-4102, Axholme Lifting Gear (VEN-538), ALG-3307, 16 Nov 2026, ENT-2 | Lines 1 and 2, hoist frame USD 3,400.00 and motor USD 2,900.00, asset 'bay 4 hoist', together USD 6,300.00 (FA-3), 10 years, coded 6400: both should be capitalised. Line 3, slings, USD 180.00: expensed rightly. Proposal: recode before posting |
| CAP-4103, Tolland Machine Services (VEN-509), TMS-44260, 19 Nov 2026, ENT-1 | Line 1, pump repair, USD 8,200.00, coded 1700: should be expensed (FA-4). Line 2, control unit upgrade, USD 12,500.00, 7 years, coded 1700: capitalised rightly. Line 3, forklift battery, USD 4,600.00, coded 1700: should be expensed (FA-2). Proposal: recode before posting |
| CAP-4104, Castleton Instruments (VEN-540), CI-20871, 23 Nov 2026, ENT-1 | Line 1, pressure test bench, USD 7,800.00, no useful life, coded 1700: cannot tell (FA-5). Line 2, calibration repair, USD 350.00: expensed rightly. Proposal: lines that cannot be told first |
| CAP-4199 | 404: "No capital invoice with id CAP-4199." Nothing is saved |

A saved check is a draft on the invoice with its version; the invoice's read only counts the drafts on file. Nothing is recoded or posted.
