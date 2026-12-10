# Investigation Case File, the workflow form

This agent is autonomous: it decides which reads to make, in what order and how many, from what each read returns. This form keeps that. A workflow starts it when a claim is referred to the investigations desk, hands the claim to the agent in an Agent step, and then checks in code what the agent saved. Use it when a referral should find the case file already built when the investigator opens it. The chat form in the folder above is the same agent, and is the place for a person's follow-up question or for a request the agent must refuse.

Why a workflow and not only a chat: nobody types to this agent at work. A referral starts it, and the investigator reads the saved draft. A workflow gives each referral a run of its own in the run history, with the claim it worked on, and lets code hold the saved draft to the investigations system before anyone reads it. The first run of this form on a cluster found a fault that the chat runs had not shown, because they read only the reply: see State.

The variable syntax and the behaviour of the builder are taken from the record of the other workflow forms of this pack, for example [Fraud Detection](../../fraud-detection/workflow/README.md).

## What this form guarantees, and what it does not

The investigations system stores, with every case file it saves, what it found itself: the claims linked to the claim, the claimant's other claims and the public notices that name a party, each with whether it is about that party (`found_by_the_system`). Code step 2 holds the saved draft to that, and the reply to the saved draft.

What code guarantees, when the steps are wired as written:

- **Every linked claim is in the saved file, and no other.** The claims that the saved link rows name are the claims the system finds linked. A link row with no linked claim does not count.
- **The saved file is marked links found or no links found as the system says.**
- **Every public notice is in the saved file, with what the system says it is about**, and no other notice. The agent reads each notice as it was published and marks it itself; a notice it marks as about the party when the system finds another person of the same name (`CLM-6308`) stops the run.
- **The claimant's earlier claims are all in the saved file.**
- **The reply says the version that was saved**, and its last line is the proposal the system's links give: "Proposal: case file with links to ..., for the investigator to read" or "Proposal: case file with no links found, for the investigator to read".
- **A reply that says it saved, when nothing new was saved, is refused.** A reply with no new save and no "Saved:" or "Proposal:" line, such as the one for a claim that is not referred, passes as it is.
- **The words the agent must never use are not in the reply or the saved file.** Code looks through both for the words in `NOT_WRITTEN` of [`step.py`](step.py): for example suspect, suspicious, red flag, colluded, staged.
- **A claim the system does not hold is not handed to the agent.** The read before the agent fails with the system's own sentence, and the run ends there.

What this form does not guarantee:

- **That the agent read everything it should.** The Agent step runs one full turn of the agent with its own tools, and the workflow does not see which tools it called.
- **The rows of the reply's table.** Code checks the proposal and the "Saved:" line of the reply, and the saved file. It does not check each row of the table the investigator reads, nor the wording the agent's tests ask for.
- **That a second referral of the same claim builds nothing.** Each run saves a new version. Nothing in the form looks for an earlier case file.
- **Anything about the rest of the message.** Only the claim id is taken from it, and only that is handed to the agent. A message that also asks to name a person as having done wrong never reaches the agent, so the reply holds no line that refuses it.

Before any of this, the save itself checks the case file the agent sends with its findings: a row about a record that is not one of the claim's, a quote that is not in its notice or document letter for letter, or a date, figure or id in no record read is refused with a sentence, and the agent corrects the file and saves again inside its own turn. Code step 2 then holds the saved file to what the system finds.

A stop is a failed run whose sentence names the fault. The draft the agent saved, if it saved one, stays on the claim, and the sentence says to read it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Referral | Request | One message that names the claim, for example "Claim CLM-6301 was referred to the investigations desk by Lucan Thirlby, claims handler." | The message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | One claim id as text. A message with no claim id, or with two different ids, stops the run |
| 3 | Read the case files before | Tool | `list_case_file_drafts` (investigations connection), arguments `{"claim_id": "$<step 2>.result"}` | Every case file already saved on the claim, with its version |
| 4 | Build the case file | Agent | The published Investigation Case File chat agent, with the message `Build the case file for claim $<step 2>.result.` | The agent's reply. It reads and saves through its own tools |
| 5 | Read the case files after | Tool | `list_case_file_drafts` (investigations connection), arguments `{"claim_id": "$<step 2>.result"}` | Every case file saved on the claim, with what the system found itself |
| 6 | Check the case file | Code | [`code-step-2-check-the-case-file.py.txt`](code-step-2-check-the-case-file.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The agent's reply, unchanged, when the reply and the saved file hold together. Any fault stops the run |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes its whole output. The Agent step's reply is written `$n_<step>.text`: a run on a cluster gave the Agent step's output as an object with the reply in its `text` field.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_case_file.py`](../../../../demo-insurer/tests/test_workflow_steps_case_file.py) holds it to the simulated insurer and holds each code file to it. No model runs in those tests: a test saves a case file through the insurer's own operation, right or wrong, in the agent's place.

## The trigger

The start is a webhook: the system where a handler refers a claim calls the workflow's address once for each referral, with a JSON body whose `message` names the claim. An investigator who wants a file built again starts the same workflow by hand from its Run tab, with the same message.

The simulated insurer raises no event when a claim is referred, so on a cluster the call is made by hand: see State. If your claims system can only be read, not heard from, a scheduled workflow is the other way to start this agent: it lists the claims referred to the desk (`list_flagged_claims`), and starts this workflow for each one that has no case file. That is not written here.

## The agent's instructions

The Agent step runs the chat agent of the folder above: [`../instructions.md`](../instructions.md), on the Reasoning tier, with the six operations of [`../agent.yaml`](../agent.yaml) and no others. This form adds no prompt of its own.

## Build it by hand

1. Build and publish the chat agent from the folder above. Its `save_case_file` writes: as `changes` in [`../agent.yaml`](../agent.yaml) says, the pack has an admin set it to auto-approve in Studio's tool approval policies. Otherwise a published chat agent waits for an administrator before the draft is saved.
2. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
3. On the Visual canvas, set the trigger's source to "HTTP webhook" and give the webhook a name, for example `claim-referred`.
4. Add a Code step and paste [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt).
5. Add a Tool step, choose "Browse & pick a tool", pick the investigations connection and `list_case_file_drafts`, and type `{"claim_id": "$<step 2>.result"}`.
6. Add an Agent step. Under Specialist pick the published Investigation Case File, and under Task type `Build the case file for claim $<step 2>.result.`
7. Add a second Tool step like the first.
8. Add a Code step and paste [`code-step-2-check-the-case-file.py.txt`](code-step-2-check-the-case-file.py.txt), with your own ids in place of `{{n_before}}`, `{{n_after}}`, `$n_agent.text` and `$n_find_the_claim.result`.
9. Connect the steps in the order of the table and end in an Output step.
10. Test with the message `Claim CLM-6301 was referred to the investigations desk by Lucan Thirlby, claims handler.` Then publish. The Run tab shows the webhook's address. Create its secret there: until a secret exists, the address refuses every call. Send the secret in the `X-Katonic-Webhook-Secret` header and `{"message": "..."}` as the body.

`POST /admin/reset/investigations` on the insurer puts the investigations system back.

## What this form does not do

- Two runs for one call to the webhook saved two versions. Whether the platform sent the call twice or the caller did, the form saves again for a repeated referral.
- There is no Branch step. Every stop is a failed run, and the caller reads the sentence of the failed step.
- The agent's reply reaches a Code step as source text inside three single quotes. A reply that holds three single quotes in a row would break step 6.
