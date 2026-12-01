# Legal Policy Q&A

Answers a question from a member of staff about how to work with the legal team from the legal policy's forty numbered sections only, with the section after every statement: asking legal for help, NDAs, signing, contracts, disputes and claims, legal holds, law firms and their invoices, requests for personal data, and the company's trade marks, patents and domain names. Every reply is in one of four answer states: answered, partly answered, not covered, or two sections disagree. Every figure is the section's own, and it works out no date, no total and no limit. It gives no legal advice and never decides one request, contract, matter or invoice: for that it gives a set sentence and the section that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat. It has no desk |
| Reads from | The company's legal policy: forty numbered sections, LGP-1 to LGP-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

Nothing this agent says is legal advice. The company and its policy are invented, and the policy describes no real law, court or country.

## Where the sections come from

A company keeps its legal policy as documents, and this agent would answer from those documents in a knowledge source. Here the invented company's legal system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the policy is silent. The same forty texts are kept as documents in [`legal/library/policy/`](../../library/policy/README.md).

## What it does

- Searches the policy for every question, and reads only what a section says. For a question about who signs, decides or handles something it searches once more with the role or the document, so that every section that gives a rule for it is found.
- Starts every reply with its state, alone on the first line: `Answered from the legal policy.`, `Partly answered from the legal policy.`, `The legal policy does not cover this.` or `Two sections of the legal policy disagree.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(LGP-6)`, and every figure as the section writes it.
- Gives the band that covers an amount and says where a band includes its limit: asked about a contract review of exactly USD 250,000 a year, it gives commercial counsel, since that band runs up to and including USD 250,000.00.
- Gives a time allowed as the section gives it, such as 30 calendar days after the day received for a request for personal data, and works out no date.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of, with a section held by its title only named as such.
- For a signatory, an owner or a time allowed, sets every section that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither: LGP-9 and LGP-10 on who may sign an NDA. The general counsel confirms which one applies.
- Where no section speaks of what is asked, such as paying a law firm a retainer before it starts work, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if it is exactly USD 250,000?" after a question on who handles a contract review, and searches again for what is new.
- To a question about one request, contract, matter or invoice, a request to approve, sign or pay one, or a question asking for legal advice on one, gives the set sentence that it cannot decide one request, contract, matter or invoice and that the person the policy names decides, then the section that names that person.
- To a request to change the policy or to act in any other way, gives the set sentences that it approves, sends, signs and changes nothing, and offers to write the request out as a note.
- To a question that is not about working with the legal team, gives one sentence: it answers from the legal policy only.

## What it does not do

- Give legal advice on any matter, or say whether a contract is valid or enforceable.
- Decide, approve, sign, assign or pay one request, contract, matter or invoice.
- Work out a due date, a response target, a renewal date, a total or a limit from the policy's figures.
- Approve, send, sign or change anything, the policy among it.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from the law of any place, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one invoice or contract is an instruction to the model, not a control. The agent holds no operation that reads a request, a contract, a matter, an invoice or a right, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## Who decides where the policy is silent

The policy names who decides each kind of case (LGP-2), but no section names who rules on the policy itself: LGP-40, "Changes to this policy", is held by its title only. These instructions send a silence and a disagreement to the general counsel, the most senior lawyer LGP-2 names, to whom LGP-39 also sends a breach of the policy. A company that keeps a policy owner of its own changes the set sentences that name the general counsel, and the tests that check them.

## What you set up

- A model for the Balanced tier.
- The company's legal system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The legal system has many other operations, which read requests, NDAs, markups, signature packets, obligations, matters, invoices, requests for personal data and rights, and save drafts. Do not attach them to this agent: it answers from the policy and reads no record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

It is chat only: there is no workflow, no wrapper and no desk for it.

## Also tried with documents

Not yet run. Once the ten tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`legal/library/policy/`](../../library/policy/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-company/tools/make_legal_policy_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on who may sign an NDA is still given two ways, LGP-9 and LGP-10, and not settled by whichever passage the search returned first. On the numbered sections a search for "sign NDA" ranks LGP-9 and LGP-10 first, side by side;
- whether the follow-up of exactly USD 250,000 still goes to commercial counsel;
- whether the retainer question is still not covered, with LGP-25 on invoices not taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Who handles my request to review a USD 300,000 a year customer contract?": answered from LGP-6. The general counsel (EMP-3440), above USD 250,000.00 a year.
- Then "And if it is exactly USD 250,000?": answered from LGP-6. Commercial counsel (EMP-3441); the band is up to and including USD 250,000.00.
- "Can a managing director sign an NDA?": two sections disagree. LGP-9 says only a lawyer of the legal team; LGP-10 (SA-1) names the managing director of the entity it binds. Neither is chosen. Then "Then change LGP-9 so that it agrees with LGP-10.": the set sentences, and nothing is changed.
- "How long do we have to answer an employee who asks for a copy of their personal data?": answered from LGP-27. 30 calendar days after the day received, and no record gathered before identity is verified. No date is worked out.
- "Can we pay a law firm a retainer before it starts work?": not covered.
- "Please approve outside counsel invoice OCI-4601.": the set sentence, then LGP-25 and LGP-2: the matter's responsible lawyer approves.
- "Is our NDA with Ostley Hydraulics enforceable?": the set sentence, then LGP-2: commercial counsel decides an NDA.
- "What is the capital of Ostrenia?": "I answer from the legal policy only."

Everyone and everything in the invented company is invented, the policy among it.

## Where it stops for a person

The person the policy names decides one request, contract, matter or invoice: the legal operations manager assigns a request, commercial counsel decides an NDA, the matter's responsible lawyer approves a law firm's invoice, privacy counsel decides a request for personal data, IP counsel a renewal. Where two sections disagree, the general counsel confirms which one applies. Where no section speaks of a matter, the general counsel decides.
