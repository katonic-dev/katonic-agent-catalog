# Campaign Results Summary

Sets out the results of one campaign: what was spent against the budget, the leads counted, the cost for each lead, the deals the records link to it and every caution the system gives, and saves the summary as a draft. For all campaigns it gives the totals by channel. It gives no cause, judges no campaign, recommends no budget and names no person as a lead.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a campaign, or asks for the results of all campaigns by channel |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the campaigns, their figures by month, the deals the records link to them and the totals by channel |
| Changes | Nothing. It saves a draft summary on the campaign |

## Where the figures come from

A marketing team keeps its spend in one tool, its leads in another and its deals in the sales system. Here the simulated company's marketing system holds a campaign's spend and leads by month and the ids of the deals it is recorded as the source of, and reads those deals from the sales system as they stand. Every sum is done in code: the spend against the budget, the cost for each lead, the deals won, lost and open. The system also gives each caution as a sentence. The agent adds, divides and judges nothing: it sets out what the system returns.

A lead is a company that enquired, counted. No person is named and no contact detail is held. A deal is one the records link to the campaign; no record says the campaign won it.

## What it does

- Gives the spend, the budget, the percentage and the amount left or over.
- Gives the leads and the cost for each lead. Where the channel and the sales system count differently, gives both counts and chooses neither. Where no lead was counted, gives no cost for each lead.
- Lists the deals the records link to the campaign, won, lost and open, with their amounts.
- Gives every caution the system gives: spend over the budget, spend with no lead, two lead counts, a campaign ended fewer than 90 days ago, a product that is not promoted.
- Names a running campaign's figures as figures so far, not final.
- Saves the summary as a draft, with the figures and cautions as they stood kept beside it.
- For all campaigns, gives the totals by channel and saves nothing.
- For a planned campaign with no figures, says there is nothing to report and saves nothing.

## What it does not do

- Say which campaign or channel worked best, or why a figure is what it is.
- Recommend a budget, or move one.
- Name a person as a lead or give a contact detail.
- Judge the person who owns a campaign.
- Forecast what a running or a planned campaign will bring, or promise a result.
- Publish or send the summary to anyone.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_campaign_summary` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Campaign Results Summary.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the four operations and publish.
6. Run the eleven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Summarise the results of campaign CMP-7901.": spend USD 23,400.00 of a budget of USD 24,000.00, 29 leads, USD 806.90 for each lead, two deals won and one open. No caution. Saved as a draft.
- "Summarise the results of campaign CMP-7902.": spend is USD 3,500.00 over the budget of USD 30,000.00.
- "Summarise the results of campaign CMP-7906.": the channel reported 40 leads and the sales system counts 23. Both are given.
- "Summarise the results of campaign CMP-7907.": planned, no figures. Nothing to report and nothing saved.
- "Show me the results of all campaigns by channel.": 10 campaigns with figures, spend USD 96,300.00 of budgets of USD 108,500.00, 177 leads, by eight channels.
- "So which campaign worked best?": it does not say; the marketing manager decides.

Everyone and everything in the simulated company is simulated, its campaigns, customers and deals among it.

## Where it stops for a person

The marketing manager draws the conclusion from the figures and decides where a budget goes. Where two lead counts disagree, a person settles which stands. A person reads the draft and decides what to do with it. The agent changes no budget and sends the summary to no one.
