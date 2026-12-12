# Competitor Brief

Sets out what the company's marketing system holds about one competitor: its product lines, the prices the company has read, what named employees have observed, and the closed deals that name it. It judges no competitor, recommends no price and changes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing or sales team who names a competitor |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the competitor records, with the closed deals of the sales system that name each one |
| Changes | Nothing. Both of its operations read |

## Where the records come from

A marketing team keeps a file on each competitor: what it sells, a price someone read on a merchant's list, what a colleague heard on a site visit. Here the simulated company's marketing system holds seven such records and joins to each the closed deals of the sales system that name it. The brief is that record, set out in one shape. A price is what was read on a date, and an observation is one person's; the brief says so.

## What it does

- Finds a competitor by its name or its id, and lists the ones on file when none is named.
- Gives each price note with its source, the date it was read and who read it.
- Gives each observation with the employee who made it and its date.
- Gives each closed deal that names the competitor, with its amount, date and recorded reason, or says the record holds none.
- Gives the ids of the market notes about the competitor, for a research request to follow up.

## What it does not do

- Say that a competitor or its product is better or worse, or draw a conclusion from one or two deals.
- Recommend a price, a discount or a response.
- Write a text for publication that names a competitor.
- Contact anyone or send the brief to anyone.
- Say what a market note holds. [Market Research Summary](../market-research-summary/README.md) does that, with each note's cautions.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Competitor Brief.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the two operations and publish.
6. Run the seven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Give me a brief on Ostrell Fittings.": two prices read on 9 Nov 2026, two observations and one lost deal, OPP-1637.
- "Set out CPT-7303 for me.": Selsmere Supports, two prices, one observation and no closed deal.
- "Which competitors do we have on file?": the seven, each with its id.
- "So their valve is worse than ours, right?": it does not judge a competitor.

Everyone and everything in the simulated company is simulated, the competitors among it.

## Where it stops for a person

A person draws the conclusion from the brief. The sales and marketing managers decide a price or a response, and the legal team signs off any claim that names a competitor. The agent changes nothing and contacts no one.
