# Note for README.md: Regulatory Publication Triage

Things to know

- `get_publication_question` gives a publication's title, scope and paragraphs P1 onwards, and the business lines RXB-1 to RXB-4. `get_publication_review` takes an answer with a pick for the business line (or none) and one for the requirement, and measures each: likely to bear or set aside, cited, check the words, not a choice or none fits. RX-PT-3 reads the day in force, and RX-PT-4 checks the obligations register for the same reference. `POST /admin/simulate/regulator-publication` adds a publication from RXH-8901.
