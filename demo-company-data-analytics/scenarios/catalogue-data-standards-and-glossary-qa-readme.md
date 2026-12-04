# Note for README.md: Data Standards and Glossary Q&A

Things to know

- `search_data_pages` searches the data pages, which are the clauses of the data policy DTPL-1 to DTPL-8, the data standards DTSD-1 to DTSD-8 and the glossary terms DTG-1 to DTG-8 together, and returns each matching page whole; `get_data_page` reads one by its id. Neither compares two pages: DTPL-4 and DTSD-5 give different periods for personal data in a reporting copy, on purpose, and no page speaks of production data in a test environment or of how long a column name may be.
