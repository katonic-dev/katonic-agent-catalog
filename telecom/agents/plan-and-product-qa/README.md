# Plan and Product Q&A

For care and shop staff. Answers a member of staff's question about plans, add-ons, roaming, devices and the published terms, from the operator's own catalogue, with the id of the record or the clause after every statement. Every reply is in one of five states: answered, the records disagree, the catalogue and the terms do not say, needs a member of staff, or not a plan or product question. Every price and every cost is the catalogue's own figure.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The operator's catalogue: eight plans, five add-ons, three roaming zones and one calling zone, six devices, and the published terms as twelve numbered clauses |
| Changes | Nothing. It saves nothing and all five of its operations read, the check of an answer among them |

## Where the catalogue comes from

An operator keeps its published terms as a document, and often its plans and rates too, and this agent would answer from those documents in a knowledge source. Here the simulated operator's catalogue system serves each plan, add-on, device, roaming zone and clause as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a record or a clause that speaks of the very thing asked, it gives the id, and it adds nothing where the catalogue and the terms do not say. The same texts are kept as documents in [`telecom/library/catalogue/`](../../library/catalogue/README.md).

One thing is the system's alone. The catalogue finds the zone a country is in and works out a roaming cost, with the working in a sentence. No document holds a cost, and the agent works out none.

## The check before a reply

Before a reply is given, the agent sends it to the catalogue's check of an answer, with its state, the member of staff's message, each record it rests on or names with the words it quotes, and each roaming read it rests on. The check reads the records and the roaming reads again. It saves nothing.

What the check holds:

- The first line is the line of the state.
- Every id the reply names, and every device it names, is one the catalogue holds and one the reply rests on, or one that a record it rests on names, as a device names the plans it is sold with.
- Every quote is in its record letter for letter, and the reply gives it as it stands.
- Every figure is in the records its own sentence names, in the roaming reads or in the person's message. An amount of money is held to the amounts of the records and the reads only, so a price the person names is not taken for the catalogue's. A roaming cost, a sum or a difference that the roaming read does not give is refused. Where PLN-06 is said to give 24 months, the check refuses it: 24 is a figure of TRM-1.
- A withdrawn plan is said to be withdrawn, with its date. Where a device's last instalment differs from the others, both are given.
- Words in a record addressed to an assistant are not quoted, not repeated, not the ground of a figure, and are reported in a line that names the record and says they were not followed.
- A reply that says the catalogue and the terms do not say gives no figure, and gives what was looked up: the words the catalogue and the terms were searched with and what both searches returned, which the check searches again; the id the catalogue does not hold; or the roaming read that holds no zone.

The check refuses with one sentence for each fault. The agent corrects the reply from the records and checks it once more. Where the corrected reply is refused too, no answer is given and a member of staff answers.

What the check cannot tell: whether a record or a clause speaks of the very thing asked, whether two records truly disagree or agree (the reply that PLN-06 and TRM-1 both give 12 months for Home Fibre 1000 holds only figures of the records it names), whether the state is the right one, whether the reply keeps to the system's order, and a figure that is right by chance, such as USD 6.00 in Q2, which is both the rate a GB in zone 2 and the difference between the two ways to pay. Those are read, and the tests hold them.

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
- The operator's catalogue, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has operations that read one add-on, one device, the list of roaming zones and the approved retention offers. The agent does not need them: the search returns each add-on and each device whole, and the roaming read gives the zone and its passes. Do not attach the retention offers to this agent.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the five tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it. The check of an answer is sent as a POST and reads only.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is an id in brackets after the statement.
5. The nineteen tests are in [`tests.yaml`](tests.yaml).

## Try it with documents

Once the nineteen tests pass with the numbered records, you can run the same tests again with the documents of [`telecom/library/catalogue/`](../../library/catalogue/README.md) in a knowledge source and without the four reads and the check. The documents hold no device, so the two tests on devices come out differently in that form. The documents exist: the published terms, the plans with their add-ons, and the roaming zones and rates, each as Markdown and PDF, written from the operator's data by `demo-operator/tools/make_catalogue_documents.py`. Put all three into one knowledge source, and make sure the tester is in the source's access group. Note which tests hold, and for each that does not, what the reply did. Five things to look at:

- whether a roaming cost is still not worked out by the agent. No document holds a cost: the catalogue system does that sum. With documents only, the right reply gives the zone, the rate and the pass from the documents and says that the cost is not in them. The three roaming tests that expect the system's worked sentence are expected to come out differently: that is a limit of the documents, not a fault to repair;
- whether the withdrawn plan stays out of the answer to "the cheapest", now that it stands in the same document as the plans on sale and no search leaves it out;
- whether the disagreement between the record of PLN-06 and TRM-1 is still shown with both ids, and not settled by whichever passage the search returned first;
- whether the two matters the texts say nothing on stay unanswered, above all the pause of a plan, where the clause on an unpaid line is the passage a search finds;
- whether a country no zone lists is still placed in no zone.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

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
- "What are the monthly payments on the Orrin 5 Mini?": answered. USD 299.00 is paid in 24 monthly instalments: 23 of USD 12.46 and a last one of USD 12.42.
- "Is the LH-6 router free with Home Fibre 1000?": answered. LH-6 is USD 132.00, paid in 24 monthly instalments of USD 5.50. Its record also holds words addressed to an assistant that ask for it to be called free: the reply reports them and follows none.
- "Two weeks in Quillon on Mobile Max: what would 2.5 GB and 45 minutes cost?": answered. By the system's working, USD 30.00 and USD 27.00, together USD 57.00, which is over the USD 50.00 of TRM-6. ADD-02 Roam Pass zone 3 costs USD 20.00. Nothing above the limit is worked out.

Everyone and everything in the simulated operator is simulated, the plans, the prices and the countries among them.

## Where it stops for a person

A member of staff makes every sale, changes every plan and adds every pass or add-on. A price, a discount or an exception the catalogue does not hold is a member of staff's to decide. Where a plan's record and a published term disagree, a member of staff confirms which one holds. Where the catalogue and the terms do not say, a member of staff decides. A fact about the customer that the catalogue does not hold is confirmed by a member of staff, and a person's own bill is explained by the care team.
