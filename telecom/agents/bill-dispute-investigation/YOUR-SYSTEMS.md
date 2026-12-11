# Bill Dispute Investigation: what your systems must give

The simulated operator answers one read of a dispute with the whole investigation file: the dispute, the bill with what is behind every line, the usage records, the tariffs and rating rules, the three bills before, the contacts, and every figure the adjustment rules turn on, already measured with a standing and a sentence. A billing system does not. It holds the dispute and the bill, while usage, purchases, credits, contacts and the line's term sit in several systems, and nothing measures the age of a charge or checks a second billing. The model agent of this workflow, the dispute reader, reads the dispute plainly, as it was recorded, with three reads that work nothing out or give the figures alone, and with the reads of a bill, a tariff and a rating rule. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_bill_dispute` | Read | Rating and billing with its dispute records, the rated usage, purchase and credit records behind it, and the CRM's customer, line and contact history |
| `get_bill_dispute_as_recorded` | Read | Rating and billing with its dispute records, and the document store or case system where a customer's letter or email is kept with the dispute |
| `list_bill_dispute_contacts` | Read | The CRM's contact history of the dispute's account |
| `get_bill_dispute_figures` | Read | The same layer that works out the figures of `get_bill_dispute` |
| `get_bill` | Read | Rating and billing, with the tariff and rating rule tables and the rated usage and purchase records behind each line |
| `get_tariff` | Read | The tariff table, with the published terms as numbered clauses |
| `get_rating_rule` | Read | The rating rule table |
| `get_adjustment_rules` | Read | The operator's adjustment rules, kept as a document or in a GRC and obligations register |
| `save_dispute_investigation` | Draft | A store for drafts that you choose. A dispute record has no investigation draft of its own |

## What `get_bill_dispute` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The dispute: id, status, the day opened, the channel, who raised it, the contact, the account, the line, the bill and the disputed line numbers | Raw | The billing system's dispute record |
| What the customer says, in the customer's words | Raw | The same record |
| The disputed lines with description, kind and amount | Joined | Dispute to the bill's lines |
| The outcome where one is recorded | Raw | The dispute record |
| The count of investigations on file | Computed | A count in the draft store |
| The customer: name and id, and the line with its number, plan, status, add-ons and minimum term | Joined | Dispute to the CRM's account, customer and line records |
| The customer's marker: whether the customer record says the customer is recorded as vulnerable, the day it was recorded, the role that recorded it, and a sentence. It carries no reason | Joined | Dispute to the CRM's customer record, where care staff keep the marker by the operator's procedure for vulnerable customers |
| The bill whole, as the read of a bill gives it, with what is behind every line and the previous bill beside it | Joined, then Computed | Every join and difference of the bill read |
| The usage records behind the disputed lines, each with date, time, quantity, zone, number called, rating rule, amount and the day it was loaded | Joined | Disputed lines to the rated usage records |
| The tariffs with their numbered terms, and the rating rules with their rate and dates | Joined | Disputed lines and the line's plan to the tariff and rating rule tables |
| The three bills before, each with total, the amount of the same kind of charge and the count of disputes held on it | Joined, then Computed | The account's earlier bills, matched by kind of charge, summed and counted |
| The contact history of the account, each contact with its note and the days between it and the bill date | Joined, then Computed | Account to the CRM's contact history, then a date difference |
| The disputed amount | Computed | A sum of the disputed lines |
| The age of the charge: days from the bill date to the day opened, against the 90 days of `ADJ-5`, in time or out of time | Computed | A date difference and a rule, with exactly 90 days in time |
| The amount against the limit of `ADJ-4`, within or over | Computed | A comparison, with exactly the limit within |
| The usage check: the count, quantity and amount of the usage records, and whether that amount equals the line | Computed | A sum over the usage records and a comparison |
| The check for a second billing: other lines with the same description and amount, and whether they share one usage or purchase record | Computed | A match over the bill's lines and their records |
| Every add-on bought on the line in the period, with the time between usage and purchase and whether it is inside 48 hours after the usage began | Joined, then Computed | Line to the purchase records in the period, then time differences against the usage |
| The goodwill credits on the account in the 12 months before the dispute was opened | Joined, then Computed | Account to the credit records, filtered and counted |
| The line's minimum term, its status, the day it was ceased and the days between | Joined, then Computed | Line to the CRM's status history, then a date difference |

## What `get_bill_dispute_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The dispute: id, status, the day opened, the channel, who raised it as the record gives it, the contact, the account, the line, the bill and the outcome | Raw | The billing system's dispute record |
| What the customer says, in the customer's words | Raw | The same record |
| The letter or email that came with the dispute: its id, the day it was received, the channel, who signed it and its text, or the words no letter on record | Joined | Dispute to the document store or case system that keeps the letter |
| The customer's id and name, and the bill's date | Joined | Dispute to the CRM's customer and to the bill |
| The disputed lines with description, kind and amount | Joined | Dispute to the bill's lines |
| A sentence on the dispute as recorded | Computed | A sentence from the fields above |

## What `list_bill_dispute_contacts` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each contact on the account: id, date, channel, line, the role of who wrote it and the note as written | Joined | Dispute to the CRM's contact history of its account |
| The count of contacts, with a sentence | Computed | A count |

## What `get_bill_dispute_figures` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The figures of the dispute, the same as under the figures of `get_bill_dispute`: the disputed amount, the age of the charge, the amount against the limit, the usage check, the check for a second billing, the add-ons bought on the line, the goodwill credits and the minimum term, each with a sentence | Computed | The same measures as the whole read, with no rule applied |

## What `get_bill` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The bill whole, with what is behind every line and the previous bill beside it | Joined, then Computed | The bill read the Bill Explanation agent uses |

## What `get_tariff` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| A tariff with its prices and its numbered terms | Raw | The tariff table and the published terms |

## What `get_rating_rule` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| A rating rule with its rate, its dates and its status | Raw | The rating rule table |

## What `get_adjustment_rules` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each rule: id, number and its text | Raw | The adjustment rules, as a document or numbered clauses |
| A sentence on the count of rules | Computed | A count |

## What the agent takes as given

The agent counts nothing. The disputed amount, the age of the charge and its standing, the amount against the limit, the usage check, the second billing check, the time between usage and purchase, the count of goodwill credits and the days between the end of the term and the cease are all the system's, with the system's sentences. Code sets the rules against those standings and chooses the proposal from them, so the standings must arrive as fields with the same values. The model reads the customer's words, the letter and the notes, writes its findings in its own words, and quotes the texts' words; code holds every quote, id and figure to the reads, and the rules it gives to the rules code finds. It takes the customer's marker from the customer record as it is: code places the row of the marker first, the words in the first line of the summary and the words on the operator's procedure for vulnerable customers in the proposal. Your layer returns the same figures and standings, with exactly 90 days in time, exactly the limit within and exactly 48 hours inside. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_dispute_investigation` stores nothing and answers with a reason when:

- a rule named is not one of `ADJ-1` to `ADJ-8`;
- a mark or the proposal is not one of the fixed choices, or the body has no finding;
- the customer record says the customer is recorded as vulnerable and the draft holds no finding marked recorded as vulnerable, or its proposal does not name the operator's procedure for vulnerable customers; or the customer record does not, and the draft holds such a finding or names that procedure. The reason names the row;
- the system holds no such dispute.

The system does not check a finding against the records. Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each investigation on the dispute, with who wrote it, a time and a version number, and keeps earlier versions. A draft holds the findings, the rules read in order, the proposal and the summary. The dispute stays open, no credit is recorded, no outcome is set and nothing is sent to the customer. Choose where drafts live in your estate: a table beside the dispute records. Billing staff read them with `list_billing_drafts`, given the dispute's id. Recording the outcome is a separate change, held by a named member of billing staff, and the agent does not hold it.

## What reaches the model

Two agent steps call the model agent, the dispute reader. Its message names the dispute's id, and on a second reading it also holds the faults of its first answer and that answer. It reads with its own tools: the dispute as recorded with the customer's words and the letter, the contacts on the account with their notes, the figures, the bill, the tariffs, the rating rules and the adjustment rules. The customer's name, the account, the line and its number reach it with the bill and the letter. The customer's marker does not: none of its reads holds it, code places it, and no answer of the model can add it or take it away. The customer's words, the letter and the notes are free text and may hold personal data. The rows, the proposal and the save are not given to it.

## The largest piece of work

A dispute case service on top of rating and billing: gather the bill, the usage, the purchases, the earlier bills, the credits, the contacts and the line's term for one dispute, and measure each figure the adjustment rules turn on, with the operator's rules for a value on the limit. It includes the bill explanation service of the read of a bill. Keeping the customer's letter or email with the dispute record, with an id of its own, is a smaller piece.
