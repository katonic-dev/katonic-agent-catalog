# Enterprise Quote Preparation: what your systems must give

The simulated operator answers one read of a requirement with the documents it arrived with, the lines keyed from them, the serviceability of every address and the price of every line, already worked out to the cent with its working. A CRM, an inventory and a price list do not. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_requirement` | Read | The requirement as the CRM or the sales intake holds it, with the serviceability records of the network inventory and the price list and price rules of the product catalogue |
| `get_requirement_as_received` | Read | The requirement as the CRM or the sales intake holds it, with the email and its attachments as they arrived and the notes of the account manager |
| `get_price_rules` | Read | The product catalogue's pricing rules, or a pricing document |
| `save_quote_draft` | Draft | A store for drafts that you choose. Quote management holds quotes, not drafts written for the pricing desk |
| `check_serviceability` | Read | The network inventory, serviceability by address |

## What `get_requirement` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The requirement: id, the customer by id and name, when it was received, the account manager, the status | Raw | The requirement's record in the CRM or the sales intake |
| The customer's text, word for word | Raw | The message as it arrived, kept as text |
| The site lines keyed from the text: number, site, address, service, speed, service level, term in months, blocks of channels | Raw | Lines a member of the sales team keys against the requirement |
| The count of quote drafts on file | Computed | A count in the draft store |
| For each line: the serviceability record of the address, with its id, the address as held, the access, the top speed, the lead time in working days and whether it has a second path | Joined | Line to the inventory's serviceability records, matched on the address's number, street and town |
| For each line: the access site that serves the address, by id and name | Joined | Serviceability record to the site inventory |
| For each line: whether the service is offered there, whether the speed asked is within the top speed, and the standing (confirmed, speed above what the address takes, address not found), with a sentence | Computed | A comparison of the speed asked with the top speed. A speed exactly at the top speed is within it |
| For each line: the price list's entry and its monthly figure | Joined | Line to the price list, by service and speed |
| For each line: the term's factor | Joined | Line to the price rules, by term. The rules give a factor for 12, 24 and 36 months only |
| For each line: priced or not, with the reason and the rule it rests on | Computed | Rules in order: the address found, the speed within the top speed, an entry on the price list, a service level offered, a second path for the Enhanced level |
| For each line: the monthly price with its working in a sentence | Computed | List price times the blocks, times the term's factor, plus 10 percent for the Enhanced level, to the cent, a half cent rounded up |
| The monthly total of the priced lines, and how many lines the totals cover, naming each line left out | Computed | A sum over the priced lines |
| The total for the term, or the sentence that says why there is none | Computed | Each monthly price times its term. None where a line's term has no factor |
| The connection charges, with a sentence | Computed | USD 500.00 for each priced line on a term other than 36 months, waived on a 36-month term |
| The total of the quote, the operator date, and the system's sentence that it priced what was keyed and did not read the text | Computed | The total for the term plus the connection charges |

## What `get_requirement_as_received` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The requirement: id, the customer by id and name, when it was received and by whom, the account manager, the status, who keyed the lines | Raw | The requirement's record in the CRM or the sales intake |
| Each document it arrived with, numbered: its kind, who it is from, when it came, its subject and its text word for word | Raw | The email and its attachments as they arrived, and the notes the account manager keeps on the requirement, kept as text. An attachment kept as a file needs its text taken out first |
| The site lines as keyed: number, site, address, service, speed, service level, term in months, blocks of channels | Raw | Lines a member of the sales team keys against the requirement |

Nothing in this read is worked out: no serviceability, no price, no total and no sentence of the system.

## What `get_price_rules` returns

This read is a document. The rules are the operator's own text, kept as numbered records, and every part is Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The eight rules `PX-1` to `PX-8` in order, each with its id, title and text | Raw | The pricing rules as written |
| The figure of each rule where it has one, and its note on how it is applied | Raw | Kept with each rule |
| The two service levels offered, Standard and Enhanced, with their figures | Raw | The service level rule |
| The sentence on what the rules do not speak of: a term other than 12, 24 or 36 months, a site outside Meridia | Raw | A fixed statement kept with the rules |

## What `check_serviceability` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The address as given, the service named, the speed asked in words and in Mbps | Computed | The speed read from the words given, and the service matched to one of the three on the price list |
| Found or not | Computed | A match on the number, the street and the town. Capitals, commas, spacing and the country's name at the end make no difference |
| The record: its id, the address as held, the access, the top speed, the lead time in working days, the second path | Raw | The inventory's serviceability record. Where none is found every one is empty |
| The access site that serves it, by id and name | Joined | Serviceability record to the site inventory |
| Whether the service can be delivered there | Computed | The service against the services the record offers |
| Whether the speed is within the top speed, whether it is confirmed, the standing, and a sentence | Computed | A comparison of the speed asked with the top speed. No other address, speed or lead time is ever given |

## What the agent takes as given

The agent adds up nothing and applies no factor. Every line's standing, every monthly price with its working, the reason a line is not priced, and every total with its sentence are the system's. The code steps write each row of the quote from the standing and copy the system's sentences into the price cells and the summary. A term the rules do not price is found by code from a line with no term factor, so your layer must leave that factor empty rather than fill in a default. Where you do not return the sentences, change the code steps that check the answer and write the reply to build them from the figures.

## What the save refuses

`save_quote_draft` stores nothing and answers with a reason when:

- a mark is not one of the fixed choices;
- a keyed line has no row, has two, or a row names a line the requirement does not hold;
- a row with no line carries a mark that is for a site line (confirmed, could not be confirmed, speed above what the address takes);
- a line the system confirms is marked could not be confirmed or speed above what the address takes;
- a line the system does not confirm is marked confirmed;
- a line whose address is not found is marked speed above what the address takes, or a line found with a lower top speed is marked could not be confirmed;
- the proposal is not the one the rows and the system's figures call for: the discount for the pricing desk; otherwise the term with no factor; otherwise the address not found; otherwise the speed above what the address takes; otherwise the line that differs from the text; otherwise a site the text names and no line holds, for the sales team to key; otherwise what the price rules do not offer; otherwise a decision on a quote;
- the system holds no such requirement.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft on the requirement, with who wrote it, a time and a version number, and keeps earlier versions. It adds its own totals to the draft as it saves it: none are sent by the agent. It leaves the requirement's status as received, makes no quote and sends nothing. Choose where drafts live in your estate: a table beside the CRM or quote management, keyed by the requirement. The desk reads them with `list_business_drafts`. Making a quote from a draft (`approve_quote`) and recording that it was sent (`send_quote`) are for a named account manager, and the pricing desk where a row is for it. The agent holds neither.

## What reaches the model

The quote reader reads the requirement as received, whole: the customer by id and name, the account manager, every document word for word with its kind, its sender and its time, and the keyed lines. It reads the price rules, and the serviceability of each address it checks. The serviceability of the keyed lines as the system works it out, the prices and the totals are not sent to it. The documents go as they arrived, so whatever they hold, with the names, the site addresses and any note of the account manager, reaches the model. A document can hold words aimed at an automated reader: the code steps hold the reader's answer to the records, and a guardrail profile that screens for prompt injection can stop the run first.

## The largest piece of work

A requirement read that sets each keyed line beside the serviceability record of its address and prices it by the rules with its working: matching addresses against the inventory, then a pricing service that applies the list price, the term's factor, the uplift and the connection charges to the cent and says why a line is left out. The serviceability read by address on its own is a smaller piece.
