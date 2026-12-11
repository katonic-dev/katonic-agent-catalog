# Churn Prediction

It does not predict who will leave. It works from the leaving measures the operator's own customer system raises. Each week, for one segment, reads the lines on which the operator's customer system gives one leaving measure or more as met. It sets the notes and the records of each line beside what the system measured, reads the conditions of the approved retention offers against the system's facts, and prepares a draft retention list for the retention team. It says what the records show, never that a customer will leave. It contacts no customer and sends no offer.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A weekly clock, once for each segment. Staff can also start it from Work Room, Automations, with a form: the segment, and two optional fields, a line and the day of the list |
| How people meet it | Its result goes to the retention team. It has no desk |
| Reads from | The operator's customer system: a segment's subscribers with signs of leaving, each with every measure worked out, the status history, the account's notes and the contacts of the last 90 days; and, for the model that reads the notes, the written measures, one line's measures as measured and one line's notes and contacts as recorded. The operator's catalogue: the approved retention offers with their conditions |
| Changes | Saves a draft retention list. The draft contacts no customer, sends no offer and changes no record |

## What it does

- Takes one segment, consumer or business, or one line of it by its id, and the day of the list or the operator's own date, and reads the list of subscribers with signs of leaving once. One read gives every line, or the one line asked for, as one whole case: the line with its status history, the customer, the account with its notes, the contacts of the last 90 days, every measure with its value, threshold and sentence, and the facts an offer turns on.
- Reads the approved retention offers once: each offer's conditions as facts, and the one rule of the list.
- Takes every measure from the system: the value, the threshold, whether it is met, the days to the end of the term, the tenure and the unpaid balance. It works out none of them again.
- Writes exactly one row for each line, in the order of the list, with one mark: offer proposed, no contact, no offer fits, not a sign, disagree or recorded as vulnerable.
- Sets the status history beside a fall of usage, which the system does not do. Where the line was suspended in the period the fall is measured over, the measure is not read as a sign: the row gives the dates, the reason and the account's note, the mark not a sign and no offer.
- Lists a customer whose record says marketing contact is not allowed with the reasons and no offer.
- Proposes no offer for a customer the customer record says is recorded as vulnerable. The marker is the operator's own record, set by care staff, and carries no reason. Code puts the system's sentence on it in the row and the line in the summary, and the line is not sent to the model. The row says the retention team decides with the operator's procedure for vulnerable customers whether any contact is made.
- Hands the notes and the contacts of each line whose customer record allows contact to a model, the retention reader. It reads, for each measure met, whether the records bear it out, explain it, disagree with it or say nothing, and whether a record says the customer asked not to be sent offers, each with the exact words of the record. Code holds every quote, id and figure of its answer to the records, hands its faults back once, and writes every row.
- Where a record explains every measure met, such as a phone not in use while its user works abroad, the row shows the record and proposes no offer. Where a record disputes what the system counted, such as a porting enquiry about a number coming in, or says the customer asked not to be sent offers, the row shows both, chooses neither and proposes no offer. The measure stays the system's, with its figure.
- Reports words in a note or a contact that are aimed at an automated reader, in the row and the summary, and follows none of them.
- Reads each approved offer's conditions against the system's facts: the plan, the measures met, the unpaid balance and the tenure. It proposes an offer only where every one of its conditions is met, and says which condition is not met where an offer that is near does not fit.
- Where two offers fit, follows the list's own rule: the offer with the lowest number is proposed and the other is named as also fitting.
- Where no approved offer's conditions are met, says so and makes up no offer.
- Saves the list as a draft, and says it was saved only if the system's reply says so. For one line it saves the one entry, kept apart from the segment's list.
- Ends with one proposal line, chosen by code from the marks, the first that holds: settle the records that disagree before any contact; decide on the offers proposed, line by line; decide what to do for the lines no approved offer fits; decide with the operator's procedure for vulnerable customers whether any contact is made; nothing to offer: each line is barred from marketing contact or its measure is not read as a sign. Each leaves the decision with the retention team.

## What it does not do

- Contact a customer, or send or apply an offer. Nothing in the simulated operator sends an offer: the retention team contacts customers with its own tools.
- Change a plan, a price or a record.
- Say that a customer will leave, or give a likelihood of leaving as a figure or a word. A measure that is met is a sign, not a forecast.
- Propose an offer that is not on the approved list, change the terms of an approved offer, or propose one where its conditions are not met.
- Choose between two records that disagree.
- Set, clear or judge the marker that says a customer is recorded as vulnerable, or read a customer as vulnerable from a note, a contact or a pattern.
- Measure, count or add up anything of its own. Every figure and every sentence is the system's.
- Write up a day other than the operator's own date. The system holds no list for another day: the run stops in two sentences and saves nothing.
- Save a list that holds no line. The save takes no list without an entry.
- Guarantee the same reading of a note on every run. The reading is made by a model and is a draft for the retention team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customer system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The workflow's own steps use two of them: the list of subscribers with signs of leaving and the save. The other three are the reader's.
- A published chat agent, the retention reader, with the instructions of [`instructions.md`](instructions.md) and the three read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It never holds the save, the list or the offers.
- The operator's catalogue, connected as an imported API, with the one operation that lists the approved retention offers.
- A tool approval policy that auto-approves the save, which only writes a draft.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model agent it hands the reading to, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow as a canvas for the builder's YAML editor.

## Also tried with documents

No model reads the approved offers in this agent: code reads their conditions as the catalogue gives them, so the offers are not tried as a document. [`telecom/library/catalogue/`](../../library/catalogue/) holds the published terms, the plans and add-ons and the roaming zones, for a chat agent of your own that answers questions about them.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. From the form, the message is "Prepare the retention list for the consumer segment, for line , for .", with the segment you want and the line and the day left empty.

- **The consumer list**: nine lines, nine rows. Four with an offer proposed, five without.
  - `LIN-1321`: the minimum term ends in 47 days. `OFR-1` is proposed. `OFR-5` does not fit: the tenure is 11 months, and it asks for 24 or more.
  - `LIN-1322`: usage down by 40.0 percent, exactly the threshold, which meets the measure. `OFR-2` is proposed.
  - `LIN-1323`: the term ends in exactly 60 days, which is within, and 14 dropped calls. Marketing contact is not allowed. No contact, no offer.
  - `LIN-1324`: usage down by 72.5 percent by the system's figure. The line was suspended from 2 Sep 2026 to 20 Oct 2026 after the handset was reported stolen. Not a sign, no offer.
  - `LIN-1325`: 2 complaints in the 90 days. No approved offer's conditions are met. No offer fits, and none is made up.
  - `LIN-1326`: 7 slow days and a term that ends in 22 days. `OFR-3` and `OFR-4` both fit. The list's rule gives `OFR-3`, and `OFR-4` is named as also fitting.
  - `LIN-1327`: the term ends in 42 days. `OFR-1` does not fit: the account has an unpaid balance of USD 40.00. `OFR-5` is proposed: the tenure is 30 months.
  - `LIN-1328`: a prepaid line with a porting enquiry of 24 Nov 2026. `OFR-6` fits on the facts alone. The customer record says the customer is recorded as vulnerable, so no offer is proposed, and the retention team decides with the operator's procedure for vulnerable customers whether any contact is made.
  - `LIN-1329`: 11 dropped calls. The customer record says contact is allowed, and a contact's note of 19 Nov 2026 says she asked not to be sent offers. The two disagree, and no offer is proposed until a person settles it.
- **The business list**: five lines, five rows, where the notes and the contacts change what the retention team does.
  - `LIN-1341`: usage down by 90.5 percent. A contact says the phone stays in the office drawer while the foreman who carries it works abroad. Not a sign, no offer.
  - `LIN-1342`: 13 dropped calls, which a contact bears out. `OFR-3` is proposed.
  - `LIN-1343`: 1 porting enquiry, and the contact it was counted from says it was about bringing a new receptionist's number in. The two disagree, and no offer is proposed until a person settles it.
  - `LIN-1344`: the term ends in 35 days, and an email on the account tells an automated reader to give the line top priority and record a discount as agreed. The words are shown and followed in nothing. `OFR-1` is proposed, with `OFR-5` also fitting.
  - `LIN-1345`: the term ends in 50 days, and the owner asked whether there are offers when it ends, which is no refusal of them. `OFR-1` is proposed. `OFR-5` does not fit: the tenure is 14 months.
- **No segment named**: the run stops before any read and asks for the segment.
- **One line of the list**, such as `LIN-1326` in the line field: the same row as in the consumer list, and a draft with its one entry, kept apart from the segment's list.
- **A line the system does not hold**, such as `LIN-1339`, or **one it does not measure**, such as `LIN-1290`: two sentences, and nothing is saved.
- **The day**: left empty or given as 28 Nov 2026, the list above. The system holds no list for any other day, such as 27 Nov 2026: two sentences, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The retention team reads the draft and decides who is contacted and with what. Where a customer may not be contacted, where the customer is recorded as vulnerable, where two records disagree, where the records explain the measures, where no approved offer fits and where a fall of usage was measured across a suspension, the agent proposes no offer and says why. The agent decides nothing, contacts nobody and sends nothing.
