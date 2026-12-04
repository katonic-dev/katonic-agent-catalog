# Note for README.md: Third-Party Due Diligence Summary

Things to know

- `get_diligence_question` gives a file's documents D1 onwards, leaving out security documents, which are named in the review's facts as left for the security team. `get_diligence_review` takes an answer with a pick for each of the six points (or none) and measures each: cited, check the words, not a choice or gap; RX-DD-1 also checks the company number against the vendor master, and RX-DD-2 and RX-DD-3 the dates (548 and 365 days). `POST /admin/simulate/diligence-file` adds a file from RXG-9901.
