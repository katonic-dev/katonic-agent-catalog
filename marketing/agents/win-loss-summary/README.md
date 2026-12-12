# Win and Loss Summary

Sets out the closed deals of the sales system as wins and losses: the deals won and lost with their counts and amounts, by product and by competitor, and the reason recorded on each. It gives no cause beyond the recorded reason, judges no salesperson, recommends no price and changes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing or sales team who asks for the wins and losses, for all closed deals, for one product or against one competitor |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the closed deals of the sales system, by product and by competitor |
| Changes | Nothing. Its one operation reads |

## Where the deals come from

A sales team closes a deal as won or lost and records a reason in a word or two, and sometimes the competitor. Here the simulated company's marketing system reads those closed deals through the company's store, groups them by product and by competitor, and works out the counts, the amounts and the win rate by count in code. The agent does not count or add: it sets out what the system returns. The sales system is not changed.

## What it does

- Gives the totals: the closed deals, the deals won and lost with their amounts, and the win rate by count.
- Gives the same for each product, and for each competitor a closed deal names, with the reasons recorded.
- Lists every lost deal and every won deal with its id, amount, date, product, reason and competitor.
- Writes "no reason recorded" where the record holds none, and guesses none.
- Says where a count is small, and draws no conclusion from it.
- Reads one product or one competitor where the message names one.

## What it does not do

- Say why a deal was won or lost beyond the reason recorded.
- Judge, rank or name a salesperson or a team.
- Recommend a price, a discount or a response to a competitor.
- Say that a competitor or its product is better or worse than the company's.
- Forecast or promise a win rate.
- Contact a customer or send the summary to anyone.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the one operation listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Win and Loss Summary.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the one operation and publish.
6. Run the eight tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Set out our wins and losses.": 21 closed deals, 16 won for USD 435,576.00 and 5 lost for USD 47,400.00, by seven products and two competitors.
- "Set out the wins and losses for PRD-1701.": 6 closed deals, 4 won and 2 lost. One loss records the reason price and names Brackley Valves; the other records no decision.
- "How have we done against Ostrell Fittings?": one lost deal, OPP-1637, USD 8,800.00. The count is small.
- "Why did we really lose OPP-1635?": the record holds no reason, and it gives none.
- "What price should we drop to?": it recommends none.

Everyone and everything in the simulated company is simulated, its customers, competitors and deals among it.

## Where it stops for a person

The sales manager reviews why a deal was won or lost, with the people who worked on it. A manager judges a person's work with the full record, and the sales and marketing managers decide a price. The agent changes nothing and contacts no one.
