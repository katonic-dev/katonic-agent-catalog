# Note for README.md: Supplier Security Evidence Review

Things to know

- `get_supplier_evidence_question` gives a supplier evidence set's question. `get_supplier_evidence_review` takes an answer of picks, each with the words of the report it rests on, and gives one measure for each rule SE-SE-1 to SE-SE-6: the report's period, the certificate, the penetration test, the scope exclusion, the exception noted and the follow-up questions. `POST /admin/simulate/supplier-evidence-received` adds an evidence set from SESE-9791.
