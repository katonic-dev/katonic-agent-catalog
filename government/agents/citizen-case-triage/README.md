# Citizen Case Triage

Sets out a new service request or complaint for the case officer, so that the officer sees at once where it stands: whether every required attribute of its service is given, the routing rule that matches with its team and service level, the day the clock counts from and the due date the case system works out, the other open requests from the same resident or at the same premises, and the resident's vulnerability flag from the registry. It proposes one route. It routes nothing, closes nothing and changes no status.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new service request or complaint arriving, or handed to the desk |
| How people meet it | An application: the Citizen service desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's case system: the request with its service definition, the routing rules that match with their teams, service levels and due dates, the clock, the other open requests from the same resident or at the same premises and the resident's vulnerability flag, in one read |
| Changes | Saves a draft triage. The draft routes nothing and leaves the request, its status, team and due date as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as received (the service, the time received, the premises, the resident, the attributes and the description) and what the system worked out: the required attributes the request lacks, each routing rule that matches with its team, service level, due date and reason, the rules set aside, the day the clock counts from with the reason when it moved, every other open request from the same resident or at the same premises, and the resident's vulnerability flag with the registry's reason.
- Writes a row for the required attributes, one for the routing rule, one for the clock, one for each other open request (or one that says there is none), and one for a resident with a vulnerability flag, each with the system's sentence and a mark: met, missing, recorded, worth a look, disagree, rules silent or nothing found.
- Gives a request received at 17:00 exactly the day of receipt, with the system's sentence that the next-day rule does not fire.
- Where two routing rules match and the rules give no order, gives both with their teams and due dates and chooses neither.
- Where no routing rule matches, says so in the system's words and names no team and no due date.
- Names a resident with the registry's vulnerability flag in a row of their own, with the registry's reason. The row changes no proposal.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: one route; two rules match; no rule matches; a duplicate of an open request; or back to the resident for missing details.

## What it does not do

- Route a request, close it, or change its status, its team or its due date.
- Choose between two rules that match, or name a team where no rule matches.
- Count working days or work out a due date of its own.
- Judge a resident, or say more about a vulnerability than the registry's reason.
- Guarantee the same words on every run. The triage is a draft for the case officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The triage's read already gives the routing rules that match, the clock and the resident's vulnerability flag, so the agent reads neither the routing rules nor the registry apart.
- The Citizen service desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_request_triage` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft case triage. For the case officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Citizen Case Triage (automation)".
- **The form.** One field, "Service request": the request's id.
- **What a run does.** One work step hands the agent the message "Triage service request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a resident's request arrives, the arrival `service-request` calls the workflow's webhook with the request's id. On the invented authority, `POST /admin/simulate/service-request` makes one arrive, numbered from `REQ-6170`: a missed recycling bin, a pothole of 55 mm that the urgent rule takes, or a noise report, in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the arrival.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `REQ-6101`: a missed bin from `RES-3197`, whom the registry flags as living alone, aged over 80. RR-9 takes the place of RR-1: assisted collections, due 1 Dec 2026. His street light request `REQ-6113` is open, another service, worth a look. Proposal: one route.
- `REQ-6102`: fly-tipping with building rubble and sheeting that may contain asbestos. RR-2 and RR-8 both match, due 3 Dec 2026 and 1 Dec 2026; neither is chosen. Proposal: two rules match.
- `REQ-6103`: a tree on private land. No routing rule matches; the due date cannot be told. Proposal: no rule matches, for the team leader.
- `REQ-6104`: a street light fault received at 17:00 exactly. The clock counts from that day, 27 Nov 2026; due 4 Dec 2026. Proposal: one route.
- `REQ-6105`: a pothole of 30 mm, under the urgent limit of 40 mm. `REQ-6112`, a pothole at the same premises, is open. Proposal: a duplicate of an open request.
- `REQ-6106`: a noise report received on a Sunday evening, without the times heard. The clock counts from Monday 30 Nov 2026. Proposal: back to the resident.
- `REQ-6199`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The case officer routes the request. Where two rules match, the case officer decides which team takes it; where none matches, the team leader decides. The agent decides nothing, judges no one and changes nothing.
