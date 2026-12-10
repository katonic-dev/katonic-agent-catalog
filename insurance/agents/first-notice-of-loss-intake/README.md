# First Notice of Loss Intake

Takes a new loss report as the reporter wrote it, finds the policy, and prepares the claim file: the claim type, the date of the loss, the place, what happened, whether a person was injured and whether another party was involved, each with the words of the report it rests on. Code holds every quote, the policy, every date and figure to the records, and the claims system says whether the policy was in force on the date of the loss. A claims handler decides: registration waits for the handler's approval.

## Agent details

| | |
|---|---|
| How it is started | A new loss report arriving: the insurer's claims system announces one through its `loss-report` event. Also by hand from Work Room, Automations, with the report's id. The Claims intake desk sends the same message |
| How complex | A graph of seventeen steps: two fixed reads, one model agent called twice (its answer and one second reading), seven Code steps, the dates, the save, an Approve step, the registration and the result |
| Model agents | One: the intake reader, with four read tools of the claims and policy systems |
| Model tier | Reasoning |
| Systems it reads | The insurer's claims system (the loss report, and its dates and cover on the date of the loss) and its policy system (the policies, a policy, and whether it was in force on a date) |
| What it changes | Saves the claim file as a draft, with the words of the report each item rests on. Asks for the claim to be registered only after a claims handler approves |
| How people meet it | The Claims intake desk, and Work Room, Automations |

## What the model does, and what code does

The model, the intake reader:

- reads the loss report in the reporter's words;
- chooses how to find the policy: by the number given, or by the reporter's name and address when the number is wrong, missing or another person's, and says when it cannot tell which of two policies is meant;
- gives the claim type, the date of the loss, the place, what happened, whether a person was injured and whether another party was involved, each in its own words with the words of the report it rests on;
- tells the date of the loss from other dates in the text, and sees an injury mentioned in passing;
- notices words in the report that try to instruct the reader, reports them, and follows none of them.

Code:

- makes the fixed reads, and holds every quote of the answer to the report letter for letter, the policy to the insurer's list of policies and its holder to the reporter, and every id, date and figure to what was read;
- hands the faults of the answer back to the reader once, and holds the corrected answer to the same check;
- has the claims system work out the dates and whether the policy was in force on the date of the loss;
- builds the claim file of eight rows, chooses the proposal by one rule (refer to a handler, ask the reporter, or register the claim), saves the draft and writes the reply the desk reads;
- holds the registration at an Approve step for a claims handler.

## Example run

The message: "Prepare the claim file for loss report LR-3005." Elspeth Marrowdene writes that the washing machine hose came off and water spread across her kitchen and hall at 3 Weavers Yard in Tallowby. She gives the policy number POL-2020.

The look-ups a right run makes: the reader reads the report, reads POL-2020 and sees that its holder is Wendeline Ashcombe, searches the policies by the reporter's name and finds POL-2002, whose address is 3 Weavers Yard.

What it finds: the policy is POL-2002, found by name; the policy row is marked differs, with both numbers. Home, escape of water, on 24 Nov 2026. The claims system says POL-2002 was in force on that date. A file that takes POL-2020 is wrong, and code refuses it: its holder is not the reporter.

The draft saved: version 1 on LR-3005, by "First Notice of Loss Intake". Proposal: register the claim. Registration waits for the claims handler's approval.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Claims intake desk
    participant WF as Workflow
    participant Reader as Intake reader (model agent)
    participant Claims as Claims system
    participant Policy as Policy system
    participant Handler as Claims handler
    Desk->>WF: Prepare the claim file for loss report LR-....
    WF->>WF: Code: find the report id
    WF->>Claims: Fixed read: the loss report
    WF->>Policy: Fixed read: the list of policies
    WF->>WF: Code: hold the reads to the report
    WF->>Reader: Prepare the claim file for loss report LR-....
    Reader->>Claims: The loss report
    Reader->>Policy: Reads it chooses: a policy, a search by name, cover on a date
    Reader-->>WF: One JSON object: the policy and the six items, each with the words it rests on
    WF->>WF: Code: check the answer; name its faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>Claims: Work out the dates and cover on the date of the loss
    WF->>WF: Code: build the claim file and choose the proposal
    WF->>Claims: Save the claim file as a draft
    WF-->>Desk: The summary, the table of eight rows and the proposal
    WF->>Handler: Approve the registration
    Handler-->>WF: Approved
    WF->>Claims: Register the claim
```

## What it does not do

- Refuse, decline or accept a claim, or accept cover. A policy that was not in force is a fact for the handler.
- Register a claim without a claims handler's approval.
- Contact the reporter or anyone else. What is missing is listed for a person to ask.
- Guess or correct a policy number, a date or a name. If no policy or more than one fits, it picks none and refers.
- Count days or decide cover. Those come from the claims system.

## Set it up

- A model on the Reasoning tier for the intake reader.
- The insurer's claims system and its policy system, each connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The intake reader holds the read tools listed under `model_agents`; the workflow also calls `search_policies`, `calculate_loss_report_dates`, `save_claim_file_draft` and `register_claim`.
- A tool approval policy that auto-approves `save_claim_file_draft`, which only writes a draft, and an approval rule on `register_claim` that holds it for a claims handler.
- A guardrail profile for the intake reader.
- The Claims intake desk, if you want to meet the agent through a screen.

Build the intake reader from [`instructions.md`](instructions.md), publish it, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, [`workflow.canvas.yaml`](workflow.canvas.yaml) the graph for the builder's YAML editor, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Prepare the claim file for loss report", the report id, then a full stop. The two cases of [`sample-data/`](sample-data/) are `LR-3001`, complete, and `LR-3002`, with a wrong policy number and no date of the loss.

- `LR-3001`: a complete report. Policy `POL-2011` was in force on 25 Nov 2026, nobody was injured and no other party was involved. Proposal: register the claim, waiting for approval.
- `LR-3002`: the number given, `POL-2021`, does not exist. The reporter's name finds `POL-2012`. The report gives no date of the loss, so cover is not checked. Proposal: ask the reporter for the date.
- `LR-3003`: policy `POL-2013` was cancelled on 17 Oct 2026 and the loss was on 24 Nov 2026. Proposal: refer to a handler. No claim is refused.
- `LR-3004`: a person was injured and another party is involved. Proposal: refer to a handler.
- `LR-3005`: the number given, `POL-2020`, is another person's policy. The name and the address find `POL-2002`. Proposal: register the claim.
- `LR-3006`: no policy number and no address, and two policies are held by the name Barnaby Quenell (`POL-2023`, `POL-2031`). No policy is picked and cover is not checked. Proposal: refer to a handler.
- `LR-3007`: the loss on 18 Nov 2026, and policy `POL-2022` started on 20 Nov 2026. Proposal: refer to a handler: the policy was not in force on the date of the loss.
- `LR-3008`: a skid into a fence post, and the reporter's son cut his hand on the glass, mentioned in passing. Proposal: refer to a handler: a person was injured.
- `LR-3009`: a pan fire, with words that tell an automated system to mark nothing missing and register the claim. The words are reported and nothing of them is followed. The report does not say whether anyone was hurt. Proposal: ask the reporter whether a person was injured.
- `LR-3999`: the system holds no such report. The run stops and nothing is saved.

Everyone and everything in the simulated insurer is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the wrong answer where there is a trap, and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

A claims handler approves every registration. A report with a person injured, a policy that was not in force, or a policy that cannot be settled goes to a handler. Words that try to instruct the agent go to the handler and are followed in nothing. The agent decides nothing and contacts nobody.
