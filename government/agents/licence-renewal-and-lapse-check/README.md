# Licence Renewal and Lapse Check

For a month, lists the licences that expire in it and the licences already expired and not renewed, and sets out for each what the records show: the renewal, the conditions, the money owed, the inspection, the holder against the registry's owner, and the last day to renew and the last day of the grace period the authority's licensing system works out, with the one action the renewal rules give. So the licensing officer sees the month's renewals in one list. It renews nothing, records no lapse and sends no reminder.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first working day of each month at 07:00, for that month, or the licensing officer |
| How people meet it | A renewal list: the Licensing desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's licensing system: the month's renewal list, or the renewal of one licence, with each licence as issued, the holder and the registry's owner, the conditions, the money owed, the last food inspection, the last days and the action, in one read |
| Changes | Saves a draft renewal list. The draft renews no licence, records no lapse, sends no reminder and books no inspection |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month's list, every time. One read gives every issued licence that expires in the month and every licence already expired with no renewal received and no lapse recorded, each with the licence as issued and what the system worked out: the holder and the registry's owner and whether they match, the last day to renew, the last day of the grace period of 10 working days, whether it has lapsed and from which day, each condition, the money owed with the days past due, the last food inspection, and the action with its rule.
- Writes one row for each licence, with the system's sentences and its action: the licence has lapsed, records disagree, ask for the money owed, ask for the outstanding conditions, book an inspection, send a late reminder, send a renewal reminder, or renewal in hand. It judges no action again.
- Shows a licence whose grace period ends on the day of the check as not lapsed, with the system's sentence.
- Where the holder named on a licence is not the registry's owner, shows both and chooses neither.
- Lists only the licences the system gives: a licence that expires one day after the month is not on it.
- Reads one licence alone when asked by hand.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every licence has an action, or a record to settle first.

## What it does not do

- Renew a licence, record a lapse, send a reminder, ask a business for money or conditions, or book an inspection.
- Change a licence.
- Count a working day, a grace period or a window of its own.
- Choose between the licence's holder and the registry's owner.
- Guarantee the same words on every run. The list is a draft for the licensing officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's licensing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The month's list and the read of one licence already give the registry's owner, the money owed, the inspection and the action, so the agent reads neither the renewal rules nor the registry apart.
- The Licensing desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_renewal_list` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft renewal list. For the licensing officer. Not issued.", a seven-column table (the first column is # and the seventh is called Mark and holds the action) with one row for each licence, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Licence Renewal and Lapse Check (automation)".
- **The form.** One field, "Month", not required: a month and year such as March 2027, or left empty for the month of the day of the check.
- **What a run does.** One work step hands the agent the message "Check the licences due for renewal in" with the month. It is the same message the month tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word. A single licence is asked in a chat with "Check the renewal of licence" and its id.
- **What else starts it.** A clock, on the first working day of each month at 07:00. A schedule carries fixed values and cannot carry the month it runs in, so it leaves the field empty. The licensing system reads the month's list with no month as the month of the authority date, and names the month it read.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each month test, the draft the authority holds after each, and one real start by the clock.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- December 2026: eight licences. `LIC-5201` has an outstanding condition from a finding of 27 Nov 2026; `LIC-5202` names a holder the registry no longer gives as owner (records disagree); `LIC-5203` needs an inspection; `LIC-5204` a renewal reminder; `LIC-5205` has a fee 61 days past due; `LIC-5206` lapsed from 14 Nov 2026; `LIC-5207`'s grace period ends on the day of the check, so it has not lapsed; `LIC-5208` expires on 31 Dec 2026 and its renewal is in hand. `LIC-5209`, which expires on 1 Jan 2027, is not listed. Proposal: a record to settle first.
- January 2027: `LIC-5206`, `LIC-5207`, `LIC-5209` (renewal in hand) and `LIC-5210` (renewal reminder). Proposal: every licence has an action.
- No month, as the clock's run sends it: November 2026, the month of the day of the check, with `LIC-5206` lapsed and `LIC-5207` in its grace period.
- `LIC-5203` alone: one row, book an inspection.
- `LIC-5299`: the system holds no such licence. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The licensing officer decides each action: renews a licence, records a lapse, sends the reminders, asks for money or conditions and books an inspection, and settles which of the licence's holder and the registry's owner stands. The agent decides nothing and changes nothing.
