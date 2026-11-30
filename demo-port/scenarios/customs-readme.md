## Table row

| customs | /customs | Import declarations with their document sets and certificates, the invented tariff, import tax and country list with CU-1 to CU-9; document sets with DR-1 to DR-6; the free zone stock of WHS-41 with its lines, movements, count calendar and FZ-1 to FZ-9; the customer service guide CG-1 to CG-40 | 21 |

## Things to know

- Three reads give a whole case each: `get_declaration_check`, `get_document_set_review` and `get_stock_reconciliation` (by month: 2026-11, November 2026 or Nov 2026). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. The MCP read is `get_import_declaration` (parameter `declaration_id`).
- Three saves are drafts (`save_declaration_check`, `save_document_review`, `save_stock_reconciliation`). There is no change: the agents of the customs and trade desk prepare and a named officer decides outside the service. A reconciliation of a month whose count is not taken is refused with 409.
- Percentages are to two decimals and money to the cent, rounded half up. A limit (CU-2's 0.5 per cent, CU-5's and DR-6's 2.0 per cent, FZ-7's 0.5 per cent) is compared exactly, before rounding, and a value on it falls inside.
- Values of a declaration or a document are kept as printed: a blank word is empty text and a blank figure is empty, and no read fills it from another document.
- The guide's CG-6 to CG-9 end with the terminal's rules DD-1 to DD-9 they repeat, word for word, and CG-7 and CG-8 take their charges from the terminal's tariffs. `tools/make_guide_documents.py` writes the forty sections as documents in `logistics/library/guide/`.
- The register holds group 2's parties PTY-1150 to PTY-1169 and the invented countries Ostrenia (QO), Calvaro (QV) and Belmark (QW), each with the names the customs system takes as the same country.

## Where the built service differs from logistics/spec/02-customs-and-trade.md

- The filed declarations are DEC-6111 to DEC-6119, not DEC-6111 to DEC-6116: October's six home use exits FZM-6311 to FZM-6316 each name a declaration (FZ-4), so DEC-6114 to DEC-6119 are those declarations, each filed with no finding. Corrected sentence: "DEC-6111, DEC-6112 and DEC-6113, filed declarations for home use out of the free zone (Agent 3's L01, L02 and L04); DEC-6114 to DEC-6119, the filed declarations of October's home use exits FZM-6311 to FZM-6316, with no finding."
- Every filed declaration has its own document set, DOC-6221 to DOC-6229, so that its check shows no finding; the area file names no sets for them.
- The guide documents are written to `logistics/library/guide/`, not `logistics/library/customer-guide/`.
- CG-6 to CG-9 carry the area file's words and then, at the end, the terminal's rules they repeat, word for word (CG-6: DD-1, DD-3, DD-4, DD-5; CG-7: DD-6; CG-8: DD-2, DD-7; CG-9: DD-9). The sections the area file gives by title only have a short text each; none gives a charge for dangerous goods or speaks of customers visiting the warehouse. CG-26 speaks of customs inspections at the terminal only.
- The free zone month opens from the count before (FZ-2); September 2026, the first month, opens from the balances on 1 Sep 2026, when the stock records start: L01 1,250, L02 1,020, L03 2,000, L04 1,360, L05 690, L06 75. September's counts are L01 1,250, L02 1,000, L03 2,000, L04 1,360, L05 690, L06 75, so that October opens at those figures and closes at the area file's.
- A month the count calendar does not hold (August 2026) answers 404 with "The warehouse's stock records start on 1 Sep 2026."; December 2026 answers 200 with `count_taken` no and the sentence that it is reconciled once its count is taken on 24 Dec 2026.
- DOC-6203's "no issued transport document" takes a row of its own, marked note under DR-1, so that the table states it; the area file gives it as the system's sentence only.
- DEC-6105: the heading is declared and held as printed, so CU-3 is met; CU-9 takes a row of its own, marked rules silent, and CU-7 and CU-8 are rules silent too. DEC-6103: CU-7 and CU-8 are warnings, since nothing can be told until a heading is declared.
- The question "A carton arrived crushed ..." is written on SCENARIOS.md without its word for the day before, since the page carries no time word.
- Ids the area file does not fix: the bills of lading (SRS-B-, SRS-D-, TCL-B-, TCL-D-), the invoice numbers, the seal numbers, the containers ILVU 620105 to ILVU 620114 and ILVU 620190 to ILVU 620198 of the plain sets, and the country codes QO, QV and QW.
