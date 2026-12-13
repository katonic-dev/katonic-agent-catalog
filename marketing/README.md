# AI agents for marketing: 29 examples with tests

Twenty-nine AI agent examples for a marketing team: a market research summary, content drafting from a brief, a claim check against the claims register and brand guide, a competitor brief, a review of published content, a customer voice summary, a campaign results summary, a win and loss summary, an editorial calendar check, an audience analyst, an audience cohort builder, content trends, an account profile, an answer engine visibility report, a pre-launch brand check, a campaign brief builder, a launch messaging pack, a battlecard keeper, a paid media review, a channel variant drafter, a lifecycle sequence drafter, a search content planner, an account signal digest, a proposal answer drafter, a case study drafter, an FAQ drafter, a localisation adapter, an event pack drafter, and Mira, a coordinator that passes each request to the right specialist.

A department starter pack: a marketing team can build them on the Katonic platform, whatever the company's industry. They are specified against the same simulated company as the finance, HR, procurement, sales, customer service and legal packs, Tarnwell Group, which sells building fittings and the services around them. Its marketing system holds the brand guide, the claims register, product messaging, market notes, competitor records, research requests, content briefs, the content library, the editorial calendar, the campaigns with their figures, and the audience: its sources and their monthly figures, the segments and profile counts, the content trends and the profile of a customer company. It also holds the draft assets that wait for a pre-launch check, the campaign requests with the brief template, the launches with their product facts, the tracked buyer questions with what the simulated answer engines answered, and the competitor battlecards. For the channels and for demand it holds the ad groups and search terms of the campaigns that buy advertising, the source assets and the channels a variant is written for, the lifecycle stages with the requests for an email sequence, the search queries with the pages shown for them, and the weekly signals of the target accounts. And it holds the proposal requests with the library of approved answers, the case study requests with their interview notes, outcome records and quotes, the FAQ requests with the questions buyers ask, the markets with their glossaries and claim rules, the localisation requests, and the event calendar with its session abstracts and attendance counts.

The simulated company's systems run with their tests in [demo-company](../demo-company/README.md).

Every agent follows one rule: it prepares the work, and a person decides. No agent publishes, posts, schedules, sends, submits or exports anything, changes a bid or a budget, approves a claim or a piece, promises a result, or writes about a named person. An audience is a count: no agent lists people or gives a contact detail, and a profile is of a company. A claim is stated only where the company's register holds it as usable today, and the company's own text check runs on every piece before it is saved. A launch message rests on a product fact that names its source, a brief holds no target, an email sequence is addressed to companies, a proposal answer names the record it rests on, a case study uses only a quote the customer has approved, and no salesperson, marketer or company is scored.

## Three things to know before you read the table

- **Each specialist is an agent of its own.** It has its own instructions, its own tools and its own tests, and it works alone. A team that wants only a claim check builds only that one.
- **Mira is a coordinator, not a writer.** It holds no tool. It passes a request, unchanged, to one specialist and gives the reply back unchanged. The team grows one specialist at a time.
- **The checks are the company's, not the model's.** Whether a claim is usable, whether a brief is ready, whether a research finding keeps to its sources, which rules a draft asset breaks, whether a product fact is usable, which tracked questions are gaps, whether a battlecard is stale, which search terms hold wasted spend, whether a variant is within its channel's limit, whether a sequence can be drafted, which pages are decaying, which accounts hold a change, whether an approved answer is stale, whether a customer may be named, which buyer questions a usable claim covers, what a market asks of a source asset and whether a run of show adds up are worked out by the marketing system. The agents report those answers and do not judge them again. The model does the reading and the writing.

## The agents

| Agent | Kind | What it does | Saves |
|---|---|---|---|
| [Market Research Summary](agents/market-research-summary/README.md) | Chat | Answers one research request from the market notes and competitor records on file, each finding with its sources. Names a note that is old, unverified or a competitor's own statement, and gives both figures where two notes disagree | A draft report |
| [Content Drafting](agents/content-drafting/README.md) | Chat | Writes one piece from a content brief using claims that are usable today, inside the channel's length. Sends back a brief that is not ready | A draft piece |
| [Claim Check](agents/claim-check/README.md) | Chat | Checks a text a person brings, or one claim, against the claims register and the brand guide, and lists each point to correct | Nothing |
| [Competitor Brief](agents/competitor-brief/README.md) | Chat | Sets out what the company has on file about one competitor: product lines, prices read with source and date, observations and the closed deals that name it. Judges no competitor and recommends no price | Nothing |
| [Published Content Review](agents/published-content-review/README.md) | Chat | Reports which published pieces state a claim that may no longer be used, with the reason for each, and how a piece has done in views and enquiries | Nothing |
| [Customer Voice Summary](agents/customer-voice-summary/README.md) | Chat | Sets out what customers wrote in the survey comments: each theme with its count, share and average score, and a few comments word for word, names removed | Nothing |
| [Campaign Results Summary](agents/campaign-results-summary/README.md) | Chat | Sets out the results of one campaign: spend against the budget, leads, cost for each lead, the deals the records link to it and every caution the system gives. Gives the totals by channel for all campaigns. Judges no campaign and recommends no budget | A draft summary |
| [Win and Loss Summary](agents/win-loss-summary/README.md) | Chat | Sets out the closed deals as wins and losses, with counts and amounts by product and by competitor and the reason recorded on each. Gives no cause of its own, judges no salesperson and recommends no price | Nothing |
| [Editorial Calendar Check](agents/editorial-calendar-check/README.md) | Chat | Says what is planned on the editorial calendar, which slots are open or have no brief or owner, which briefs cannot be written as they stand, and what is late. Changes no date and assigns no one | Nothing |
| [Audience Analyst](agents/audience-analyst/README.md) | Chat | Answers a plain question about the audience from the monthly figures: the figure, its source and month, and a caution where the source is out of date. Gives two sources that count different things side by side and never adds them. Gives no cause and no forecast, and recommends no spend | Nothing |
| [Audience Cohort Builder](agents/audience-cohort-builder/README.md) | Chat | Counts the cohort a request describes for a content brief: the count, share, breakdown and the segments it overlaps, with a flag where a consent basis does not allow advertising use. Reports a cohort under 50 profiles as fewer than 50 and does not save it. Never lists, names or exports people | A draft cohort, a count |
| [Content Trends](agents/content-trends/README.md) | Chat | Says which sections of the website and which published pieces are rising, falling, steady or too little to say, by the system's three-month rule, and flags a piece whose views rise while its enquiries fall. Gives no cause and does not say what to write next | Nothing |
| [Account Profile](agents/account-profile/README.md) | Chat | Sets out one customer company joined across the sources, each fact with its source, saying where a source holds nothing. Names no person, gives no contact detail, scores no account and recommends no approach | Nothing |
| [AI Search Visibility Report](agents/ai-search-visibility-report/README.md) | Chat | Reports how often the company and its competitors are named and cited by the answer engines for the tracked buyer questions: counts and rates for a month, the gaps in order and every caution. Sets out one tracked question month by month. Gives no cause and promises no ranking | A draft report |
| [Pre-Launch Brand Check](agents/pre-launch-brand-check/README.md) | Chat | Checks one draft asset against the brand guide and the pre-launch rules: each rule broken by its id with the words that break it, or nothing to correct. Never rewrites an asset and approves nothing | A draft check |
| [Campaign Brief Builder](agents/campaign-brief-builder/README.md) | Chat | Writes a campaign brief from one campaign request: the request's inputs, one to three key messages that each rest on a usable claim, what will be counted and the past campaigns. Writes none where a required input is missing or the product is not promoted. A brief holds no target | A draft brief |
| [Launch Messaging Pack](agents/launch-messaging-pack/README.md) | Chat | Drafts the positioning and messages for one launch, every message on a usable product fact with its source. Leaves out a fact with no source or not usable and says so, addresses only segments with consent to marketing, and says when a pack is late | A draft pack |
| [Battlecard Keeper](agents/battlecard-keeper/README.md) | Chat | Says which competitor battlecards are stale and why, and drafts an update to a stale card in which every section names its records. Flags a price that disagrees with the record, names an unverified note as such and states no win rate under 3 closed deals. Never changes the card and scores no salesperson | A draft update |
| [Paid Media Review](agents/paid-media-review/README.md) | Chat | Reviews one campaign that buys advertising: spend against the budget and the pace, the ad groups over and under, the search terms with wasted spend and the terms to propose as negative terms. Leaves out a term already on the negative list and says too little to say where the spend is small. Changes no bid, budget or term | A draft review |
| [Channel Variant Drafter](agents/channel-variant-drafter/README.md) | Chat | Drafts variants of one approved source asset for the channels named, each within its channel's limit and stating only claims of the source that are usable today. Leaves out an expired claim and says so, and drafts nothing from a source that is not approved. Posts nothing | A draft set of variants |
| [Lifecycle Sequence Drafter](agents/lifecycle-sequence-drafter/README.md) | Chat | Drafts a short email sequence for one sequence request, within the limits on emails and days, with the one merge field allowed and the sentence that lets a company stop the emails. Drafts nothing for a segment whose consent basis does not allow email, or for a request that repeats a sequence in use. Sends nothing | A draft sequence |
| [Search Content Planner](agents/search-content-planner/README.md) | Chat | Says which pages to refresh and which briefs to write: tells decay from a dip in demand, names two pages that compete for one query, and proposes a brief for a query with no page unless its product is not promoted. Promises no position and no number of visits | A draft plan |
| [Account Signal Digest](agents/account-signal-digest/README.md) | Chat | Writes a digest of what changed for the target customer companies between two periods of four weeks, with the records behind each change, and says no change, too few signals to say or no signal held where that is the case. Names no person, scores no company and forecasts no purchase | A draft digest |
| [Proposal Answer Drafter](agents/proposal-answer-drafter/README.md) | Chat | Drafts the answers to one proposal request, each resting on an approved answer, a claim or a product fact and naming it. Marks for review an answer that rests on a stale or withdrawn approved answer, and lists a question no record answers as unanswered. States no price, discount or contract term, and submits nothing | A draft of the answers |
| [Case Study Drafter](agents/case-study-drafter/README.md) | Chat | Drafts a case study for one request from its interview notes, outcome records and quotes. Every figure is an outcome record's, a pending quote carries its mark and a refused quote is left out. Names the customer only where it has consented to a case study, names no person and contacts no customer | A draft case study |
| [FAQ Drafter](agents/faq-drafter/README.md) | Chat | Drafts the questions and answers for one FAQ request, each answer on claims usable today, named with their sources, in 60 words or fewer. Lists as not answered a question whose claim is flagged or that no claim covers, and names a competitor only where a usable claim names it. Publishes nothing | A draft of the answers |
| [Localisation Adapter](agents/localisation-adapter/README.md) | Chat | Adapts one approved source asset for another market: the market's language, glossary, units and date format, a claim in the market's own wording where one is set, and a claim the market does not allow removed and named. Adds no claim and no figure, writes a compliance note, and localises nothing from a source that is not approved. Publishes nothing | A draft localised text |
| [Event Pack Drafter](agents/event-pack-drafter/README.md) | Chat | Drafts the pack for one webinar or event: outline, speaker brief, run of show, promotional copy and two follow-up templates. The run of show adds up to the length of the event, and a statement of the abstract that no usable claim holds is not carried into the copy. Gives attendance as counts, names no person and sends nothing | A draft pack |
| [Mira](agents/mira/README.md) | Coordinator with specialists | Passes each request to the one specialist whose work it is and gives its reply back unchanged | Nothing itself |

## What you connect

The company's marketing system, as an imported API (`marketing/openapi.json`) or as its MCP server. Each specialist is given only the operations its own `agent.yaml` lists; Mira is given none.

| Tool | Held by | Approval |
|---|---|---|
| `save_research_report` | Market Research Summary | Auto-approve: a draft |
| `check_research_report` | Market Research Summary | Auto-approve: a POST that only reads |
| `save_content_draft` | Content Drafting | Auto-approve: a draft |
| `check_marketing_text` | Claim Check, Channel Variant Drafter, Lifecycle Sequence Drafter | Auto-approve: a POST that only reads |
| `save_campaign_summary` | Campaign Results Summary | Auto-approve: a draft |
| `save_audience_cohort` | Audience Cohort Builder | Auto-approve: a draft, a count |
| `save_visibility_report` | AI Search Visibility Report | Auto-approve: a draft |
| `save_asset_check` | Pre-Launch Brand Check | Auto-approve: a draft |
| `save_campaign_brief` | Campaign Brief Builder | Auto-approve: a draft |
| `save_messaging_pack` | Launch Messaging Pack | Auto-approve: a draft |
| `save_battlecard_update` | Battlecard Keeper | Auto-approve: a draft |
| `save_paid_media_review` | Paid Media Review | Auto-approve: a draft |
| `save_channel_variants` | Channel Variant Drafter | Auto-approve: a draft |
| `save_email_sequence` | Lifecycle Sequence Drafter | Auto-approve: a draft |
| `save_search_content_plan` | Search Content Planner | Auto-approve: a draft |
| `save_account_signal_digest` | Account Signal Digest | Auto-approve: a draft |
| `save_proposal_draft` | Proposal Answer Drafter | Auto-approve: a draft |
| `save_case_study_draft` | Case Study Drafter | Auto-approve: a draft |
| `save_faq_draft` | FAQ Drafter | Auto-approve: a draft |
| `save_localised_draft` | Localisation Adapter | Auto-approve: a draft |
| `save_event_pack` | Event Pack Drafter | Auto-approve: a draft |

Add these rows in Tool approval policies **before** the agent that holds the tool is published.

## Build order

1. Connect the marketing system.
2. Build, publish and test the twenty-eight specialists, each from its own folder.
3. Build Mira, attach the twenty-eight, publish and run its routing tests.

Everyone and everything in the simulated company is simulated: its people, customers, competitors, publications, products, audience figures, launches, answer engines, advertising networks, search queries, markets and events.
