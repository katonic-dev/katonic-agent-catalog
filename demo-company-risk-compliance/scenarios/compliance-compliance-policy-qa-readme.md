# Note for README.md: Compliance Policy Q&A

Things to know

- `search_compliance_policies` searches the compliance policy pages, which are the clauses of the compliance policies, CPP-1.1 to CPP-5.4, and the guidance pages CPG-1 to CPG-5 together, and returns each matching page whole; `get_compliance_policy_page` reads one by its id. Neither compares two pages: CPP-2.1 and CPG-1 give different values for a gift to declare, on purpose, and no page speaks of a charity, a donation or a body outside the company.
