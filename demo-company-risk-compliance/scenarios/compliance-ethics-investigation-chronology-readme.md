# Note for README.md: Ethics Investigation Chronology

Things to know

- `get_ethics_case_review` gives one case whole: the document index as facts, and one line for each allegation with its log entries in date order (any undated last) and its documents. An allegation with no linked document has no document yet. `POST /admin/simulate/ethics-case` adds a case from RXEC-9901.
