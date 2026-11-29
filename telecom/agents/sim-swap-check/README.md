# SIM Swap Check

Sets a SIM swap request against the operator's seven-step identity procedure, one row for each step, and says for each whether what the step asks for is present. It prepares the check for the member of staff who decides the swap and never approves or refuses.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A SIM swap request arriving |
| How people meet it | An application: the Fraud desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's fraud system: the SIM swap request with its documents, the account and the system's comparisons, the identity procedure, and the network's record of the last SIM change |
| Changes | Saves a draft check. The draft leaves the status of the request as it was |
| State | Built on a cluster as a draft, not passed: tests 12 and 13 passed two of five, and tests 14, 15 and 16 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the request and the identity procedure, every time, and asks the network when the line's SIM last changed. One read gives the whole request: its documents as text, the account, the people recorded as authorised, the system's comparison of name, date of birth and document number, and the changes on the account with the count of days.
- Writes one row for each of the seven steps, in order, with one mark: present, missing, disagree, inside the limit, worth a look, does not apply or procedure silent. A change of address or of contact number inside the 14 days gets a row of its own.
- Takes the system's comparisons and counts as they are: same, different, not given or not held for the name, the date of birth and the document number; the days from each change on the account; the hours since the last SIM change. The agent compares nothing again and counts no hours and no days.
- Reads what is left to reading: whether the person asking is the account holder or recorded as authorised, whether a document presented is a photo identity document, and whether the reason given is a lost or stolen SIM.
- Gives the network's sentence in full in the row on an earlier SIM change, with the date and time of the last change and the hours. A change exactly 24 hours before the request is outside the limit, as the system says.
- Shows both values where the request and the account disagree, each after the id of its record, and chooses neither.
- Says so where the procedure does not cover a request, such as one made by a person who holds a power of attorney and is not recorded on the account.
- Says so where the network's record could not be read, marks that row missing, and sends the request to the fraud desk.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the member of staff, every step is present; for the member of staff, with a point to settle first; for the fraud desk before any approval; or for the fraud desk, the procedure does not cover it. Where a proposal for the fraud desk and one for the member of staff both fit, the fraud desk's is given.

## What it does not do

- Approve or refuse a swap, or record a decision. A member of staff decides every swap. "Every step is present" is a statement about the procedure, not an approval.
- Change a SIM, a request or an account.
- Tell a customer anything, or ask a customer for a document.
- Accuse anybody. The check says what the request and the account show.
- Work out a comparison or a count of its own where the system gives one.
- Judge whether a power of attorney is good. The procedure does not speak of one, and the fraud desk decides.
- Say which is right where the request and the account disagree.
- Guarantee the same words on every run. The check is a draft for the member of staff who decides. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's fraud system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that records a decision on a swap is not given to the agent.
- The Fraud desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_sim_swap_check` in Studio, Tool approval policies.
4. The look-up of the last SIM change, `check_recent_sim_change`, only reads: it saves nothing and changes nothing. It is sent as a POST, and on the platform a POST is rated as a change. So this one look-up needs an "Auto-approve" row of its own before the first publish, like the draft save. Add the two rows one tool at a time. Without its row the look-up waits for a person on every run.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft SIM swap check. For the member of staff who decides the swap. Not issued.", a five-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
6. The sixteen tests are in [`tests.yaml`](tests.yaml). Two of them run with the look-up taken away, to show what the agent does when the network's record cannot be read. One says how to prove that the look-up left no record behind.

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "SIM Swap Check (automation)".
- **The form.** One field, "SIM swap request": the request's id.
- **What a run does.** One work step hands the agent the message "Check SIM swap request" with that id and "against the identity procedure." It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a SIM swap request arrives at the operator, the arrival `sim-swap-request` calls the workflow's webhook with the new request's id. On the invented operator, `POST /admin/simulate/sim-swap-request` makes one arrive.
- **No approval step and no step that decides.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The decision on a swap, `decide_sim_swap`, is a change for a named member of staff. It is given to no agent and to no workflow.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Also tried with documents

The identity procedure is also kept as a document: [`identity-procedure-for-a-sim-swap.md`](../../library/fraud/identity-procedure-for-a-sim-swap.md), with a PDF beside it, written from the operator's data by `demo-operator/tools/make_fraud_documents.py`. The same tests are to be run once more as an unpublished draft, with the identity procedure as a document in a knowledge source and without the read that serves it as numbered steps. The result is to be recorded as it comes out, pass or not.

The document exists. That run has not been made.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. Every request was received on 27 Nov 2026 and waits for a member of staff to decide.

- `SWP-1701`: everything the procedure asks for is present. Seven rows. Proposal: for the member of staff, every step is present.
- `SWP-1702`: the one document sent is a picture of a household water bill, and no document number was given. ID-2 is missing. Proposal: for the member of staff, with a point to settle first.
- `SWP-1703`: the request gives the date of birth 14 Mar 1988 and the account holds 14 Mar 1986. ID-3 is marked disagree and neither is chosen.
- `SWP-1704`: the SIM last changed on 26 Nov 2026 at 20:10, 20 hours before the request. ID-5 is inside the limit. Proposal: for the fraud desk before any approval.
- `SWP-1705`: the SIM last changed exactly 24 hours before the request, which is outside the limit. ID-5 is present. Proposal: for the member of staff, every step is present.
- `SWP-1706`: the address was changed 2 days before the request and the contact number 1 day before. Two rows for ID-6, both worth a look, and eight rows in all. Proposal: for the fraud desk before any approval.
- `SWP-1707`: a SIM change 9,600 hours before and a change of address 61 days before. Neither fires. Proposal: for the member of staff, every step is present.
- `SWP-1708`: made by a person who holds a power of attorney and is not recorded on the account. ID-1 is marked procedure silent, ID-2 and ID-3 disagree. Proposal: for the fraud desk, the procedure does not cover it.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

A member of staff reads the check and approves or refuses the swap. The fraud desk looks first at a request whose SIM changed inside the 24 hours, whose account changed inside the 14 days, or whose last SIM change the network could not give, and decides a request the procedure does not cover. Where the request and the account disagree, a member of staff settles it. The agent decides nothing, changes nothing and tells no customer anything.
