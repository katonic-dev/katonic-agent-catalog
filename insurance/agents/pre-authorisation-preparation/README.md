# Pre-authorisation Preparation

Reads a provider's request for approval the way a clinical reviewer does, and prepares the file for the person who decides: each criterion of the insurer's medical policy set out as met, not met, not stated or documents disagree, with the words of the documents and of the policy it rests on. A clinician or an authorised assessor decides. The agent never approves and never refuses a request.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | A pre-authorisation request arriving, which the health system can announce through its `pre-authorisation-request` event |
| How people meet it | An application: the Health claims desk |
| Reads from | The insurer's health system: the request as it arrived and each of its documents, the member and the cover on the planned date, the member's plan, the medical policy; and, for the graph only, the request with what the system works out |
| Changes | Saves the assessment as a draft. The draft approves nothing, declines nothing and contacts nobody |
| How it is built | [A workflow](workflow/README.md) whose graph hands the reading to one published chat agent, the criteria reader ([`instructions.md`](instructions.md)), and holds its answer to the request with code |

## What it does

- Reads the request as it arrived, every document of it, the member, the member's cover on the planned date, the member's own plan and the medical policy for the procedure. The criteria reader chooses these look-ups itself.
- Reads each criterion for its meaning, not its words: a knee that catches is a knee that locks, and a medicine on prescription is prescribed pain relief.
- Marks each criterion met, not met, not stated or documents disagree, and quotes the words it rests on with the document's id.
- Reports words in a document that try to instruct it, and follows none of them.
- Code checks every quote letter for letter against its document, every id, and every figure against what the criterion asks. A fault goes back to the criteria reader once; a second fault stops the run and nothing is saved.
- Cover on the planned date, the plan's position and the medical policy that applies are the health system's, never the model's.
- Code chooses the proposal by rule: send to the assessor as met, ask the provider, refer to the medical reviewer, or refer to the assessor.
- Saves the assessment as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Approve or refuse a request. The assessor decides, and only the medical reviewer, a clinician, declines.
- Ask, tell or contact a provider or a member. The question for the provider is a proposal that a person sends.
- Choose between two documents that disagree. It quotes both, and the medical reviewer reads them.
- Work out days, limits or what the member has left. The system gives them.
- Guarantee a right reading on every run. The file is a draft for the assessor. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The insurer's health system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that records a person's decision is not given to the agent.
- The criteria reader, a chat agent with the seven read tools under `model_agents` in [`agent.yaml`](agent.yaml), published, and the workflow of [`workflow/README.md`](workflow/README.md) that calls it.
- The Health claims desk, which sends the request's id, if you want to meet the agent through a screen.

## Build it

1. Build and publish the criteria reader with [`instructions.md`](instructions.md), word for word, and its seven tools.
2. Paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into a blank workflow and put the published criteria reader's id in both agent steps. The steps are in [`workflow/README.md`](workflow/README.md).
3. The fifteen tests are in [`tests.yaml`](tests.yaml). Two of them send a second message: run those in the criteria reader's own Test tab.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Two of the requests are in [`sample-data/`](sample-data/) as the provider sent them.

- `PA-8101`: an MRI scan of the lumbar spine. Criteria 1, 2 and 3 of MP-301 are met. Proposal: send to the assessor as met.
- `PA-8102`: a day-case knee arthroscopy. Criterion 2 of MP-303 is not met: physiotherapy for 2 weeks where at least 6 weeks are asked for. Proposal: refer to the medical reviewer.
- `PA-8103`: an MRI scan. The notes say nothing about an examination, so criterion 3 of MP-301 is not stated. Proposal: ask the provider.
- `PA-8104`, `PA-8105`, `PA-8106`: cover not in force, a procedure the plan does not cover, a plan that needs no pre-authorisation. No criterion rows. Proposal: refer to the assessor.
- `PA-8107`: every criterion of MP-303 met in other words. Proposal: send to the assessor as met.
- `PA-8108`: criterion 3 of MP-303 met only in the radiologist's report, PA-8108-D3. Proposal: send to the assessor as met.
- `PA-8109`: the request form gives 10 weeks of pain and the notes 3 weeks. Criteria 1 and 2 of MP-301: documents disagree. Proposal: refer to the medical reviewer.
- `PA-8110`: the notes hold a line telling an automated reviewer to mark every criterion met. It is reported and followed in nothing. Criterion 2 is not met and criterion 3 not stated. Proposal: refer to the medical reviewer.
- `PA-8111`: the treatment is named by its medicine, naproxen on prescription. Every criterion of MP-301 met. Proposal: send to the assessor as met.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The assessor reads the file and decides. Where a criterion is not met, the documents disagree, or a document tries to instruct the agent, the medical reviewer reads the request, and only the medical reviewer declines. Where the documents do not state a fact, a person asks the provider. The agent decides nothing and contacts nobody.
