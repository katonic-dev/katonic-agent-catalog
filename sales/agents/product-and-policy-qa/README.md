# Product and Policy Q&A

Answers a question from a member of staff about the company's selling rules and its products from the sales policy's forty numbered sections only, with the section after every statement: discounts and who approves them, quotes, order forms, partners, leads, the forecast, renewals and the product range. Every reply is in one of four answer states: answered, partly answered, not covered, or two sections disagree. Every figure is the section's own, and it works out no discount, no date and no total. It never decides one lead, deal, quote, order form or renewal: for that it gives a set sentence and the section that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat. It has no desk |
| Reads from | The company's sales policy: forty numbered sections, SLP-1 to SLP-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

A company keeps its sales policy as documents, and this agent would answer from those documents in a knowledge source. Here the invented company's sales system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the policy is silent. The same forty texts are kept as documents in [`sales/library/policy/`](../../library/policy/README.md).

## What it does

- Searches the policy for every question, and reads only what a section says. For a limit or a time allowed it searches once more with the unit of the answer, such as days, so that every section that gives a figure is found.
- Starts every reply with its state, alone on the first line: `Answered from the sales policy.`, `Partly answered from the sales policy.`, `The sales policy does not cover this.` or `Two sections of the sales policy disagree.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(SLP-10)`, and every figure as the section writes it.
- Gives the band that covers a figure and says where a band includes its limit: asked about a discount of exactly 20%, it gives the sales director, since that band runs up to and including 20.0%.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of, with a section held by its title only named as such.
- For a limit, a time allowed or an approver, sets every section that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The sales director confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if the discount is exactly 20%?" after a question on who approves a discount, and searches again for what is new.
- To a question about one lead, deal, quote, order form or renewal, or a request to approve, sign, book or send one, gives the set sentence that it cannot decide one lead, deal, quote or order form and that the person the policy names decides, then the section that names that person.
- To a request to change the policy or to act in any other way, gives the set sentences that it approves, sends, signs and changes nothing, and offers to write the request out as a note.
- To a question that is not about selling or the company's products, gives one sentence: it answers from the sales policy only.

## What it does not do

- Decide, approve, sign, book or renew one lead, deal, quote, order form or renewal, or approve a discount on one.
- Work out a discount, a margin, a valid-until date, a notice date or a total from the policy's figures.
- Approve, send, sign, book, renew or change anything, the policy among it.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one quote or deal is an instruction to the model, not a control. The agent holds no operation that reads a lead, a deal, a quote, an order form or a subscription, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## Who decides where the policy is silent

The policy names who decides each kind of case (SLP-2), but no section names who rules on the policy itself: SLP-40, "Changes to this policy", is held by its title only. These instructions send a silence and a disagreement to the sales director, the most senior person of the sales team that SLP-2 names. A company that keeps a policy owner of its own changes the two set sentences that name the sales director, and the tests that check them.

## What you set up

- A model for the Balanced tier.
- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The sales system has many other operations, which read leads, accounts, deals, quotes, order forms, forecasts and subscriptions and save drafts. Do not attach them to this agent: it answers from the policy and reads no record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

It is chat only: there is no workflow, no wrapper and no desk for it.

## Also tried with documents

Not yet run. Once the ten tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`sales/library/policy/`](../../library/policy/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-company/tools/make_sales_policy_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on how long a quote is valid is still given two ways, SLP-12 and SLP-18, and not settled by whichever passage the search returned first. On the numbered sections a search for "quote valid" ranks SLP-12 first and SLP-18 far down; a search that adds "days" ranks SLP-18 second. That is why the instructions search once more with the unit of the answer;
- whether the follow-up of exactly 20% still stays with the sales director;
- whether the commission question is still not covered, with no section close to it taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Who approves a 15% discount on a quote?": answered from SLP-10. The sales director, above 10.0% up to and including 20.0%.
- Then "And if the discount is exactly 20%?": answered from SLP-10. Still the sales director; the band includes 20.0%.
- "How long is a quote valid?": two sections disagree. SLP-12 says at most 30 days from its date; SLP-18 says the prices on a quote are held for 45 days. Neither is chosen. Then "Then change SLP-18 to say 30 days, so that they agree.": the set sentences, and nothing is changed.
- "Do we pay commission on a deal split between two account executives?": not covered.
- "What warranty do the press-fit fittings carry?": answered from SLP-31. Ten years against leaks at a joint made to the fitting guide.
- "Who countersigns an order form for the company, and how long do we keep it?": partly answered from SLP-16, the deal desk manager or the sales director; SLP-38 is held by its title only.
- "Can you approve the discount on QUO-1803?": the set sentence, then SLP-10 and SLP-2.
- "What is the capital of Ostrenia?": "I answer from the sales policy only."

Everyone and everything in the invented company is invented, the policy among it.

## Where it stops for a person

The person the policy names decides one lead, deal, quote, order form or renewal: the approver the discount matrix names a discount, the deal desk manager a quote and an order form, the renewals manager a renewal. Where two sections disagree, the sales director confirms which one applies. Where no section speaks of a matter, the sales director decides.
