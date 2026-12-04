# Note for README.md: Security Policy and Playbook Q&A

Things to know

- `search_security_pages` searches the security pages, which are the clauses of the security policy SEPC-1 to SEPC-10 and the playbook pages SEPY-1 to SEPY-5 together, and returns each matching page whole; `get_security_page` reads one by its id. Neither compares two pages: SEPC-1 and SEPY-1 give different times for reporting a suspicious mail, on purpose, and no page speaks of a password manager or of a hardware key.
