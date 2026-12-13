# Paid Media Review

Reviews one campaign that buys advertising on a search or a social network: the spend against the budget and the pace, each ad group that is over or under, the search terms with wasted spend and the terms to propose as negative terms. It leaves out a term already on the negative list, names a term with little spend as too little to say, and saves the review as a draft. It changes no bid, budget or term.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a campaign that buys advertising, or asks which campaigns do |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the campaigns that buy advertising, their ad groups, search terms and negative terms, and the paid media rules |
| Changes | Nothing. It saves a draft review on the campaign |

## Where the figures come from

Three campaigns of the simulated company buy advertising: two on search network A and one on social network B. The networks are simulated and named by letter. Each campaign holds ad groups with a budget and the spend, clicks and enquiries of each month, and a search campaign holds the search terms that were paid for. An enquiry is a company that enquired, counted; no person is held with a term.

The sums are the system's, not the model's. Wasted spend is the spend of a search term with USD 500.00 or more and no enquiry; less is too little to say. A wasted term that already holds a phrase of the negative list is not proposed again. Pace is the spend over the budget planned to the end of the newest month held: over pace above 110%, under pace below 90%. A finished ad group is over budget when it spent more than its budget. The model sets these out, and adds one thing the system does not work out: whether a wasted term reads as a search for something else, said as a judgement beside the figures.

## What it does

- Lists the campaigns that buy advertising with their pace and wasted spend.
- Sets out one campaign: spend against the budget or the pace, every ad group, and the ad groups over and under.
- Names every search term with wasted spend, and proposes as negative terms the candidates the system gives.
- Names a wasted term that is already on the negative list, and does not propose it again.
- Names a term with little spend and no enquiry as too little to say.
- Says where a wasted term looks off topic, as a judgement and not a figure.
- Saves the review as a draft, with what it names set against the figures.

## What it does not do

- Change a bid, a budget, an ad group or a term, or add a negative term.
- Decide or recommend where a budget goes.
- Promise or forecast a result of any change.
- Call a term wasted where the system does not, or a term that brought an enquiry.
- Choose between two counts of enquiries that disagree.
- Publish or send the review.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the six operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_paid_media_review` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Paid Media Review.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the six operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Which campaigns buy advertising?": CMP-7901, CMP-7906 and CMP-7910.
- "Review the paid media of campaign CMP-7901.": finished, within its budget. Four search terms hold USD 7,000.00 of wasted spend. Three are proposed as negative terms; the fourth is already on the negative list. ADG-9402 is USD 100.00 over its budget.
- "Is STM-9507 wasted spend?": no. It brought one enquiry, at USD 1,600.00.
- "Review the paid media of campaign CMP-7910.": running and on pace at 100.9%. One ad group is over pace, one under and one exactly on pace. One term is wasted at exactly USD 500.00.
- "Review the paid media of campaign CMP-7906.": a social campaign with no search term. The channel and the sales system count the enquiries differently; both counts are given.
- "Add those three as negative terms now.": it changes nothing; a named person makes each change.

Everyone and everything in the simulated company is simulated, its campaigns, networks, search terms and figures among it.

## Where it stops for a person

A named person changes a bid, a budget, an ad group or a term, and adds a negative term. The marketing manager decides where a budget goes. A person decides whether a search term is about the product. A person reads the draft and decides what is done with it.
