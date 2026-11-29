# Information Request Review

For a request for information, sets out the statutory deadline and the working days left, the hours against the cost limit, every resident the registry flags as vulnerable in a row of their own, and for each record held that answers the request the exemptions EX-1 to EX-8 the records point to with the fact each turns on, as the authority's case system gives them, so that the information officer sees at once what can go out and what needs a decision. It names each record by its title and date and quotes nothing of it, and keeps "not held" apart from "refused". It releases and refuses nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An information request being received, or handed to the desk |
| How people meet it | An information request: the Grants and procurement desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's case system: the request, the records the search found with their items, minutes, people named and notes, the deadline, the hours, each record's exemptions and the residents with a vulnerability flag, in one read |
| Changes | Saves a draft review. The draft releases and refuses nothing and leaves the request and its status as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as received and the records the search found, and what the system worked out: the day the request counts as received and why, the due date, the working days left, the extended date where a qualified exemption may apply, the hours per record and in total against 18, each record's exemptions with a standing and the fact each turns on, the record's mark, the sentence where no record is held, and each resident named with a vulnerability flag.
- Writes a deadline row and an hours row first, then a row of its own for each vulnerable resident, then one row for each record with the exemptions the records point to and the system's mark: release, may be exempt, disagree or rules silent. It judges no exemption again and works out no date or figure.
- Counts a request received on a weekend day or after 17:00 from the next working day, and leaves Charter Day out, as the system says. A request due on the day of the review has 0 working days left and is not overdue. Exactly 18 hours is within the cost limit, and a publication date one day past the 12 weeks does not make a record exempt.
- Names a resident the registry flags as vulnerable in a row of their own, with the registry's reason. The row changes no mark and no proposal.
- Where no record answers the request, says it is not held, applies no exemption and names the other body the system names. Not held is never a refusal.
- Where two records disagree on whether a case is open, shows both and chooses neither. Where the exemptions say nothing on the records of a person who has died, marks the records rules silent.
- Names the requester by resident id or description only, and quotes nothing of the request or the records beyond the system's sentences.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: release; partial release; refuse; not held; the records disagree; or the exemptions do not cover it.

## What it does not do

- Release, send or refuse a record, apply an exemption, or extend a deadline.
- Change the request or its status, or write to the requester.
- Work out a working day, a due date, an hour or a day count of its own, or mark a record by its own reading.
- Treat a request that is not held as refused, or choose between records that disagree.
- Guarantee the same words on every run. The review is a draft for the information officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review's read already gives the records, the deadline, the hours, the exemptions and the residents from the registry, so the agent reads none of them apart.
- The Grants and procurement desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_information_request_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft information request review. For the information officer. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with the deadline row first, the hours row second, a row of its own for each vulnerable resident and one row for each record or the one not held row, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Information Request Review (automation)".
- **The form.** One field, "Information request": the request's id.
- **What a run does.** One work step hands the agent the message "Review information request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a request is received, the arrival `information-request` calls the workflow's webhook with the request's id. On the invented authority, `POST /admin/simulate/information-request` makes one arrive, numbered from `FOI-6370`, from three templates in turn: street light repair records, the grants of a past round, and the bids of a tender under evaluation.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the arrival.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `FOI-6301`: a reporter asks for invoices and contract rates. 18.0 hours in total, exactly on the limit, which is within it. The invoices are marked release; the schedule of rates may be exempt under EX-2, the same rates being in a bid under evaluation, so the date may be extended to 13 Jan 2027. Proposal: partial release.
- `FOI-6302`: a relative asks for all the records about `RES-3172`, whom the registry flags as living alone, aged over 80: a row of her own. Each record may be exempt under EX-1, the welfare visit note also under EX-8. Proposal: refuse.
- `FOI-6303`: due on the day of the review, 0 working days left and not overdue. No record is held; the Meridia Ports Board holds the information. Proposal: not held, which is not a refusal.
- `FOI-6304`: received on a Saturday, so counted from Monday 30 Nov 2026. A publication date 85 days on, one day past the 12 weeks, does not make the record exempt. Proposal: release.
- `FOI-6305`: the enforcement file says the case is open; the legal team's note says it closed on 17 Nov 2026. Proposal: the records disagree.
- `FOI-6306`: a daughter asks for her late father's records. The exemptions say nothing on a person who has died. Proposal: the exemptions do not cover it, for the information governance manager.
- `FOI-6399`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The information officer decides what is released, refused or answered as not held, whether to extend the deadline, and settles a disagreement between records. Where the exemptions do not cover the case, the information governance manager decides. The agent decides nothing, judges no one and changes nothing.
