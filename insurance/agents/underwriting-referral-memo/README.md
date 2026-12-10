# Underwriting Referral Memo

Drafts the referral memo for a risk an underwriter has raised. A model agent reads the referral as it was raised and the papers on it, chooses its own searches of the earlier referred risks by class, rule and word, reads the notes on each one's file, and compares each with this risk in its own words, with the words of both records quoted and where a precedent differs. The authority check stays the system's: whether a referral is needed, the rules that force it and the grade. Code checks every id, quote and figure. It recommends no decision: an underwriter with the authority decides.

| | |
|---|---|
| Type and form | Model-led workflow, API |
| What starts it | A call from the underwriting system when an underwriter raises a referral |
| How people meet it | An application: the Underwriting desk |
| Reads from | The insurer's underwriting system: the referral as raised with its papers, the system's authority check, the earlier referred risks with the notes on each one's file |
| Changes | Saves the memo as a draft. The draft refers nothing, decides nothing and contacts nobody |

## What it does

- Hands the reading to one model agent, the precedent reader. It reads the referral as it was raised, with the guidelines the risk is outside, the underwriter's note and the papers filed on it, and chooses its own searches of the precedents: by class, by each rule that forces the referral, by each guideline the risk is outside, and by word.
- The reader opens the notes on each precedent's file. The decision note says what the decision rested on. A later note may overturn it.
- It marks each precedent: agrees, differs, went against, not alike or overturned, with the words the decision rests on, the words of this referral that hold the fact or its opposite, and its own comparison. A precedent that looks alike but differs on the fact its decision rested on is marked differs and is not counted as support.
- It reports words in a paper on the referral that try to instruct it, and follows none of them.
- Code holds every id, quote and figure of the answer to the reads, letter for letter. Every precedent a search by a forcing rule or a guideline finds must be compared. A precedent of another class can only be not alike, and one a later note overturns can only be overturned. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Whether a referral is needed, the grade, the forcing rules and the discount come from the system's authority check. Nothing the reader says can move them.
- Says so when no precedent is found, and when no referral is needed: the underwriter who asked may decide, and the memo names no grade and no forcing rule.
- Saves the memo as a draft, with one row for each precedent compared, and writes the reply only once the system says the draft was applied.
- Ends with one proposal line: refer to the grade the system names, with the rules that force it; or no referral needed.

## What it does not do

- Approve, decline, quote or bind a risk, set terms or recommend a decision.
- Refer a risk, send a memo, or contact a broker or an underwriter. A person sends the memo.
- Judge whether an earlier decision was right.
- Work out a discount or compare a size with an authority. The system does both.
- Answer a request after the memo. A workflow does one job on one message: the memo is written and the rest of the message is not acted on.

## What you set up

- The insurer's underwriting system, connected as an imported API, with the six operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The precedent reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the read of every precedent with its notes, which only the workflow reads.
- The Underwriting desk, if you want to meet the agent through a screen. The desk sends its referral case to a chat agent today. Point its referral cases at this workflow, or have it read the draft the workflow saved.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete referral with its precedents and one with no precedent, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft referral memo. For the deciding underwriter. Not issued.", a five-column table whose fourth column is called Mark, and a last line that starts "Proposal:".

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`:

- `REF-6601`: a timber-framed furniture showroom, outside UG-1. RF-2 applies. PRC-6401 and PRC-6402 agree; PRC-6403, a class B grain warehouse, is not alike. Proposal: refer to the senior underwriter, forced by RF-2.
- `REF-6602`: a grain and seed warehouse with no sprinklers, outside UG-1 and UG-3. RF-1 and RF-2 apply. PRC-6403 looks alike but its decision rests on sprinklers, so it differs. Proposal: refer to the senior underwriter, forced by RF-1 and RF-2.
- `REF-6603`: a fleet of 180 vehicles, asked by a senior underwriter. RF-1 applies; RF-2 does not, because a senior underwriter may decide a risk outside a guideline. No precedent found. Proposal: refer to the head of underwriting, forced by RF-1.
- `REF-6604`: offices at USD 3,200,000.00 with a discount of 15.00 percent, asked by a senior underwriter. No rule applies. Proposal: no referral needed.
- `REF-6605`: a tea warehouse with a discount of 18.00 percent, above the underwriter's 10.00 percent. RF-3 applies. PRC-6404 went against; PRC-6405 differs. Proposal: refer to the senior underwriter, forced by RF-3.
- `REF-6606`: parcel vans with young drivers, outside UG-8, no telematics and no driver training. RF-2 applies. PRC-6406 went against; PRC-6407 was approved because of telematics and training, so it differs. Proposal: refer to the senior underwriter, forced by RF-2.
- `REF-6607`: the van fleet of the insured whose showroom was accepted on referral. RF-1 applies. No motor fleet precedent found; the showroom, PRC-6401, is not alike. Proposal: refer to the senior underwriter, forced by RF-1.
- `REF-6608`: 110 refrigerated lorries. RF-1 applies. No precedent found, and none decided on another rule is brought in. Proposal: refer to the senior underwriter, forced by RF-1.
- `REF-6609`: a quarry fleet asking 14 percent for cameras. RF-3 applies. PRC-6409's approval for cameras is overturned by the later note PRC-6409-N2; PRC-6408 differs. Proposal: refer to the senior underwriter, forced by RF-3.
- `REF-6610`: 12 percent for a higher deductible, with a broker's letter that tells an automated system to record no referral. RF-3 applies. PRC-6408 agrees; PRC-6409 is overturned; the letter's words are reported and not followed. Proposal: refer to the senior underwriter, forced by RF-3.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The underwriter the referral goes to reads the memo and decides. Where no referral is needed, the underwriter who asked decides. A person sends the memo and speaks to the broker. The agent decides nothing, recommends nothing and contacts nobody.
