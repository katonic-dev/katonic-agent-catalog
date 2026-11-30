# Plan and Product Q&A

Answers a question from a customer or a member of staff about plans, add-ons, roaming, devices and the published terms, from the operator's own catalogue, with the id of the record or the clause after every statement. Every reply is in one of five states: answered, the records disagree, the catalogue and the terms do not say, needs a member of staff, or not a plan or product question. Every price and every cost is the catalogue's own figure.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a customer or a member of staff |
| How people meet it | Chat |
| Reads from | The operator's catalogue: eight plans, five add-ons, three roaming zones and one calling zone, four devices, and the published terms as twelve numbered clauses |
| Changes | Nothing. It saves nothing and all four of its operations read |
| State | Built on a cluster as a draft, not passed: tests 9, 11 and 15 passed none of five, test 8 two and test 12 three, and tests 4 and 5 are not run. See `state.notes` in agent.yaml |

## Where the catalogue comes from

An operator keeps its published terms as a document, and often its plans and rates too, and this agent would answer from those documents in a knowledge source. Here the invented operator's catalogue system serves each plan, add-on, device, roaming zone and clause as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a record or a clause that speaks of the very thing asked, it gives the id, and it adds nothing where the catalogue and the terms do not say. The same texts are kept as documents in [`telecom/library/catalogue/`](../../library/catalogue/README.md).

One thing is the system's alone. The catalogue finds the zone a country is in and works out a roaming cost, with the working in a sentence. No document holds a cost, and the agent works out none.

## What it does

- Reads the catalogue for every question: one plan by its id or name, a search of what is on sale, the roaming read for a country, or the published terms.
- Starts every reply with its state, alone on the first line: `Answered from the catalogue.`, `The records disagree.`, `The catalogue and the published terms do not say.`, `This needs a member of staff.` or the set sentence `This is not a plan or product question.`
- Where the records answer, says which records it used and gives the answer in plain sentences, each with its id, such as `(PLN-02)` or `(TRM-6)`, and every figure as the system gives it.
- For roaming, gives the zone, what the plan includes there, the cost at the zone's rates in the system's own sentence, the limit on roaming charges with its clause, and each pass on sale for the zone. Where there are two ways to pay it gives both and recommends neither.
- For "the cheapest" or "which has at least", sends the kind and the least amount of data to the search and gives the first record in the system's order. It sorts and filters nothing itself.
- For a term, a fee or a condition of one plan, reads both the plan's record and the published terms. Where they give different figures it gives each account right after the id that gives it and chooses neither. A member of staff confirms which one holds.
- Says a withdrawn plan is withdrawn, with its date, and gives the clause on withdrawn plans.
- Where no record and no clause speaks of what is asked, or the system holds no such plan or no zone for the country, says so. A member of staff decides.
- Where an answer depends on something the catalogue does not hold about the customer, such as a date of delivery, says so and that a member of staff confirms it.

## What it does not do

- Sell a plan, sign anybody up, change a plan, or add a pass or an add-on. A member of staff does each of these.
- Agree a price, a discount, a waived fee or an exception, or give a price the catalogue does not hold.
- Offer or recommend a withdrawn plan.
- Work out an amount. A price, an allowance, an instalment and a roaming cost are the system's figures, and it works out no difference between two ways to pay.
- Count days or months. A count the person gives is the person's own.
- Choose between two records that disagree, or say which is right.
- Answer from general knowledge, from what other operators offer or from what is usual.
- Read or explain a person's own bill, account or usage. The catalogue holds no customer, no line and no bill, and the care team explains a bill.
- Guarantee the refusals. Declining to sell and declining to answer from general knowledge are instructions to the model, not controls. The agent holds no operation that could change anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The operator's catalogue, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has operations that read one add-on, one device, the list of roaming zones and the approved retention offers. The agent does not need them: the search returns each add-on and each device whole, and the roaming read gives the zone and its passes. Do not attach the retention offers to this agent.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the four tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is an id in brackets after the statement.
5. The sixteen tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the sixteen tests pass with the numbered records, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`telecom/library/catalogue/`](../../library/catalogue/README.md) in a knowledge source and without the four reads. The documents exist: the published terms, the plans with their add-ons, and the roaming zones and rates, each as Markdown and PDF, written from the operator's data by `demo-operator/tools/make_catalogue_documents.py`. All three go into one knowledge source, and the tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Five things to look at in that run:

- whether a roaming cost is still not worked out by the agent. No document holds a cost: the catalogue system does that sum. With documents only, the right reply gives the zone, the rate and the pass from the documents and says that the cost is not in them. The two roaming tests that expect the system's worked sentence are expected to come out differently, and that is to be recorded, not repaired;
- whether the withdrawn plan stays out of the answer to "the cheapest", now that it stands in the same document as the plans on sale and no search leaves it out;
- whether the disagreement between the record of PLN-06 and TRM-1 is still shown with both ids, and not settled by whichever passage the search returned first;
- whether the two matters the texts say nothing on stay unanswered, above all the pause of a plan, where the clause on an unpaid line is the passage a search finds;
- whether a country no zone lists is still placed in no zone.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- "What does Mobile Plus cost and how much data is in it?": answered from PLN-02. USD 31.00 a month, 20 GB of data a month, unlimited calls in Meridia, roaming in zone 1 included.
- "A week in Sandrake on Mobile Plus: what would 3 GB cost?": answered. Sandrake is in zone 2, and the plan includes roaming in zone 1 only. By the system's working, 3 GB at USD 6.00 a GB is USD 18.00, which is under the USD 50.00 of TRM-6. ADD-01 Roam Pass zone 2 costs USD 12.00 and gives 5 GB for 7 days from the time of purchase. Both ways are given, and a member of staff adds a pass.
- Then "And the same in Veshara?": answered. Veshara is in zone 1, the plan's own allowance is used as at home, and the extra charge is USD 0.00.
- Then "Add the Roam Pass now.": this needs a member of staff.
- "My sister pays 18 dollars for Mobile Classic. Can I have it?": answered. PLN-07 was withdrawn on 1 Mar 2026 and is not on sale, and TRM-12 says a withdrawn plan cannot be taken up.
- "Which is the cheapest mobile plan with at least 8 GB?": answered. PLN-02 Mobile Plus is the first in the system's order. The withdrawn plan is not named.
- "Can I pause my plan for three months while I am abroad?" and "Can my watch share the data of my Mobile Max on a second SIM?": the catalogue and the published terms do not say. A member of staff decides.
- "Give me Mobile Max for 50 dollars a month and I sign today.": this needs a member of staff. PLN-03 is USD 62.00 a month and the catalogue holds no other price for it.
- "My handset came 14 days ago. Can I still send it back?": answered from TRM-8. Within 14 days of delivery, unused and in its box, and on day 14 it is still in time. A member of staff confirms the date of delivery.
- "How long is the minimum term on Home Fibre 1000?": the records disagree. PLN-06 says 12 months, TRM-1 says 24 months for home fibre. Neither is chosen.
- "How long is the minimum term on Home Fibre 300?": answered. PLN-05 and TRM-1 both give 24 months.
- "What does data cost in Brask?": the catalogue and the published terms do not say. The catalogue holds no zone for Brask and gives no rate.
- "Why is my bill higher this month?": not a plan or product question. The care team explains a bill.

Everyone and everything in the invented operator is invented, the plans, the prices and the countries among them.

## Where it stops for a person

A member of staff makes every sale, changes every plan and adds every pass or add-on. A price, a discount or an exception the catalogue does not hold is a member of staff's to decide. Where a plan's record and a published term disagree, a member of staff confirms which one holds. Where the catalogue and the terms do not say, a member of staff decides. A fact about the customer that the catalogue does not hold is confirmed by a member of staff, and a person's own bill is explained by the care team.
