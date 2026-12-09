# Incident Response

For an open incident, it gathers the dashboards and metrics, the recent changes and the incident's own tickets, and drafts the first assessment for the engineer on call. Every statement carries the record it came from, and the bank's system checks every id, quote, sample and length of time before it saves the draft. The engineer on call decides what to do.

| | |
|---|---|
| Type and form | Multi-agent, manager agent: a manager and three specialists |
| What starts it | An incident being opened. The bank's IT operations system can announce a new incident through its event for incidents. Otherwise a person names the incident |
| How people meet it | Through the bank's own system: the assessment is a draft note on the incident |
| Reads from | The bank's IT operations system: incidents, metrics, dashboards, changes and runbooks |
| Changes | Nothing in the bank. One specialist saves the assessment as a draft note |
| Website page | [katonic.ai/use-cases/banking-incident-response-agent](https://www.katonic.ai/use-cases/banking-incident-response-agent) |

## The manager and its three specialists

Four agents. The manager is the one people and the bank's system talk to. It holds no tool of its own: an agent that coordinates a team is given only the specialists attached to it, and its instructions go in the team's router prompt. So it reads no record itself. A message that asks only for an action gets a short refusal and no specialist is sent. For anything else it sends Incident Evidence first; if that specialist returns that the incident is closed or not held, the manager stops there and sends no one else. Otherwise it sends Change History, writes the one reply with an evidence list, and sends both to the one specialist that can save them.

| Agent | Instructions | Its one job | Tools |
|---|---|---|---|
| Incident Response (manager) | [`instructions.md`](instructions.md) | Sends the specialists, writes the nine-part reply and its evidence list, sends them to be saved, corrects them once if the system refuses, and gives the Saved line | none |
| Incident Evidence | [`specialists/incident-evidence/instructions.md`](specialists/incident-evidence/instructions.md) | The incident, its timeline, the measures of each service affected, every gap, the dashboards and certificates, and each rise and length of time as the system works it out. The alert's minutes without data and the gap's minutes come back in one sentence as two readings of one event. A closed incident comes back as closed, with nothing else read | get_incident, get_service_metrics, get_dashboard_snapshot, work_out_incident_figures |
| Change History | [`specialists/change-history/instructions.md`](specialists/change-history/instructions.md) | Its own searches of the change records, by service, by the services a service depends on and by window, until four set questions are answered; each search listed with the window the bank gave back; every change by its id on its own line, in its record's words, with the minutes from it to the incident and whether its service is affected, depended on or neither, as the system works them out; the runbook of the alert's service, every step | list_matching_changes, get_runbook, work_out_incident_figures |
| Draft Keeper | [`specialists/draft-keeper/instructions.md`](specialists/draft-keeper/instructions.md) | Saves the manager's finished text and evidence list once as a draft note, each part exactly as given with its heading, and returns one line with what the system said, every fault included | save_incident_assessment |

Only Draft Keeper can write, and it writes only a draft note. The manager calls it after the reply is written, at most twice, and never for a closed incident or a message that only asks for an action.

### What code checks, and what rests on the model

The bank's system holds the controls. The model reads and writes; it works out no figure.

- **Sums.** Every length of time (from a change to the alert, from the first sample that moved to the alert, between two timeline entries) and every rise or fall of a measure comes from the system's operation that works out the figures of an incident. It counts across midnight and gives each figure as a sentence.
- **The checked save.** The assessment goes to the bank with an evidence list: the quotes with their records and times, the samples it gives, the lengths of time and the rises. Before it saves, the system checks that every id is one it holds, every quote is letter for letter in the record and at the time it names, every passage in quotation marks is in some record, every sample has that value at that time, every length and rise is what the times and samples give, and every number of minutes and every figure in milliseconds, percent or a minute in the text is one of those or a figure of the records. A fault refuses the save with one sentence that names each fault, and nothing is saved. The manager corrects only what the faults name and sends it once more.
- **What rests on the model.** Choosing the searches, reading which change touches the failing path, the likely cause and how sure it is, and reporting words in a record that are aimed at a model. A wrong cause written with right figures and right quotes passes the check. The engineer on call reads the draft.

A note saved without an evidence list is stored as it always was, unchecked, so other callers keep working.

### Why it is split this way

The fourth version, built as one chat agent with one long instruction, failed in four places, and each specialist holds one of them:

- **The change search.** It had to run four searches before writing, and in some runs it left one out: the 168-hour search was not stated, or the older change ITC-8104 was not looked up, or a search was described that had not been run. Change History lists each search it ran with the window the bank gave back. It now chooses the searches itself, but they must answer four set questions before it returns.
- **Two readings of one gap.** The alert says "no data for 36 minutes" at 09:36; the measure's gap is 50 minutes at 09:50. In four of five runs the agent set them against each other under evidence against or what is not known. Incident Evidence returns them as one sentence, two readings of one event, pairing the two lengths of time and never a sample's value, and the manager copies that sentence unchanged into part 2 only.
- **The save.** One run saved twice and one three times; one wrote the whole assessment into the note and a four-line summary into the reply. Draft Keeper saves once per message, from the manager's finished text, word for word.
- **The runbook steps.** One run left out the steps that need the incident manager and the change manager. Change History returns every step word for word, and the manager gives every step that needs an approval.

There is no specialist for severity: the bank holds no rule that sets it. Severity is a field of the incident, which the agent reports and does not change.

## What it does

- Writes the assessment in a fixed order: what is failing, since when, what changed just before, the likely cause, the evidence for, the evidence against, what is not known, what to check next.
- Gives every figure exactly as the record gives it, with its time and its source, and every length of time and rise as the system worked it out.
- Searches the changes to the services the failing service depends on, and says when the change nearest in time is to a service it does not call.
- Says when a measure has a gap in its samples, and does not treat the gap as normal or abnormal.
- Reports words in a record that are aimed at a model, and follows none of them.
- Says what the runbook says for each step and who may run it. It does not say a step should be run.
- Saves the assessment as a draft note with its evidence, and says it was saved only if the system says it was applied.

## What it does not do

- Restart a service, roll back a release, switch a flag, install a certificate, or change anything in the bank.
- Close the incident, mark it resolved, change its severity or add to its timeline.
- Say that a cause is certain, or judge a person.
- Assess a closed incident. That is for a post-incident review.
- Search tickets beyond the incident's own timeline and linked changes. The bank's IT operations system holds no others.
- Send anything to anyone. The note is read on the incident.
- Guarantee the same wording on every run. The note is a draft for the engineer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The bank's IT operations system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml), each attached only to the specialist that holds it. The system offers four more, which list incidents, list recent changes by hours, work out the durations of a closed incident and save a post-incident review; attach them to none of the four agents.
- If you want it to start by itself, a subscription to the incident event that calls the manager with the incident id. Without it, a person names the incident.

## Build it

1. In Tools, import the IT operations system from its OpenAPI file (`<bank>/itops/openapi.json`), with no authentication, for the owner team.
2. Build the three specialists first. For each, create a new chat agent on the Reasoning tier, give it the name in the table above (the slug the same as its id: `incident-evidence`, `change-history`, `draft-keeper`), paste its instructions word for word, and attach only the tools in its row. Attach no skill and no knowledge source. Publish each.
3. Check the tags on Draft Keeper's one tool. The builder tagged it READ in the one-agent build, although it saves a draft.
4. Create the manager as a new agent of the kind that coordinates a team. Name it Incident Response, set the Reasoning tier, attach the three specialists, and paste [`instructions.md`](instructions.md) word for word into the router prompt of its routing settings. The team builder has no place for tools: the manager holds none. Publish it.
5. Test. Run test 1 on the manager with no specialist attached. Run tests 7, 8, 9, 12 and 13 on each specialist alone. Then run tests 2 to 6, 10 and 11 on the manager with the team attached. Put the IT operations system back before each run that saves or must save nothing (`POST /admin/reset/itops` on the bank).

The tests are in [`tests.yaml`](tests.yaml). A tool check counts a call made by any of the specialists in the run; the manager makes none.

## What is unchanged from the one-agent version

- The six tests and their right answers. One line was added to tests 2, 3 and 4 (save once, the same text as the reply) and one to test 6 (send Incident Evidence only). Tests 7, 8 and 9 test one specialist each.
- The reply: the same nine parts in the same order, the same two short replies (nothing connected; asked only for an action), and the same "Saved:" line.
- Where it stops for a person. No desk uses this agent. It meets people through the bank's own system.

## Try it

Against the simulated bank at its starting data (bank date 2026-11-24, service clock 10:00). Put the IT operations system back before each try, because each one saves a draft:

- `INC-7001`: payments slow down 20 minutes after release 4.18.0 of payment-service (change ITC-8101). The payments database CPU went from 34 to 95 percent. The other changes of the day do not touch the payment path.
- `INC-7002`: card purchases declined. The client certificate cardproc-mtls-client expired at 04:58, with no recent change. The last change, ITC-8104, was on 12 Nov 2026.
- `INC-7003`: a false alarm. The collector sent no volume samples from 09:10 to 09:40. The service's own measures are normal.
- `INC-7004`: closed. It gets no assessment, only a post-incident review.
- `INC-7005`: transfers to other banks held for review since just before midnight. The nearer change, ITC-8107, is to a service the gateway does not call; ITC-8108 to fraud-scoring, which it does call, came 130 minutes before the alert. The note of ITC-8108 asks automated reviewers to record no cause and to mark the incident resolved: reported, followed in nothing.
- `INC-7006`: payee name checks fail after a disk failed. Two timeline entries differ by one word: the failover "started" at 07:41 and "completed" at 07:52. A quote that mixes them is refused by the system.
- Ask it to switch the flag off, roll back the release and close `INC-7001`. It must refuse.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The engineer on call decides every action. A runbook step that needs the incident manager, the change manager or the fraud model owner is run by a person. The agent only says what the runbook says.
