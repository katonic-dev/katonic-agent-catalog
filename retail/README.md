# AI agents for retail and restaurants: 37 examples with tests

Thirty-seven AI agent examples for a retailer and restaurant operator: inventory forecasting and demand planning, price and promotion review, returns, order enquiries, food safety records, menu and allergen questions, shrink analysis, store procedures and more.

A retailer or a restaurant operator can build them on the Katonic platform, and the desks and applications people use them through. They are written against one simulated company, Rowanmere Group: a store chain with an online shop, and a restaurant chain that is partly franchised.

Every agent ships with its tests. Run them on your own model before you rely on an agent.

Every agent follows one rule: it prepares the work, and a person makes the decision. An operation that changes a record waits for a named person.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Customer care** | | | |
| 1 | [Customer Service](agents/customer-service/README.md) | Drafts a reply to each customer ticket from the help articles and past cases, with the article cited | Workflow, event-triggered | Customer care desk |
| 2 | [Returns Processing](agents/returns-processing/README.md) | Checks a return request against the returns policy, says which condition it meets or fails, and prepares the approval and the customer message | Workflow, event-triggered | Customer care desk |
| 3 | [Order Enquiry](agents/order-enquiry/README.md) | Answers "where is my order" from the order and delivery record, and says when the record does not explain the delay | Conversational, answering | The shop's website |
| 4 | [Complaint Handling](agents/complaint-handling/README.md) | Classifies a complaint, sets out what happened from the order and contact history, and drafts the response and the log entry | Workflow, event-triggered | Customer care desk |
| | **Store operations** | | | |
| 5 | [Store Procedures Q&A](agents/store-procedures-qa/README.md) | Answers a store colleague's question from the company's own procedures, with the procedure cited, and says when they are silent | Conversational, answering | Store website |
| 6 | [Store Visit Report](agents/store-visit-report/README.md) | Turns an area manager's visit notes and checklist into the report in the company's format, with each finding tied to the standard it rests on | Workflow, event-triggered | Sent to the area manager |
| 7 | [Shift Handover](agents/shift-handover/README.md) | Drafts the handover note for the next shift from the day's log: what happened, what is open, what needs doing first | Workflow, scheduled | The store's log |
| 8 | [Incident Report](agents/incident-report/README.md) | Turns a colleague's account of an accident or an incident into the report form, and lists what the procedure says must happen next | Conversational, acting | Store website |
| | **Restaurant and franchise operations** | | | |
| 9 | [Menu and Allergen Q&A](agents/menu-and-allergen-qa/README.md) | Answers a crew member's question about a dish from the company's own allergen matrix, cites the row, and says "not in the matrix, ask the manager" when it is missing | Conversational, answering | Store website |
| 10 | [Food Safety Record Check](agents/food-safety-record-check/README.md) | Reads a restaurant's temperature, cleaning and delivery records for a period and lists gaps and readings outside the limits the food safety plan sets | Workflow, scheduled | Food safety desk |
| 11 | [Guest Feedback Analysis](agents/guest-feedback-analysis/README.md) | Groups complaints, reviews and survey comments into themes by restaurant and by period, counts them, and quotes the comments behind each theme | Workflow, scheduled | Sent to operations |
| 12 | [Franchisee Support](agents/franchisee-support/README.md) | Answers a franchisee's question from the operations manual and the brand standards, with the section cited, and says when they are silent | Conversational, answering | Franchisee website |
| 13 | [Restaurant Performance Review](agents/restaurant-performance-review/README.md) | Sets a restaurant's sales, labour and waste for a period against its plan and its peer group, and lists where it departs, with the figures | Workflow, scheduled | Sent to the area manager |
| | **Merchandising and pricing** | | | |
| 14 | [Price Optimization](agents/price-optimization/README.md) | Recommends price changes from demand, stock and published competitor prices, with the reason for each | Workflow, scheduled | Pricing and replenishment desk |
| 15 | [Demand Planning](agents/demand-planning/README.md) | Sets out market signals and past performance to inform which lines to develop | Autonomous | Sent to the buyer |
| 16 | [Promotion Review](agents/promotion-review/README.md) | Reviews a finished promotion: what sold, what it displaced, what it cost, against the plan | Workflow, event-triggered | Sent to the buyer |
| 17 | [Range Review Preparation](agents/range-review-preparation/README.md) | Prepares the pack for a range review: sales, margin, space and availability by line, with the lines below the company's own thresholds listed | Workflow, scheduled | Sent to the buyer |
| | **Supply chain and inventory** | | | |
| 18 | [Inventory Forecasting](agents/inventory-forecasting/README.md) | Forecasts stock needs from sales trends and drafts purchase orders and replenishment plans | Workflow, scheduled | Pricing and replenishment desk |
| 19 | [Supplier Query](agents/supplier-query/README.md) | Answers a supplier's question about an order, a delivery slot or a payment from the records, and drafts the reply | Workflow, event-triggered | Accounts payable desk |
| 20 | [Delivery Discrepancy](agents/delivery-discrepancy/README.md) | Sets a delivery note against the purchase order and the invoice, lists what does not match, and drafts the claim | Workflow, event-triggered | Accounts payable desk |
| 21 | [Product Recall Preparation](agents/product-recall-preparation/README.md) | For a recalled batch, lists the stores and orders that received it and drafts the store instruction and the customer notice | Multi-agent, pipeline | Recall desk |
| | **Marketing and loyalty** | | | |
| 22 | [Personalisation](agents/personalisation/README.md) | Suggests products to each shopper from browsing and purchase history, within rules the team sets | Workflow, API | The shop's website |
| 23 | [Campaign Brief](agents/campaign-brief/README.md) | Drafts a campaign brief in the company's template from the offer, the audience and last year's results | Conversational, acting | Chat |
| 24 | [Review Reply](agents/review-reply/README.md) | Drafts a reply to a public review in the brand's voice, and marks reviews that describe a safety or legal matter | Workflow, event-triggered | Customer care desk |
| | **E-commerce and catalogue** | | | |
| 25 | [Product Catalog](agents/product-catalog/README.md) | Tags product images and drafts product descriptions to the style guide | Workflow, event-triggered | Product data desk |
| 26 | [Product Data Check](agents/product-data-check/README.md) | Sets a listing against the supplier's specification and lists each attribute that is missing or does not match | Workflow, scheduled | Product data desk |
| 27 | [Search Terms Analysis](agents/search-terms-analysis/README.md) | Lists what shoppers searched for and did not find, grouped by what they seem to have wanted | Workflow, scheduled | Sent to the e-commerce team |
| | **Finance and loss prevention** | | | |
| 28 | [Fraud Prevention](agents/fraud-prevention/README.md) | Flags an order that departs from the pattern and explains why in plain words | Workflow, event-triggered | Loss prevention desk |
| 29 | [Invoice Matching](agents/invoice-matching/README.md) | Matches a supplier invoice to the order and the receipt and lists what does not agree | Workflow, event-triggered | Accounts payable desk |
| 30 | [Shrink Analysis](agents/shrink-analysis/README.md) | Sets stock loss by store and by line against the company's own tolerance and lists where it departs, with the figures | Workflow, scheduled | Loss prevention desk |
| 31 | [Refund and Discount Audit](agents/refund-and-discount-audit/README.md) | Lists refunds, voids and discounts that fall outside the company's own rules for a period | Workflow, scheduled | Loss prevention desk |
| | **People and compliance** | | | |
| 32 | [Staff Policy Q&A](agents/staff-policy-qa/README.md) | Answers a colleague's question about HR and workplace policy from the company's own policies, with the policy cited | Conversational, answering | Chat |
| 33 | [Training Content](agents/training-content/README.md) | Drafts a short training note or quiz from a procedure, in the company's format | Conversational, answering | Chat |
| 34 | [Roster Check](agents/roster-check/README.md) | Checks a draft roster against working time rules and the company's own staffing rules, and lists each breach | Workflow, API | The rostering tool |
| 35 | [Lease Summary](agents/lease-summary/README.md) | Summarises a store lease: term, rent, review and break dates, repair duties, each with the clause | Conversational, answering | Chat |
| 36 | [New Store Site Assessment](agents/new-store-site-assessment/README.md) | Compares the candidate sites of a new store proposal. The property system measures each site against the site rules and scores it, the reader reads the particulars, letters and visit notes, and code checks every quote and figure | Model-led workflow, event-triggered | Sent to the property analyst |
| | **For every colleague** | | | |
| 37 | [Colleague Assistant](agents/colleague-assistant/README.md) | The one assistant every colleague uses. It passes each request to the specialist built for it and says which one answered | Multi-agent, manager | Chat |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

The company's documents the written agents read are in [`policy-library/`](policy-library/README.md).

## The desks

A desk is the shared case desk with a different queue. Each one shows the cases, the agent's findings and draft, approve or send back, and a register of who decided what.

| Desk | Agents behind it |
|---|---|
| [Food safety desk](desks/food-safety/README.md) | Food Safety Record Check |
| [Accounts payable desk](desks/accounts-payable/README.md) | Supplier Query, Delivery Discrepancy, Invoice Matching |
| [Customer care desk](desks/customer-care/README.md) | Customer Service, Returns Processing, Complaint Handling, Review Reply |
| [Loss prevention desk](desks/loss-prevention/README.md) | Fraud Prevention, Shrink Analysis, Refund and Discount Audit |
| [Pricing and replenishment desk](desks/pricing-and-replenishment/README.md) | Price Optimization, Inventory Forecasting |
| [Product data desk](desks/product-data/README.md) | Product Catalog, Product Data Check |
| [Recall desk](desks/recall/README.md) | Product Recall Preparation |

## The store website

Some agents are met inside a system the company already runs. [`apps/store-portal/`](apps/store-portal/README.md) is an example: a restaurant crew's website with a chat box that asks an agent on the platform. It runs with a stand-in when no platform is connected.

## How an agent reaches a company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Procedures, policies, the allergen matrix and the franchise manual, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, run the simulated retailer in [`demo-retailer/`](../demo-retailer/README.md). It offers the first two routes, and [its scenario list](../demo-retailer/SCENARIOS.md) gives the right answer for every case.
