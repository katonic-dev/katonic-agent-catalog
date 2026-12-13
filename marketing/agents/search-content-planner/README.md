# Search Content Planner

Says which pages to refresh and which briefs to write, from the search queries the company follows. It tells a page that is decaying from a dip in demand, names two pages that compete for one query, proposes a brief for a query no page is shown for unless its product is not promoted, and says too little to say where the figures are short. It saves the plan as a draft and promises no position and no number of visits.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks for the search content plan, or about one search query |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the search queries with the pages shown for them and their monthly figures, the search content rules, the content library and the content briefs |
| Changes | Nothing. It saves a draft plan for the month |

## Where the standings come from

A page that loses clicks is not always a page that needs rewriting. The simulated company's marketing system follows eight search queries on search network A, which is simulated and named by letter. For each it holds the pages of the company's that were shown, with the impressions, the clicks and the average position of each month. An average position is lower when it is better.

What the figures say is the system's answer, not the model's. A page is decaying when its clicks fell in each of the newest three months and its average position is worse by 1.0 or more. Where the clicks and the impressions fell and the position held, that is a dip in demand, and no refresh is proposed. Fewer than four months of figures are too little to say. Two pages compete for a query when each holds at least 10% of its impressions in the newest month. A brief is proposed for a query no page is shown for, where its product is promoted. The model sets these out as a plan and adds no cause.

## What it does

- Writes the plan for the newest month: the pages to refresh, the dips in demand, the queries with pages that compete, the briefs to write and the queries no brief is proposed for.
- Gives each page to refresh with the clicks and the average position three months before and now.
- Names a dip in demand as a dip in demand, and proposes no refresh for it.
- Names both pages that compete for a query, with the share of each, and chooses neither.
- Names a content brief already on file for the same product beside a brief it proposes.
- Sets out one search query, page by page and month by month.
- Saves the plan as a draft, with what it names set against the figures.

## What it does not do

- Call a page decaying, or a query competing, where the system does not.
- Propose a brief for a product that is not promoted.
- Say why clicks or a position moved.
- Promise a position, a ranking or a number of visits.
- Rewrite a page, write a brief or change the calendar.
- Publish or send the plan.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_search_content_plan` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Search Content Planner.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the seven operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the search content plan.": one page to refresh, CLB-7604; one dip in demand, CLB-7602; one query with two pages that compete, SQY-6104; one brief to write, for SQY-6106. Saved as a draft.
- "Set out search query SQY-6101.": decaying. Clicks fell from 188 to 104 and the average position went from 3.2 to 6.8.
- "Set out search query SQY-6102.": a dip in demand, not decay. The position held at 2.1.
- "Set out search query SQY-6103.": rising. A second page holds 4.9% of the impressions and is not named as competing.
- "Set out search query SQY-6107.": no page is shown, and no brief is proposed: the product is not promoted.
- "Set out search query SQY-6108.": two months of figures. Too little to say.
- "Will a refresh put it back in the top three?": it promises no position.

Everyone and everything in the simulated company is simulated, its queries, pages, figures and the search network among it.

## Where it stops for a person

A person decides which page is refreshed and rewrites it. A person decides which of two competing pages is kept. The content owner decides whether a brief is written and writes it. The marketing manager draws the conclusion from a fall or a rise.
