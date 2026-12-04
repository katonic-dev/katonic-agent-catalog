# Note for README.md: Security Advisory Exposure Check

Things to know

- `get_advisory_question` gives an advisory's question. `get_advisory_review` takes an answer of picks, each with the words of the advisory it rests on, and gives one measure for each rule SE-AD-1 to SE-AD-4: the product, the fixed version, exploitation and the matching assets with their owners. `POST /admin/simulate/advisory-published` adds an advisory from SEAD-9691.
