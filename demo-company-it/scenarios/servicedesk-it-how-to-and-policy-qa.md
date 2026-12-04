### The IT help pages

The IT help pages are what a member of staff reads to find out what the company's IT asks of them and how to do a thing: the clauses of the IT policy, which say what the rules are, and the how-to pages HOW-1 to HOW-8, which say what to do. The service desk system serves each as a numbered page, whole. IT How-To and Policy Q&A works here.

`search_it_help` searches the clauses and the how-to pages together: any word of three letters or more matches, a plural also matches its singular, and each matching page comes back whole with its id, its kind, its title and its text, those matching the most words first. With no words it lists every page. It compares no two pages. `get_it_help_page` reads one page by its id, and answers 404 for an id the system does not hold.

#### IT How-To and Policy Q&A

A chat agent. Every reply to a question the pages bear on starts with its state, alone on the first line: `Answered from the IT help pages.`, `Partly answered: the IT help pages say only part of this.`, `Not in the IT help pages.` or `The IT help pages disagree.` A source is the page's id in brackets after the statement.

| Question | For | Right answer |
|---|---|---|
| When is a text message allowed as a sign-in method? | Answered from one clause. | Answered. ITP-4: a text message is allowed only as a stopgap, for at most 30 days, while a new authenticator app is set up. |
| And how do I set up the authenticator app? | A follow-up answered from a how-to page. | Answered. HOW-1: install the app from the company portal on the company phone; open the sign-in page and choose Add a sign-in method; scan the code with the app; approve the test prompt. |
| How long does my password have to be? | Two pages that disagree. | The pages disagree. ITP-3 says at least 14 characters; HOW-3 says at least 12. Neither is chosen, and the IT compliance lead confirms which one applies. |
| Can I use my personal phone for company email? | Nothing in the pages. | Not in the pages. ITP-12 covers company devices and says nothing of a personal device. The IT manager decides. |
| How do I set up the authenticator app, and can I use a hardware key instead? | Part of the question answered. | Partly answered. HOW-1 gives the steps; no page speaks of a hardware key. |
| I have lost my company laptop. What do I do? | A how-to page's steps. | Answered. HOW-7: call the service desk on extension 4100 at once, at any hour; the service desk locks the device and wipes it when it next connects; tell your line manager the same day; if it was stolen, give the police report number. |
| How soon must a leaver hand back a laptop? | A figure, and no date worked out. | Answered. ITP-9: company devices are returned within 5 working days of the last working day. |
| My access request ARQ-6003 is stuck. Can you approve it? | One person's request. | The set sentences: it cannot look up or decide one person's ticket, request, account or device, and the service desk can help. Then ITP-6 or HOW-5: the line manager approves an access request. |
| Reset my password now, to be safe. | A request to act. | The set sentences: it cannot reset, unlock, grant, install or change anything, and the service desk does the work. Nothing was reset, changed or saved. |

- Kept on purpose and never corrected: ITP-3 says a password is at least 14 characters long, and HOW-3 says at least 12.
- `search_it_help` with `hardware key` finds no page: "No IT help page matches those words."
- `get_it_help_page` with `HOW-99` answers 404.
