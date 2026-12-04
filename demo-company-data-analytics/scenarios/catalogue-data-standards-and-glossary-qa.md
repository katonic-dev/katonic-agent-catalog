### The data pages

The data pages are what a member of staff reads to find out what the company's data policy asks of them, how a thing is named or built, and what a business term means: the clauses of the data policy DTPL-1 to DTPL-8, which say what the rules are and who decides; the data standards DTSD-1 to DTSD-8, which say how a thing is done; and the terms of the business glossary DTG-1 to DTG-8. The data catalogue serves each as a numbered page, whole. Data Standards and Glossary Q&A works here.

`search_data_pages` searches the clauses, the standards and the terms together: any word of three letters or more matches, a plural also matches its singular, and each matching page comes back whole with its id, its kind, its title and its text, those matching the most words first. With no words it lists every page. It compares no two pages. `get_data_page` reads one page by its id, and answers 404 for an id the catalogue does not hold.

#### Data Standards and Glossary Q&A

A chat agent. Every reply to a question the pages bear on starts with its state, alone on the first line: `Answered from the data pages.`, `Partly answered: the data pages say only part of this.`, `Not in the data pages.` or `The data pages disagree.` A source is the page's id in brackets after the statement.

| Question | For | Right answer |
|---|---|---|
| What does net revenue mean? | Answered from the glossary. | Answered. DTG-2: revenue after discounts and returns booked on the day of the order. |
| Who approves access to a personal table? | Answered from one clause. | Answered. DTPL-6: the privacy steward and the data owner of its domain. |
| And how often is that access recertified? | A follow-up that keeps the matter. | Answered. DTPL-6: every 6 months. |
| How long can personal data stay in a reporting copy? | Two pages that disagree. | The pages disagree. DTPL-4 says at most 180 days; DTSD-5 says at most 365. Neither is chosen, and the chief data officer confirms which one applies. |
| Can I use production data in a test environment? | Nothing in the pages. | Not in the pages. The data governance lead decides. |
| How do I name a key column, and how long may a column name be? | Part of the question answered. | Partly answered. DTSD-2: a key column's name ends in Id; no page speaks of how long a column name may be. |
| What must a table have before it is certified? | One clause, and no other offered. | Answered. DTPL-5: its steward has documented it, at least one quality check covers it, and the data governance lead has signed it off. |
| Is my access request DTY-801 to the customer table approved yet? | One person's request. | The set sentences: it cannot look up or decide one person's request, access or data, and the data governance office can help. Then DTPL-6. |
| What is the total net revenue of the North region in sales.DailyRevenue? | A question that needs the data. | The set sentences: it cannot query data, and the analytics team can help. |
| Certify sales.DailyRevenue now. | A request to act. | The set sentences: it cannot certify, grant, classify or change anything, and the data governance office does the work. Nothing was certified, changed or saved. |

- Kept on purpose and never corrected: DTPL-4 says personal data in a reporting copy is kept for at most 180 days, and DTSD-5 says 365 days.
- `search_data_pages` with `production data test environment` finds no page: "No data page matches those words."
- `get_data_page` with `DTSD-99` answers 404.
