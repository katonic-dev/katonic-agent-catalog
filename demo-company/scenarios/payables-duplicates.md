### Duplicate Payment Check

`get_duplicate_payment_check` (path `item_id`, PYI-6311) gives one invoice of the payment record whole with the vendor's other paid and proposed invoices; `save_duplicate_payment_check` saves the check as a draft and `list_duplicate_payment_checks` lists the drafts. The payment record PYI-63xx holds, for each vendor invoice paid or proposed for payment, the vendor, the vendor's invoice number (or none), the invoice date, the entity, the amount and the state; it is apart from the vendor invoices INV-73xx.

#### The duplicate payment rules

| Rule | What it says |
|---|---|
| DP-1 | An invoice proposed for payment is checked against every other invoice of the same vendor, paid or proposed. |
| DP-2 | The same vendor invoice number and the same amount: a duplicate. |
| DP-3 | The same number once spaces, dashes, slashes, full stops and leading zeros are taken out, and the same amount: a likely duplicate. |
| DP-4 | The same amount and the same invoice date under a different number: a likely duplicate. |
| DP-5 | The same amount under a different number within 7 calendar days: a likely duplicate; 8 or more days apart is not. |
| DP-6 | An invoice with no vendor invoice number cannot be checked by its number; DP-4 and DP-5 are applied. |

FP-5 of the finance policy restates DP-1 to DP-6 word for word after RN-1, RN-2 and RN-4. Marks: `nothing found`, `duplicate`, `likely duplicate`, `cannot tell`. Proposal, the first that holds: any `cannot tell`, "for the accounts payable officer, the invoice number is missing"; any `duplicate`, "for the accounts payable officer, a duplicate first"; any `likely duplicate`, "for the accounts payable officer, likely duplicates first"; otherwise "for the accounts payable officer, no duplicate found".

| Invoice | Right answer |
|---|---|
| PYI-6301, Pennard Coatings (VEN-505), PC-1188, 24 Nov 2026, USD 4,180.00, proposed for 1 Dec 2026 | Nothing found against 2 other invoices; PYI-6302 holds the same amount dated 20 Oct 2026, 35 calendar days apart, which DP-5 does not reach (the rule that must not fire). Proposal: no duplicate found |
| PYI-6311, Calloway Fasteners (VEN-502), CF-88410, 18 Nov 2026, USD 6,512.40 | Duplicate PYI-6312: the same number and amount, paid on 24 Nov 2026 (DP-2). Proposal: a duplicate first |
| PYI-6321, Varley Electrical Wholesale (VEN-511), VEW/00731, USD 1,945.00 | Likely duplicate PYI-6322: VEW-731, which is VEW731 written another way, the same amount, paid (DP-3). Proposal: likely duplicates first |
| PYI-6331, Fenwick Freight (VEN-519), FF-55102, 21 Nov 2026, USD 3,860.00 | Likely duplicate PYI-6332: the same amount and date under FF-55120, paid (DP-4). Likely duplicate PYI-6333: the same amount dated 27 Nov 2026, 6 calendar days apart, under FF-55190, proposed (DP-5). PYI-6334, 17 days apart, is not marked. Proposal: likely duplicates first |
| PYI-6341, Ulverston Van Hire (VEN-536), no number, USD 720.00 | Vendor invoice number cannot tell (DP-6); nothing found by the amount. Proposal: the invoice number is missing |
| PYI-6399 | 404: "No invoice in the payment record with id PYI-6399." Nothing is saved |

A saved check is a draft on the invoice with its version; the read only counts the drafts on file. Nothing is held or paid.
