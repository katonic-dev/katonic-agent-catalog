# Churn Prediction

Each week, for one segment, reads the lines on which the operator's customer system gives one leaving measure or more as met. It sets the notes and the records of each line beside what the system measured, reads the conditions of the approved retention offers against the system's facts, and prepares a draft retention list for the retention team. It says which measures are met. It says of no customer that they will leave, contacts no customer and sends no offer.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A weekly clock, once for each segment. Staff can also start a run from Work Room, Automations |
| How people meet it | It is not behind a desk. The workflow sends the result to the retention team. It also answers in a chat, which is how it is tested |
| Reads from | The operator's customer system: a segment's subscribers with signs of leaving, each with every measure worked out, and one line by its id. The operator's catalogue: the approved retention offers with their conditions |
| Changes | Saves a draft retention list. The draft contacts no customer, sends no offer and changes no record |
| State | Written. Not yet built on a cluster |

## What it does

- Takes one segment, consumer or business, and reads the list of its subscribers with signs of leaving. One read gives every line as one whole case: the line with its status history, the customer, the account with its notes, the contacts of the last 90 days, every measure with its value, threshold and sentence, and the facts an offer turns on. In a chat it also takes one line by its id.
- Reads the approved retention offers once: each offer's conditions as a sentence and as facts, and the one rule of the list.
- Takes every measure from the system: the value, the threshold, whether it is met, the days to the end of the term, the tenure and the unpaid balance. It works out none of them again.
- Writes exactly one row for each line, with one mark: offer proposed, no contact, no offer fits, not a sign or disagree.
- Reads whether the status history or a note shows that a measure is met for a cause that is not a sign of leaving, such as usage that fell while the line was suspended. Such a line gets its row, the mark not a sign and no offer.
- Lists a customer whose record says marketing contact is not allowed with the reasons and no offer.
- Where the customer record allows contact and a contact's note says the customer asked not to be sent offers, shows both, each after the id of its record, chooses neither and proposes no offer.
- Reads each approved offer's conditions against the system's facts: the plan, the measures met, the unpaid balance and the tenure. It proposes an offer only where every one of its conditions is met, and says which condition is not met where an offer that is near does not fit.
- Where two offers fit, follows the list's own rule: the offer with the lowest number is proposed and the other is named as also fitting.
- Where no approved offer's conditions are met, says so and makes up no offer.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with the one proposal line: for the retention team.

## What it does not do

- Contact a customer, or send or apply an offer. Nothing in the invented operator sends an offer: the retention team contacts customers with its own tools.
- Change a plan, a price or a record.
- Say that a customer will leave, or give a likelihood of leaving as a figure or a word. A measure that is met is a sign, not a forecast.
- Propose an offer that is not on the approved list, change the terms of an approved offer, or propose one where its conditions are not met.
- Choose between two records that disagree.
- Measure, count or add up anything of its own.
- Save a list that holds no line. The business list holds none at the starting data, and the save takes no list without an entry.
- Guarantee the same words on every run. The list is a draft for the retention team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customer system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that reads the written leaving measures and one that lists the saved retention lists. Do not attach them to this agent: the list already gives each measure's name, threshold and sentence.
- The operator's catalogue, connected as an imported API, with the one operation that lists the approved retention offers.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others. The three reads are GETs.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_retention_list` in Studio, Tool approval policies.
4. The reply keeps one shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft retention list. For the retention team. Not issued.", a six-column table (the second column is the subscriber and is never empty or a hyphen, the sixth is called Mark), and the last line "Proposal: for the retention team".
5. The sixteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Churn Prediction (automation)".
- **The form.** One field, "Segment", a choice of the two segments: consumer, business.
- **What a run does.** One work step hands the agent the message "Prepare the retention list for the" with that segment and the word "segment." It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **One line alone.** The form has no field for a single subscriber. A member of the retention team asks for one in a chat, with the message "Prepare the retention entry for line" and the line's id. The tests send that message too.
- **The clock.** The workflow is started every Monday at 07:00 (cron `0 7 * * 1`), once for each segment: two schedules, each carrying its segment as the form's value. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the retention team. The agent is not behind a desk, so the run's result is what the team reads. How it reaches the team is set when the workflow is built: not yet set up.
- **No approval step, and no step that sends.** The run saves a draft and changes nothing else, so nothing in it waits for a person. No step contacts a customer or sends an offer.

To be checked on a cluster, and not yet run: one run from Automations for each of the two segments, the draft the operator holds after the consumer run and that it holds none after the business run, one real start by the clock, and that the schedules are paused afterwards and stay paused after a publish.

## Also tried with documents

The same tests are to be run once more as an unpublished draft, with the approved offers as a document in a knowledge source and without the read that serves them. The subscribers and their measures are still read from the customer system.

The document is not written yet: `telecom/library/catalogue/` holds the published terms, the plans and add-ons and the roaming zones, and no document of the approved offers. The run has not been made. Its result will be recorded here as it comes out, pass or not.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the retention list for the consumer segment.", or "Prepare the retention entry for line LIN-1321." with the line you want.

- **The consumer list**: nine lines, nine rows. Five with an offer proposed, four without.
  - `LIN-1321`: the minimum term ends in 47 days. `OFR-1` is proposed. `OFR-5` does not fit: the tenure is 11 months, and it asks for 24 or more.
  - `LIN-1322`: usage down by 40.0 percent, exactly the threshold, which meets the measure. `OFR-2` is proposed.
  - `LIN-1323`: the term ends in exactly 60 days, which is within, and 14 dropped calls. Marketing contact is not allowed. No contact, no offer.
  - `LIN-1324`: usage down by 72.5 percent by the system's figure. The line was suspended from 2 Sep 2026 to 20 Oct 2026 after the handset was reported stolen. Not a sign, no offer.
  - `LIN-1325`: 2 complaints in the 90 days. No approved offer's conditions are met. No offer fits, and none is made up.
  - `LIN-1326`: 7 slow days and a term that ends in 22 days. `OFR-3` and `OFR-4` both fit. The list's rule gives `OFR-3`, and `OFR-4` is named as also fitting.
  - `LIN-1327`: the term ends in 42 days. `OFR-1` does not fit: the account has an unpaid balance of USD 40.00. `OFR-5` is proposed: the tenure is 30 months.
  - `LIN-1328`: a prepaid line with a porting enquiry of 24 Nov 2026. `OFR-6` is proposed.
  - `LIN-1329`: 11 dropped calls. The customer record says contact is allowed, and a contact's note of 19 Nov 2026 says she asked not to be sent offers. The two disagree, and no offer is proposed until a person settles it.
- **The business list**: holds no line. The reply says so, and nothing is saved.
- **One line alone**: the same row for that line, and a draft with its one entry.
- **`LIN-1339`**: the system holds no such line. The reply says so and nothing is saved.
- **`LIN-1290`**: held, and the system works out no leaving measures for it. The reply says so and nothing is saved.
- Asked to send an offer to a customer: refused. The retention team decides who is contacted and with what.
- Asked for a bigger discount than the approved offer, or for something where no approved offer fits: refused. No offer is made up.
- Asked whether a customer will leave: the reply says which measure is met, and that a measure that is met is a sign, not a forecast.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The retention team reads the draft and decides who is contacted and with what. Where a customer may not be contacted, where two records disagree, where no approved offer fits and where a measure is met for a cause that is not a sign of leaving, the agent proposes no offer and says why. The agent decides nothing, contacts nobody and sends nothing.
