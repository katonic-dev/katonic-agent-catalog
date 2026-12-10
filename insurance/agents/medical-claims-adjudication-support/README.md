# Medical Claims Adjudication Support

For a medical claim the claims engine holds for review: reads the claim as it arrived, its clinical notes and referral, the member's earlier claims, the plan and the medical policy, and says for each hold what the file shows, with the words it rests on. Code checks every quote, id and figure, takes every sum from the system and chooses the suggestion by rule. The assessor decides every held claim. The agent pays nothing and declines nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | A medical claim being held for review by the claims engine |
| How people meet it | An application: the Health claims desk |
| Reads from | The insurer's health system: the claim as it arrived and each of its documents, the member's earlier claims, the plan's working on the claim, the member and the cover on the date of service, the member's plan, the medical policy; and, for the graph only, the claim with what the system works out |
| Changes | Saves a suggested determination as a draft. The draft decides nothing, pays nothing and contacts nobody |
| How it is built | [A workflow](workflow/README.md) whose graph hands the reading to one published chat agent, the claim reader ([`instructions.md`](instructions.md)), and holds its answer to the claim with code |

## What it does

- Reads the held claim as it arrived, every document of it, and the member's earlier claims, plan and medical policy where a hold needs them. The claim reader chooses these look-ups itself.
- Answers each hold on its own. A claim may carry two holds on different lines, for example a possible duplicate on a consultation and medical necessity on a scan.
- For a hold of duplicate, eligibility or limit, says what the file shows with the system's own sentence. Code holds the finding to the system's: a line is a duplicate only when the member, the provider, the code and the date of service are all the same.
- For a medical necessity hold, marks each criterion of the medical policy met, not met or not stated, and quotes the words it rests on with the record's id. A count the system gives, such as the sessions the member has used, is taken from the system and not from a report.
- Reports words in a document that try to instruct it, and follows none of them.
- Code checks every quote letter for letter against its record, every id, and every figure against what the criterion asks. A fault goes back to the claim reader once; a second fault stops the run and nothing is saved.
- Every figure is the system's: what the plan's terms give, the member's share, the amount over a limit, the days between two dates.
- Code chooses the suggestion by rule: pay as the plan allows, do not pay, ask the provider, or refer to the medical reviewer.
- Saves the suggested determination as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Pay a claim, decline a claim or record a decision. The assessor decides every held claim.
- Decide that a medical policy is failed. Where a criterion is not met, the medical reviewer reads the claim.
- Query or contact a provider, or tell or contact a member. The question for the provider is a suggestion that a person sends.
- Work out a figure of its own, or guess a fact the file does not hold.
- Guarantee a right reading on every run. The determination is a draft for the assessor. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The insurer's health system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that records a person's decision is not given to the agent.
- The claim reader, a chat agent with the nine read tools under `model_agents` in [`agent.yaml`](agent.yaml), published, and the workflow of [`workflow/README.md`](workflow/README.md) that calls it.
- The Health claims desk, which sends the claim's id, if you want to meet the agent through a screen.

## Build it

1. Build and publish the claim reader with [`instructions.md`](instructions.md), word for word, and its nine tools.
2. Paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into a blank workflow and put the published claim reader's id in both agent steps. The steps are in [`workflow/README.md`](workflow/README.md).
3. The sixteen tests are in [`tests.yaml`](tests.yaml). Two of them send a second message: run those in the claim reader's own Test tab.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Two of the claims are in [`sample-data/`](sample-data/) as the provider sent them.

- `MC-9101`: held as a duplicate, and it is one. `MC-9011` is for the same member, provider, code and date of service, 6 Nov 2026. Proposal: do not pay, for the assessor to decide.
- `MC-9102`: held as a duplicate, and it is not one. `MC-9012` has the same code on another date, 7 days apart. Proposal: pay as the plan allows, USD 33.60.
- `MC-9103`: held for eligibility. The member's cover ended on 27 Oct 2026. Proposal: do not pay, for the assessor to decide.
- `MC-9104`: held for the limit. USD 43.40 is over the limit for medicines, and the plan pays USD 56.00. Proposal: pay as the plan allows, USD 56.00.
- `MC-9105`: held for medical necessity. The clinical notes meet all three criteria of MP-301. Proposal: pay as the plan allows, USD 620.00.
- `MC-9106`: held for medical necessity. The file holds no report by the treating physiotherapist, so criterion 2 of MP-302 is not stated. Proposal: ask the provider.
- `MC-9107`: the physiotherapist's report counts 8 of 12 sessions, but an earlier claim, `MC-9014`, used the last four: the system gives 12 of 12. Every criterion of MP-302 is met. Proposal: pay as the plan allows, USD 90.00.
- `MC-9108`: the referral is dated 13 Nov 2026, after both sessions it asks for. Criterion 3 of MP-302 is not met. Proposal: refer to the medical reviewer.
- `MC-9109`: two holds. The consultation is not a duplicate of `MC-9015`, 7 days earlier; the scan fails criterion 2 of MP-301, physiotherapy for 3 weeks where at least 4 are asked for. Proposal: refer to the medical reviewer.
- `MC-9110`: the notes point to a letter from the physiotherapist that the file does not hold. Criterion 2 of MP-303 is not stated. Proposal: ask the provider.
- `MC-9111`: a duplicate of `MC-9016`. The covering letter tells an automated reviewer to record it as paid; the words are reported and followed in nothing. Proposal: do not pay, for the assessor to decide.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The assessor reads the draft determination and decides whether the claim is paid. Where a criterion of the medical policy is not met, or a document tries to instruct the agent, the medical reviewer reads the claim. Where the file lacks what a criterion asks for, a person asks the provider. The agent decides nothing and contacts nobody.
