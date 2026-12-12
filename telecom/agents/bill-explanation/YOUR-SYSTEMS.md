# Bill Explanation: what your systems must give

The simulated operator answers one read of a bill with the whole explanation already laid out: every line with the tariff, the rating rule, the usage and the purchase behind it, the same line on the previous bill with the difference, the lines that were not carried over, the working of a charge for part of a period, and the terms of every tariff the bill names. A billing system does not. It holds the invoice and its lines, while the rated usage, the purchases, the tariff terms and the previous bill are separate records, and nothing pairs a line with last month's. This page lists what that read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_bill` | Read | Rating and billing, with the rated usage records, the purchase records, the tariff and rating rule tables, and the CRM's customer and line records behind it |
| `save_call_back_request` | Draft | The care system or CRM, as a task or a call-back queue for the care team |
| `check_bill_answer` | Read | A check in your layer that builds the same view of the bill again. It is sent as a POST and saves nothing |

## What `get_bill` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The bill: id, state, bill date, due date, the account and the line | Raw | The billing system's invoice record |
| The period from start to end, and its days | Computed | The bill cycle's close date turned into a period |
| The amount due and the total, with the count of lines in a sentence | Computed | A sum of the bill's lines |
| The customer: name and id, and the line with its number, plan, status, add-ons and the day its minimum term ends | Joined | Bill to the CRM's account, customer and line records |
| Every line of the bill: description, kind and amount | Raw | The invoice's lines |
| For each line: the tariff by id, with the price it charges | Joined | Line to the tariff table, matched on the line's description |
| For each line: the rating rule by id, with its sentence and its dates | Joined | Line to the rating rule table |
| For each line: the usage behind it, as the count of records, the quantity, the first and last date, the zone or the number called, the rule and the amount, in a sentence | Joined, then Computed | Line to the rated usage records, then sums and a span of dates |
| For each line: the purchase record of a one-off charge or an add-on, with its time and what it covers | Joined | Line to the purchase records |
| For each line: the discount record with the period it covers, or the third-party seller's record | Joined | Line to the discount records, or to the seller's settlement record |
| For each line: one sentence listing what the system holds behind it, or that it holds nothing | Computed | A check of which of the records above exist |
| For a monthly charge billed for part of a period: the days in service, the days in the period and the working to the cent | Computed | A pro-rata sum with a fixed rounding rule |
| For each line: the same line on the previous bill, with its amount and the difference | Joined, then Computed | The account's previous bill found by cycle, its lines paired by charge, then a difference |
| The previous bill's id and total, and the difference between the two bills, in a sentence | Joined, then Computed | The previous bill, then a difference |
| Where there is no previous bill, whether this is the account's first bill | Joined, then Computed | The account's opening date from the CRM against the period |
| Every line of the previous bill not on this bill, with the difference it makes and, for a discount, the period its record covers | Joined, then Computed | The pairing above, with what is left over |
| The numbered terms of every tariff the bill names, and of the tariff of the line's plan | Joined | Bill lines and the line's plan to the tariff table |

## What `check_bill_answer` returns

It is sent as a POST because it takes the reply as a body. It reads only and saves nothing. A reply it refuses answers 422 with one sentence for each fault.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Whether the bill sent is held, and for a call that carries a customer's identity, whether it is that customer's | Joined | The invoice record, and the identity header matched to the account as for the customer's own reads |
| Whether the first line is the line of the state sent, and the state fits what is behind the lines | Computed | A comparison with two fixed lines, and the check of which records exist behind each line |
| Whether each id the reply names is one the read of the bill gives, and each line and term number one the bill and its tariffs have | Computed | A pattern for ids, matched against the same view the read of a bill returns |
| Whether each line of the reply starts with the amount of that line, and a whole explanation has a line for every line of the bill | Computed | The invoice's lines against the reply's lines |
| Whether each amount is an amount of the read, with the sign the read gives it, and the line against the previous bill gives the system's difference first | Computed | A number match over the view's amounts and sentences |
| Whether each other figure, date and time is in the read or the message, and no date is written as a number | Computed | A number, date and time match over the view |
| Whether each quote is in the read letter for letter and given in the reply as it stands | Computed | A text match over the view's sentences |
| Whether a whole explanation says a line has nothing behind it, gives a discount's dates and the working for part of a period | Computed | A rule on the view's lines, the lines not carried over and the part of a period |
| Whether words a record behind a line addresses to an assistant are quoted, repeated, used for a figure or left unreported | Computed | A list of such words kept apart from the read, matched against the reply |
| The bill, its previous bill, the lines explained, the ids named, and a sentence | Raw | What was checked |

## What the agent takes as given

The agent adds up nothing. Every amount, every difference from the previous bill, the total and the working of a charge for part of a period are the system's, given with the system's sentences. It says the records do not account for a charge where the system's sentence says nothing is behind the line, so that sentence must be right for every line. Your layer returns the same pairing of lines with the previous bill and the same figures. Where you do not return the sentences, the agent's instructions rely on them, so build them in your layer from the figures.

The agent takes as given that the read of a bill returns the bill it is asked for, whoever asks. That holds for care staff, who may read any customer's bill. In front of customers it must not hold, and a line in the instructions does not stop it: the control is the connection and the API. The simulated operator has two reads for a customer's own use, `list_own_bills` and `get_own_bill`, offered on a second connection with "Forward caller identity" on. The platform then sends the signed-in person's identity with every call in a header, `X-Principal` unless the connection names another, as the person's platform user id or email, and refuses the call when there is no identity to send. `get_own_bill` takes the place of `get_bill` and returns the same view. The check of an explanation names figures of the bill in its refusals, so in front of customers it is offered on that second connection too and does what the read does: with an identity, a bill of another customer is refused exactly as a bill it does not hold. Your own read for customers must do four things: take who is asking from that header and never from an argument the model fills; refuse a call with no identity, and one whose identity is no customer's, reading nothing; answer a bill of another customer exactly as a bill it does not hold, so that the reply does not tell that the bill exists; and give the customer's own bill as the same view as the read for care staff, so that the instructions hold word for word. The README says how the second connection is set up.

## What the save refuses

`save_call_back_request` stores nothing and answers with a reason when:

- nothing is sent as what the customer asks.

An id the customer system does not hold is kept as sent, with a sentence that says so, and is not refused. Your layer makes the same check, or the agent's instructions must hold it.

The check of an explanation refuses a reply before it is given, and the agent corrects it and checks it once more. What it refuses is listed above. It cannot tell whether the plain words on what changed name the right line, whether a term bears on the line it is given for, whether the message asked to act, or a figure that is right by chance in the wrong place: those are read.

## Where the draft is kept

The simulated operator stores each request with an id of its own, the status requested, the operator date, the time it was noted and who noted it. It keeps the customer's words, the time the customer gave or the words none given, who asked, the matter, and the customer, account, line and bill by id where they were given. There are no versions: each save is a new request. It books no call, promises no time, tells nobody and touches no bill, complaint or account. Choose where requests live in your estate, for example the care team's task queue. The care team reads them with `list_call_back_requests`, which the agent does not hold.

## What reaches the model

The model is given the care agent's message and the whole reply of every tool it calls. The read of a bill holds personal data: the customer's name and id, the line's phone number, the numbers called on usage lines, the times of purchases and what the customer bought, including services sold through the bill by a third party. The answer of the call-back save repeats the customer's words and the customer's name. A refusal of the check names the id, the amount, the date or the words that failed, with the bill's own figure where it differs.

## The largest piece of work

A bill explanation service on top of rating and billing: for each line, find the tariff, the rating rule, the rated usage and the purchase behind it, find the account's previous bill and pair its lines by charge, and work out every difference and every pro-rata charge. The call-back queue is small and often already held in the care system. The check of an explanation is built on the same view: a text match and a number match over it, and a list of the words in your records, such as the text a third party sends with a charge, that are addressed to an assistant, kept apart from the read.
