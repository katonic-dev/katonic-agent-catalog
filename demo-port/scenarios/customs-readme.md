## Table row

| customs | /customs | Import declarations with their document sets and certificates, the simulated tariff, import tax and country list with CU-1 to CU-9; document sets with DR-1 to DR-6; the free zone stock of WHS-41 with its lines, movements, count calendar and FZ-1 to FZ-9; the customer service guide CG-1 to CG-40; the customs holds on each consignee's shipments and HS-1 to HS-6; the decision rules and the staff who decide | 30 |

## Things to know

- Three reads give a whole case each: `get_declaration_check`, `get_document_set_review` and `get_stock_reconciliation` (by month: 2026-11, November 2026 or Nov 2026). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. The MCP read is `get_import_declaration` (parameter `declaration_id`).
- `get_customs_hold_summary` gives the customs holds on one consignee's shipments whole with HS-1 to HS-6 measured, and `save_customs_hold_summary` saves its draft.
- Four saves are drafts (`save_declaration_check`, `save_document_review`, `save_stock_reconciliation`, `save_customs_hold_summary`). Two operations are changes, each made by staff id and given to no agent: `file_import_declaration` (the customs broker supervisor, on a saved check) and `decide_stock_loss` (the free zone compliance officer). Each is refused with 409 when a rule, a role or an earlier decision forbids it, and with 422 when needed grounds, a rate or reasons are missing. A reconciliation of a month whose count is not taken is refused with 409.
- The count calendar holds four calendar months in a row on every operator date, one count in each: three counts taken and the next one due. The last count taken is 3 to 19 days before the operator date.
- Percentages are to two decimals and money to the cent, rounded half up. A limit (CU-2's 0.5 per cent, CU-5's and DR-6's 2.0 per cent, FZ-7's 0.5 per cent) is compared exactly, before rounding, and a value on it falls inside.
- Values of a declaration or a document are kept as printed: a blank word is empty text and a blank figure is empty, and no read fills it from another document.
- The guide's CG-6 to CG-9 end with the terminal's rules DD-1 to DD-9 they repeat, word for word, and CG-7 and CG-8 take their charges from the terminal's tariffs. `tools/make_guide_documents.py` writes the forty sections as documents in `logistics/library/guide/`.
- The register holds group 2's parties PTY-1150 to PTY-1169 and the simulated countries Ostrenia (QO), Calvaro (QV) and Belmark (QW), each with the names the customs system takes as the same country.
