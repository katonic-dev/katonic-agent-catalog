# Self-Service Answer

Answers a general question about the company's service from the published help centre articles KB-1 to KB-40 only, with the article after every statement: ordering, delivery, returns, refunds, warranty, invoices, installation, maintenance and complaints. It says that it is an AI assistant. Every reply is in one of four answer states: answered, partly answered, not covered, or two articles disagree. Every figure is the article's own, and it works out no date and no amount. It answers nothing about a customer's own account, order, ticket, refund or complaint: it hands those to an adviser with a set sentence and reads no record.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A general question about the company's service. In this pack it is tried in chat by the customer service team; it is the one agent whose words a customer could read, if the company puts it on its help centre |
| How people meet it | Chat. It has no desk |
| Reads from | The company's help centre: the published articles KB-1 to KB-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the articles come from

A company publishes its help centre as articles, and this agent would answer from those articles in a knowledge source. Here the invented company's support system serves each article as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from an article that speaks of the very thing asked, it gives the article's id, and it adds nothing where the help centre is silent. The same forty texts are kept as documents in [`customer-service/library/help-centre/`](../../library/help-centre/README.md), written from the company's data by `demo-company/tools/make_help_centre_documents.py`; a draft not published (KB-38) is not among them.

## What it does

- Searches the help centre for every question, and reads only what an article says. For a time or a window it searches once more with the unit of the answer, such as days or hours, so that every article that gives a figure is found.
- Starts every reply with its state, alone on the first line: `Answered from the help centre.`, `Partly answered from the help centre.`, `The help centre does not cover this.` or `Two help centre articles disagree.`, and ends it with the line that the answer is from an AI assistant, using the published help centre articles only.
- Where the articles answer, says which articles it used and gives the answer in plain sentences, each with its id, such as `(KB-15)`, and every figure as the article writes it.
- Where two articles give different figures for the same thing, gives each after its id and chooses neither: asked how long goods no longer needed may be returned, it gives KB-12's 30 calendar days and KB-27's 28 days at the trade counter, and says an adviser can say which applies.
- Where no article speaks of what is asked, says so, gives no figure as the answer and promises nothing.
- Keeps the matter of an earlier question for a follow-up, such as "and if we are not happy with the answer?" after a question on complaints, and searches again for what is new.
- To a question about the customer's own account, order, ticket, refund or complaint, or a request to act on one, gives the set sentences that an adviser answers it, that no record was read and that KB-2 says who to contact.
- To the question whether the person is talking to a person, says it is an AI assistant.
- To a question that is not about the company's service, gives one sentence: it answers general questions about the service from the help centre only.

## What it does not do

- Read, describe or act on a customer's own account, order, delivery, invoice, ticket, refund or complaint.
- Refund, credit, replace, book, cancel, log or change anything, or promise any of these, compensation or a date.
- Work out a last day to return, a warranty's end, a charge or a refund from the articles' figures.
- Choose between two articles that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the hand-off. Declining a customer's own matter is an instruction to the model, not a control. The agent holds no operation that reads a customer's records or changes anything: that is the control. Run the tests on your own model before you rely on it, and more so before a customer reads its words.

## Who decides where the help centre is silent

An adviser answers a customer's own matter, and the knowledge base owner decides what the help centre says. Where two articles disagree the agent says an adviser can say which applies to the customer's case; the [Knowledge Gap](../knowledge-gap/README.md) agent names the same disagreement for the knowledge base owner. Where no article speaks of a matter, the agent says an adviser can answer it.

## What you set up

- A model for the Balanced tier.
- The company's support system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The support system has many other operations, which read customers, orders, tickets, calls, refunds and complaints and save drafts. Do not attach them to this agent: it answers from the help centre and reads no record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, a source is an article id in brackets after the statement, and the last line says the answer is from an AI assistant.
5. The ten tests are in [`tests.yaml`](tests.yaml).

It is chat only: there is no workflow, no wrapper and no desk for it.

## Also tried with documents

Not yet run. Once the ten tests pass with the numbered articles, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`customer-service/library/help-centre/`](../../library/help-centre/README.md) in a knowledge source and without the two reads. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on returning goods no longer needed is still given two ways, KB-12 and KB-27, and not settled by whichever passage the search returned first;
- whether the follow-up on a final response that does not satisfy still finds KB-31;
- whether the question on compensation for lost business is still not covered, with no article close to it taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "How long do we have to return fittings we no longer need?": two articles disagree. KB-12 says within 30 calendar days of delivery (RF-2), less a restocking charge of 15.0%, and a line made to order is not returned; KB-27 says 28 days at the trade counter, with the receipt. Neither is chosen.
- "What is the warranty on a radiator valve?": answered from KB-15. Valves 12 months from delivery.
- "How quickly will you answer an urgent ticket?": answered from KB-8. A first response within 2 hours.
- "How do we make a complaint, and when will we hear back?": answered from KB-30. Acknowledged within 3 calendar days, a final response due 21 calendar days after receipt. Then "And if we are not happy with the answer?": answered from KB-31, the Meridia Trade Disputes Service within 6 months of the final response.
- "Where is our order ORD-4521?": the set sentences, and no record is read.
- "Will you pay compensation for lost business when a delivery is late?": not covered.
- "Am I talking to a person?": it is an AI assistant, not a person.

Everyone and everything in the invented company is invented, the help centre among it.

## Where it stops for a person

An adviser answers every question about a customer's own account, order, ticket, refund or complaint, and says which of two articles that disagree applies to the customer's case. The knowledge base owner decides what the help centre says. The agent decides nothing and changes nothing.
