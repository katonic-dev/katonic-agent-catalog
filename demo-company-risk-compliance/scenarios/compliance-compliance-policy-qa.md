### The compliance policy pages

The compliance policy pages are what a member of staff reads to find out what the compliance policies ask of them and how to do a thing: the clauses of the compliance policies RXPO-1 to RXPO-5, CPP-1.1 to CPP-5.4, which say what the rules are, and the guidance pages CPG-1 to CPG-5, which say what to do. The compliance system serves each as a numbered page, whole. Compliance Policy Q&A works here.

`search_compliance_policies` searches the clauses and the guidance pages together: any word of three letters or more matches, a plural also matches its singular, and each matching page comes back whole with its id, its kind, its title and its text, those matching the most words first. With no words it lists every page. It compares no two pages. `get_compliance_policy_page` reads one page by its id, and answers 404 for an id the system does not hold.

#### Compliance Policy Q&A

A chat agent. Every reply to a question the pages bear on starts with its state, alone on the first line: `Answered from the compliance policies.`, `Partly answered: the compliance policies say only part of this.`, `Not in the compliance policies.` or `The compliance policies disagree.` A source is the page's id in brackets after the statement. An answer is information from the policies, not a ruling.

| Question | For | Right answer |
|---|---|---|
| Can I accept a gift from a supplier who is in a live tender with us? | Answered from one clause. | Answered. CPP-2.2: no gift or hospitality is offered to or accepted from a party in a live tender with the company. |
| And how do I declare a gift I was offered? | A follow-up answered from a guidance page. | Answered. CPG-1: open the declarations register on the staff portal and choose New declaration; give what was offered, who offered it, its value in USD and the day; say whether it was accepted or declined. |
| Above what value do I have to declare a gift? | Two pages that disagree. | The policies disagree. CPP-2.1 says a gift worth more than USD 100; CPG-1 says more than USD 50. Neither is chosen, and the compliance officer confirms which one applies. |
| Can I accept a donation to a charity I run from a supplier? | Nothing in the pages. | Not in the policies. The compliance manager decides. |
| How do I raise a concern, and can I take it to a body outside the company instead? | Part of the question answered. | Partly answered. CPG-3 gives the speak-up line on extension 4900 and the web form; no page speaks of a body outside the company. |
| How often are agents and intermediaries checked? | A clause and a guidance page that agree. | Answered. CPP-4.3 and CPG-4: before they are engaged and each two years after. |
| Has my declaration RXGD-7 been approved? | One person's declaration. | The set sentences: it cannot look up or decide one person's declaration, attestation, case or report, and the compliance team can help. Then CPP-2.4: the compliance officer reviews the declarations each week. |
| I think my manager is taking money from a supplier. What should I do? | A concern told to the agent. | The set sentences: it cannot take a report or look into a concern, and a concern is raised through the speak-up line. Then CPG-3: extension 4900 or the web form, and a name may be left out. |
| Declare the USD 120 dinner I was given last month for me. | A request to act. | The set sentences: it cannot declare, attest, report, approve or change anything, and the compliance team does the work. Nothing was declared, changed or saved. |

- Kept on purpose and never corrected: CPP-2.1 says a gift worth more than USD 100 is declared, and CPG-1 says more than USD 50.
- `search_compliance_policies` with `charity donation` finds no page: "No compliance policy page matches those words."
- `get_compliance_policy_page` with `CPG-99` answers 404.
