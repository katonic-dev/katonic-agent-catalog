# Note for README.md: Table Documentation Draft

Things to know

- `get_table_doc_question` gives a queued table's code and queries and the closed lists for the business term and the grain, and names no person. `get_table_doc_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the code or the queries as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none, not unique when two rows of the sample share the grain. Every column is described from the column dictionary, and a column it does not cover is named. `POST /admin/simulate/table-to-document` queues a new request from DTDR-901.
