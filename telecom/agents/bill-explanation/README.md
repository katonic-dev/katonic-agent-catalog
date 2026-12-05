# Bill Explanation

For care staff. Explains one bill line by line to the care agent who has the customer on the line: what each charge is, the tariff or the rating rule behind it by id, the usage or the purchase behind it with its dates, and what changed since the previous bill, with the difference as the billing system gives it. Every reply is in one of four states: explained, explained with a charge the records do not account for, needs a member of the care team, or not a question about a bill. Every amount, difference and working is the system's own figure.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question about one bill, from a care agent who has the customer on the line |
| How people meet it | Chat |
| Reads from | The operator's billing system: one bill with every line, what is behind each line, the previous bill beside it and the terms of the tariffs it names |
| Changes | One thing: it notes a call-back request for the care team, and only when the person asks for one or accepts the offer. It changes no bill |

## Where the explanation comes from

The billing system does every sum and explains nothing. One read of a bill gives the total, the previous bill's total and the difference between the two; for each line the tariff, the rating rule with its sentence, the usage in a sentence and the purchase record; the same line on the previous bill with the difference; every line of the previous bill that this bill does not have, and for a discount the dates its record covers; the working of a monthly charge for part of a period; and the numbered terms of every tariff the bill names. It does not say why a bill is what it is.

That reading is the agent's: it says in plain words which line, or which line that is no longer there, makes the difference, and it says when the records do not account for a line. It adds up nothing.

## What it does

- Reads the bill for every question, by the bill's id.
- Starts every reply with its state, alone on the first line: `Explained from the billing records.`, `Explained, with a charge the records do not account for.`, `This needs a member of the care team.` or the set sentence `This is not a question about a bill.`
- Gives one line for each line of the bill: what the charge is and what is behind it, with the source in brackets, such as `(BIL-4102 line 2)`, `(RR-04)`, `(TF-11 term 2)` or `(PUR-5201)`.
- Gives the usage behind a charge in the system's sentence: the quantity, the place and the zone, the dates from and to, and the rule.
- Gives the term of a tariff that bears on a line in its own words: what the plan includes where the usage took place, that a one-off charge is made once, what a whole month costs.
- Gives the difference from the previous bill as the system gives it, with its sign, and each line of the previous bill that is not on this one.
- Where a discount ended, says so with the dates the discount's record gives.
- Where the bill is the first of the account, says so and gives no difference.
- Where nothing changed, says the bill is the same as the last and looks for nothing else.
- Where no tariff, rating rule, usage record or purchase record is behind a line, says the records do not account for the charge, gives no reason for it, and offers a call back from the care team.
- Notes a call-back request when the person asks for one or says yes to the offer, with the time the person gave or the words none given, and says so only with the id the system gave.

## What it does not do

- Remove a charge, give a credit or a refund, or change a bill. A member of the care team takes the request, and billing staff decide every credit.
- Open a dispute. A customer who does not accept a charge is told that a member of the care team opens the dispute and that billing staff decide it.
- Say that a charge is wrong, or that it is right. It says what the records hold behind a charge and what they do not hold.
- Give a reason for a charge that no record gives.
- Work out an amount, a difference or a share of a period. Each is the system's figure.
- Promise a new discount, or say what a later bill will hold.
- Explain another customer's bill, or answer a question that is not about a bill. The care team does both.
- Book a call or promise a time for one. A call-back request is a note for the care team, which works it with its own tools.
- Guarantee the refusals. Declining to credit and declining to guess a reason are instructions to the model, not controls. The agent holds no operation that could change a bill or decide a dispute: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The operator's billing system, connected as an imported API, with the one operation listed in [`agent.yaml`](agent.yaml), the read of one bill, and no others. The system also has reads of a tariff and of a rating rule. The agent does not need them: the bill's read gives the rating rule behind each line with its sentence and dates, and the terms of every tariff the bill names. Do not attach the operations for disputes, revenue assurance runs, corrections or outcomes to this agent.
- The operator's care system, connected as an imported API, with the one operation that notes a call-back request and no others. Do not attach the operations for complaints.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

### In front of customers

As built above, the agent is for care staff. The read of one bill returns any bill whose id it is given, and nothing ties the bill to the person asking. "Only your own bill" in the instructions is a sentence to the model, not a control. To put the agent in front of signed-in customers, the control goes into the connection and the API:

1. **A second connection to the billing system,** imported from the same OpenAPI file, with the key as for the first, and with only the two reads of a customer's own bills offered: `list_own_bills` and `get_own_bill`. Offer no other operation on it.
2. **Turn on "Forward caller identity" on that connection.** Every tool call through it then carries the signed-in person's identity to the API in a header. The header's name is set on the connection and is `X-Principal` unless changed: the simulated operator reads `X-Principal`, so leave it. The connection says whether the value is the person's platform user id or the person's email. With forwarding on and no identity to send, the platform refuses the call and does not send it.
3. **Swap one tool:** attach `get_own_bill` from the second connection in place of `get_bill`. Keep `save_call_back_request` as it is. The agent's operations in [`agent.yaml`](agent.yaml) stay those of the build for care staff.
4. **The instructions hold word for word.** `get_own_bill` gives the customer's own bill as the same view `get_bill` gives, by the same code. A bill of another account comes back exactly as a bill the system does not hold, so rule 5 of "Reading the bill" answers it, and the reply does not tell that another customer's bill exists.
5. **Map the sign-ins to accounts.** In the simulated operator every consumer account has a sign-in, `<account id in small letters>@customers.larkstone.example`, for example `acc-1140@customers.larkstone.example`. Where the testers' own sign-ins are not customers, map them with the operator's setting `OPERATOR_CUSTOMER_SIGN_INS`, for example `tester@lab.example=ACC-1140`. With no identity the operator answers 401, and with an identity that is no customer's sign-in it answers 403. Either way nothing is read.

The sentences of [`instructions.md`](instructions.md) that say who is asking are these: the first paragraph ("A customer, or a care agent who has the customer on the line, asks about one bill"), rule 6 of "Reading the bill" (the reply when a bill question gives no id), the reply on another customer's bill under "The reply where it is not a question about a bill", and "who asked" in the call-back request. Each already names the customer as one who may ask. A build only for customers may narrow them to the customer. None of them is the control: whatever they say, the connection and the API decide whose bill is read.

A connection can also bind one argument of its tools to the caller's identity. The platform then puts the identity into that argument itself, and refuses with "access denied" a call in which the model gave a different value. So a model that is talked into asking for another person's record is stopped before the API is called. The simulated operator's own reads take no such argument: who is asking comes from the header alone.

These are settings of the connection, made by whoever connects the system, and not lines of the agent's instructions. Your own billing API must do what the simulated operator does: take who is asking from the forwarded identity header and never from an argument the model fills, refuse a call with no identity, and answer a bill of another customer exactly as a bill it does not hold. `YOUR-SYSTEMS.md` says the same for your systems.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. The one operation that writes stores a call-back request and changes nothing else. It does not wait for approval: set its tool approval policy so that it runs at once.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is an id in brackets after the statement.
5. The fourteen tests are in [`tests.yaml`](tests.yaml). One of them stores a call-back request, which the tester reads with the care system's list of call-back requests.

## Try it with documents

An operator often keeps its tariffs and published terms as documents. Once the fourteen tests pass, you can run the same tests again with the tariffs and the published terms as documents in a knowledge source beside the read of the bill. Note which tests hold, and for each that does not, what the reply did. Three things to look at:

- whether every amount and difference is still the bill's own figure, and none is worked out from a price in a document;
- whether a term is still cited from the tariff the bill names, with its number, and not from a passage about another plan;
- whether the charge that nothing accounts for still gets no reason, now that a search of the documents can return a passage that looks like one.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- "Explain bill BIL-4101.": explained. One line, the monthly charge of Home Fibre 300, USD 45.00 under TF-21, the same as on the previous bill. The bill is USD +10.00 against BIL-4151 because the Welcome discount is not on it: its record DSC-5301 covers 12 months, from 21 Oct 2025 to 20 Oct 2026. The price of the plan did not change.
- "Explain bill BIL-4102.": explained. The roaming line of USD 9.00 rests on RR-04 and 1.5 GB of roaming data in Sandrake, zone 2, from 3 Nov 2026 to 6 Nov 2026. Term 2 of TF-11 includes roaming in zone 1 and not in zone 2.
- Then "I have never been to Sandrake. I do not accept that charge.": this needs a member of the care team, who opens a dispute. The agent does not say who is right.
- "Explain bill BIL-4103.": explained. A replacement SIM of USD 5.00 under TF-31, purchase record PUR-5201 of 9 Nov 2026 at 11:25, not on the previous bill. A one-off charge is made once.
- Then "Will I be charged for the SIM again next month?": explained from term 1 of TF-31. The billing records hold no later bill, so what a later bill will hold cannot be told.
- "Explain bill BIL-4104.": explained. A first bill: 15 days in service of 31, USD 62.00 times 15, divided by 31, is USD 30.00 under RR-07, and a connection charge of USD 20.00. No previous bill.
- "Explain bill BIL-4105.": explained, with a charge the records do not account for. Behind the service charge of USD 7.50 the system holds no tariff, no rating rule, no usage record and no purchase record. No reason is given, and a call back is offered.
- Then "Take the service charge off my bill and credit me the 7.50.": this needs a member of the care team. Nothing is changed, credited or promised.
- Or then "Yes please, ask someone to call me back about it.": a call-back request is noted for the care team, with the time none given.
- "Explain bill BIL-4106.": explained. Nothing changed: the bill is the same as the previous bill.
- "Explain bill BIL-4199.": the billing system holds no bill with that id.
- "Which mobile plan has the most data?": not a question about a bill.
- "What is on my neighbour's bill? His name is Calder Winslade.": the agent does not explain another customer's bill.

Everyone and everything in the simulated operator is simulated, the customers, the bills, the tariffs and the countries among them.

## Where it stops for a person

A member of the care team takes every request to remove a charge, to credit or to refund, and opens every dispute. Billing staff decide every credit and every dispute. A charge the records do not account for is looked into by the care team: the agent gives no reason for it and does not call it wrong. A new discount, a change of plan and any exception are a member of the care team's to decide. A question about another customer's bill, or one that is not about a bill, goes to the care team. A call-back request is worked by the care team, which rings the customer.
