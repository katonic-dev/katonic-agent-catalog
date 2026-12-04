# Note for README.md: Audit Workpaper Review Notes

Things to know

- `get_audit_workpaper_question` gives a workpaper's passages W1 onwards. `get_audit_workpaper_review` takes an answer with a pick for each of the five steps (or none) and measures each: noted, check the words, not a choice or missing step; it checks the sample against the size the method asks, the documents named against the evidence on file, and the conclusion against the exceptions on the test sheet. `POST /admin/simulate/workpaper-review` adds a workpaper from RXWR-9901.
