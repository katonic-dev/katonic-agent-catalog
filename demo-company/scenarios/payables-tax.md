### Tax Invoice Check

`get_tax_invoice_check` (path `invoice_id`, TXI-6601) gives one incoming tax invoice whole with the vendor's sales tax registration as held; `save_tax_invoice_check` saves the check as a draft and `list_tax_invoice_checks` lists the drafts. A tax invoice holds the vendor, the vendor's invoice number and date, the entity, the registration number printed (or none) and each line with whether it is zero-rated, its net, the rate printed and the tax charged. A registration record TRG-<vendor number> holds whether the vendor is registered for sales tax in Meridia and its number; a vendor with no record has no registration on file.

#### The tax invoice rules

| Rule | What it says |
|---|---|
| TX-1 | A registered vendor charges 12% on each standard-rated line, on the line's net, rounded to the cent. |
| TX-2 | A zero-rated line carries tax at 0%. |
| TX-3 | A vendor not registered charges no tax; a tax line on its invoice is wrong. |
| TX-4 | The invoice's tax is the tax of its lines added up. |
| TX-5 | A line whose tax is not what TX-1 to TX-3 give goes back to the vendor for a corrected tax invoice. |
| TX-6 | With no registration on file for the vendor, the tax cannot be told. |

FP-33 of the finance policy restates TX-1 to TX-6 word for word. Marks: `correct`, `missing tax`, `wrong tax`, `cannot tell`, `worked out` (the tax total). Proposal, the first that holds: any `cannot tell`, "for the accounts payable officer, the vendor's registration first"; any `missing tax` or `wrong tax`, "back to the vendor for a corrected tax invoice"; otherwise "for the accounts payable officer, the tax is right".

| Invoice | Right answer |
|---|---|
| TXI-6601, Brackwater Steel Supplies (VEN-501), registered MTR-501882, BSS-90412, 22 Nov 2026 | Line 1, steel sheet, USD 2,400.00 at 12%, USD 288.00: correct (TX-1). Line 2, carriage on goods sent to Ostrenia, zero-rated, no tax: correct (TX-2; the rule that must not fire). Tax total USD 288.00 against USD 288.00. Proposal: the tax is right |
| TXI-6602, Yarrow Lubricants (VEN-513), registered MTR-513410, YL-77031 | Line 1, hydraulic oil drums, USD 1,850.00 with no tax: missing tax, USD 222.00 short. Line 2, grease cartridges, USD 48.00: correct. Tax total USD 270.00 against USD 48.00, a difference of USD 222.00. Proposal: back to the vendor for a corrected tax invoice |
| TXI-6603, Harrowgate Office Supplies (VEN-525), not registered, HOS-5521 | Line 1, printer paper and toner, USD 600.00 with USD 72.00 of tax: wrong tax by USD 72.00 (TX-3). Tax total USD 0.00 against USD 72.00. Proposal: back to the vendor for a corrected tax invoice |
| TXI-6605, Whitlow Spares (VEN-537), no registration on file, WS-30318 | Line 1, installation spares kit, USD 1,320.00 with USD 158.40 of tax: cannot tell (TX-6); the tax total cannot be told. Proposal: the vendor's registration first |
| TXI-6699 | 404: "No tax invoice with id TXI-6699." Nothing is saved |

A saved check is a draft on the invoice with its version; the read only counts the drafts on file. Nothing is paid or sent.
