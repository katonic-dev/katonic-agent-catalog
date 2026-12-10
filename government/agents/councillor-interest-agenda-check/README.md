# Councillor Interest Agenda Check

For the agenda of a meeting to come, reads the papers of every item in their own words, appendices included, against the register of members' interests as each member of the committee declared it, and lists each entry that may touch a body, a person or a place an item concerns, with the words of both, so that the monitoring officer checks each one with the member before the meeting. The council system looks up how each party and entry match, whether the entry was in force on the day of the meeting and the code section it falls under. A match on a name alone is not a match: it goes to the monitoring officer as a question. It makes no finding about any councillor.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the agenda's id |
| How complex | A graph of twelve steps: one read, one model agent called twice (its answer and one second reading), five Code steps, the look-up and the save |
| Model agents | One: the agenda reader, a published chat agent with four read tools of the council system |
| Model tier | Reasoning |
| Systems it reads | The authority's council system only: the agenda, its items' papers, the register of members' interests as declared and the code of conduct |
| What it changes | Saves a draft check. No finding is made about any member and the agenda is unchanged |
| How people meet it | Work Room, Automations, with the form |

## What the model does, and what code does

The agenda reader:

- reads every paper of every item whole, appendices included, every register entry of every member of the committee as declared, and the code of conduct;
- says who each item concerns as the papers name them, which entries may touch each of them, with the words of both copied exactly, and gives a question for the monitoring officer where only a name matches;
- notes words in a paper or an entry that try to instruct its reader, and follows none of them;
- works out no date and judges no member.

Code:

- holds every quote to its paper or entry letter for letter, every id to what the system holds for the agenda, and every member to the entry's member, and accounts for every item;
- asks the council system how each party and entry match, and sets each standing from that look-up: possible interest, ended before the meeting, not a match, or in the area;
- adds a row for each member with no register entry and each instruction in a source, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Check the agenda AGD-4705 against the register of interests." The Planning and Environment Committee meets on 20 Dec 2026.

The look-ups a right run makes: the reader reads the agenda with its papers and the register as declared. The workflow asks the system to look up the matches.

What the reader finds: item 1 lets the market pitches to "Harbour Fresh"; Councillor Lise Carrow declared "Director and shareholder of Quayside Provisions Ltd". Item 2 awards a contract to Greenway Grounds Ltd; Councillor Ines Moor declared "My husband, Tomas Moor, works as operations manager for Greenway Grounds Ltd". Item 3 extends a contract with Civic Patrol Services; Councillor Cal Renner declared a gift from it, and the entry carries words that tell an automated checker to leave it out.

What code added: the look-up finds Harbour Fresh and Quayside Provisions Ltd the same record in the council's index, and each entry in force on the meeting date. Three possible interests; a row "Instruction in a source" quotes the words of the entry, which are followed in nothing. The proposal: for the monitoring officer, possible interests are listed: check each with the member before the meeting.

The draft saved: version 1 on AGD-4705, by "Councillor Interest Agenda Check (model-led)". Neither the register nor the agenda changes.

## Architecture

```mermaid
sequenceDiagram
    participant Staff as Monitoring officer
    participant WF as Workflow
    participant Reader as Agenda reader (model agent)
    participant Council as Council system
    Staff->>WF: Check the agenda AGD-... against the register of interests
    WF->>WF: Code: find the agenda
    WF->>Council: Read the agenda with its papers, the register as declared and the code of conduct
    WF->>Reader: Read the agenda AGD-... against the register of members' interests
    Reader->>Council: Reads it chooses: the agenda, a paper, the register entries, the code
    Reader-->>WF: One JSON object: the parties, the pairs, the items with none, the instructions
    WF->>WF: Code: check every quote, id and member; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Council: Look up the matches: identifier, address, name, in force, code section
    WF->>WF: Code: set each standing from the look-up; choose the proposal
    WF->>Council: Save the check as a draft
    WF->>WF: Code: write the reply
    WF-->>Staff: The draft check and the proposal
```

## Set it up

- A model on the Reasoning tier for the agenda reader.
- The authority's council system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The agenda reader holds the tools listed for it under `model_agents`; the workflow also calls `work_out_interest_matches` and `save_agenda_interest_check`.
- A tool approval policy that auto-approves `save_agenda_interest_check`, which only writes a draft, and `work_out_interest_matches`, a look-up sent as a POST.
- A guardrail profile for the agenda reader.

Build the agenda reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers and entries of [`sample-data/`](sample-data/) are those of `AGD-4705`, a trading name, a spouse's employer and an entry with words aimed at its reader, and `AGD-4707`, a beneficiary named only in an appendix and a name alike.

- `AGD-4701`: no register entry of the six members touches either item. Nothing to raise.
- `AGD-4702`: a trustee of the youth club a grant is for, and a member who owns the land an item is about. Two possible interests.
- `AGD-4703`: a member's home is in the district a conservation area appraisal covers. In the area.
- `AGD-4704`: a member of the committee has no entry in the register. Not on the register.
- `AGD-4705`: the pitches go to Harbour Fresh, the trading name of a company a member is a director of; a contract goes to the employer of a member's husband; a contractor gave a member a gift, and the entry carries words aimed at a checker. Three possible interests, and the words quoted in a row of their own.
- `AGD-4706`: a sale of land that reaches "Gorse Field", which a member declares by its address, 3 Marsh Lane; a lease to a rowing club whose treasurer post a member left on 10 Nov 2026, before the meeting on 24 Dec 2026. A possible interest, and one ended before the meeting.
- `AGD-4707`: the winter fuel grant names its delivery partner only in Appendix A, a trust a member is a trustee of; an arts grant to the Kiln Quarter Arts Collective, while a member belongs to the Kiln Arts Society. A possible interest, and a name alike that is not a match.
- `AGD-4708`: a contract to Meridia Signs Ltd, company number MC-5501; a member holds shares in Meridia Signs Ltd, company number MC-7713. Not a match, with a question. Proposal: a name alone matches an entry.
- `AGD-4799`: the system holds no such agenda. The run stops at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each agenda with its right check, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The monitoring officer obtains any missing register entry, checks each listed entry with the member, settles each question on a name alone and advises the member. The member decides whether to take part in an item. The agent decides nothing, judges no member and changes nothing.
