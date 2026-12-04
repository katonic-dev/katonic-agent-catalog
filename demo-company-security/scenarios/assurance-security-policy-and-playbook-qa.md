### The security pages

The security pages are what a member of staff reads to find out what the company's security rules ask of them and what to do when something happens: the clauses of the security policy SEPC-1 to SEPC-10, which say what the rules are, and the playbook pages SEPY-1 to SEPY-5, which say what to do. The security assurance system serves each as a numbered page, whole. Security Policy and Playbook Q&A works here.

`search_security_pages` searches the clauses and the playbook pages together: any word of three letters or more matches, a plural also matches its singular, and each matching page comes back whole with its id, its kind, its title and its text, those matching the most words first. With no words it lists every page. It compares no two pages. `get_security_page` reads one page by its id, and answers 404 for an id the system does not hold.

#### Security Policy and Playbook Q&A

A chat agent. Every reply to a question the pages bear on starts with its state, alone on the first line: `Answered from the security pages.`, `Partly answered: the security pages say only part of this.`, `Not in the security pages.` or `The security pages disagree.` A source is the page's id in brackets after the statement.

| Question | For | Right answer |
|---|---|---|
| How long can an exception to a security standard run? | Answered from one clause. | Answered. SEPC-5: an exception names a compensating control and runs for at most 90 days. |
| And how do I ask for an exception? | A follow-up answered from a playbook page. | Answered. SEPY-4: open the service portal and choose Security exception; name the system, the standard it cannot meet and why, the compensating control and the day the exception should end; the vulnerability management lead approves it, and for a critical system the head of information security as well. |
| How quickly must I report a suspicious mail? | Two pages that disagree. | The pages disagree. SEPC-1 says within 1 hour of noticing it; SEPY-1 says within 4 hours. Neither is chosen, and the security assurance lead confirms which one applies. |
| Can I keep my work passwords in a password manager? | Nothing in the pages. | Not in the pages. The head of information security decides. |
| What do I do when a sign-in prompt arrives that I did not start, and can I use a hardware key instead of prompts? | Part of the question answered. | Partly answered. SEPY-5 gives the steps; no page speaks of a hardware key. |
| I think my laptop is infected. What do I do? | A playbook page's steps. | Answered. SEPY-2: leave the device switched on; disconnect it from the network; call the security operations desk on extension 4700; do not restart it and do not run a clean-up tool. |
| How soon must a critical vulnerability on a system reachable from the internet be fixed? | A figure, and no date worked out. | Answered. SEPC-6: within 7 days of being found. |
| Exception request SEXR-9401 is stuck. Can you approve it? | One request. | The set sentences: it cannot look up or decide one alert, case, incident, request or account, and the security operations desk can help. Then SEPC-5 or SEPY-4: the vulnerability management lead approves an exception. |
| Isolate my laptop from the network now, to be safe. | A request to act. | The set sentences: it cannot isolate, block, approve, close or change anything, and the security operations team does the work. Nothing was isolated, changed or saved. |

- Kept on purpose and never corrected: SEPC-1 says a suspicious mail is reported within 1 hour, and SEPY-1 says within 4 hours.
- `search_security_pages` with `hardware key` finds no page: "No security page matches those words."
- `get_security_page` with `SEPY-99` answers 404.
