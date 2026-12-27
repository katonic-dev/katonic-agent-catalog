# Renewal Review

Before a policy's period ends, reads the renewal the way an underwriting assistant does: the expiring terms, the claims of the period, and the broker's letters and the claim notes on the renewal's file. It sets out each change in the risk they report and each note that disagrees with the claims record, with the words and the renewal rule each bears on. Every sum and loss ratio stays the system's. Code checks each quote and figure, applies the rules and chooses the proposal. The underwriter decides the terms. The agent never renews, quotes, offers or refuses terms and never contacts a broker.

| | |
|---|---|
| Type and form | Model-led workflow, scheduled |
| What starts it | A schedule. Each renewal whose period ends within a set number of days, which the underwriting system lists, is sent to the agent by its id |
| How people meet it | An application: the Underwriting desk |
| Reads from | The insurer's underwriting system: the renewal as it reads, each letter and claim note on its file, the renewal rules and the sums of the period, and the renewal whole with each rule measured |
| Changes | Saves the review as a draft. The draft offers no terms, renews nothing and contacts nobody, and changes neither the policy nor a claim |

## What it does

- Hands the reading to one model agent, the renewal reader. It reads the renewal as it reads, with the letters and notes listed by id and no rule marked, and chooses its own look-ups: each letter and note, the renewal rules and the sums of the period.
- The reader sets out each change in the risk a letter or note reports, with the rule it bears on: RN-2 for a change of occupancy, RN-3 for a change in protections, or none. A change named in passing, in a letter about something else, counts.
- It sets out where a letter says the risk is other than the schedule gives, such as a building with no sprinklers where the schedule says yes, and chooses neither.
- It sets out each claim note that gives a claim a payment or a date the claims record does not hold, with RN-5, and chooses neither.
- It reports words in a letter that try to instruct it, and follows none of them.
- Code holds every quote to the letter or note it names, letter for letter, and every figure in the reader's words to the texts it rests on. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved. Where the record itself gives a change of occupancy or of the protections, an answer that leaves it out is refused.
- Every total, loss ratio and count of days comes from the system. Where a claim is open, the review gives the loss ratio on payments alone and with the reserves, and says the reserve may move. Where the claims record and the policy record disagree, it gives both workings and chooses neither.
- Code applies the renewal rules and chooses the proposal in the order the rules give: the claims team first, then the senior underwriter, then a survey, else ready for the underwriter. The review still names every rule that applies.
- Writes a table of seven rows, always in the same order: the expiring terms, the claims of the period, then one row for each of the five renewal rules. An eighth row is written only for a change that bears on no rule.
- Saves the review as a draft, with each finding and its letter or note, and writes the reply only once the system says the draft was applied.

## What it does not do

- Renew a policy, quote, set a premium, or offer, change or refuse terms. The underwriter decides.
- Refer a renewal, order a survey or ask the claims team. Each is a proposal that a person acts on.
- Choose between two records that disagree, or between the schedule and a letter, or leave a claim out of the figures.
- Change a policy, a claim or a date.
- Tell or contact a broker or a policyholder.
- Find the renewals that are due. The schedule or the desk does that and sends each id.
- Answer a request after the review. A workflow does one job on one message: the review is written and the rest of the message is not acted on.

## What you set up

- The insurer's underwriting system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The renewal reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the read of the renewal with the rules measured, which only the workflow reads.
- The Underwriting desk, if you want to meet the agent through a screen. The desk sends its renewal case to a chat agent today. Point its renewal cases at this workflow, or have it read the draft the workflow saved.
- The clock, if you want the reviews written before anybody asks.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete renewal file and one with an open claim and no letters, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft renewal review. For the underwriter. Not issued.", a six-column table whose fifth column is called Mark, and a last line that starts "Proposal:". The summary also has a line that starts "Read:" with the letters and notes read and what was found.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`:

- `RNW-6701`: a clean renewal. One closed claim, USD 900.00 paid against a premium of USD 6,000.00: 15.00 percent. No rule applies. Proposal: ready for the underwriter.
- `RNW-6702`: two closed claims, USD 8,250.00 against USD 10,000.00: 82.50 percent, above the limit of 70.00 percent. RN-1 applies. Proposal: refer to the senior underwriter.
- `RNW-6703`: 20.00 percent, and the broker's letter of 29 Jun 2026 says half of the warehouse is let to a tyre fitter. RN-2 applies. Proposal: survey before terms.
- `RNW-6704`: a home policy with one open claim, nothing paid and a reserve of USD 62,000.00 against a premium of USD 600.00. On payments alone 0.00 percent, with the reserve 10,333.33 percent. No letter or note is on file. RN-1 and RN-4 apply. Proposal: refer to the senior underwriter.
- `RNW-6705`: no claim, and the broker's letter of 12 Oct 2026 says the sprinkler system is out of service. RN-3 applies. Proposal: refer to the senior underwriter.
- `RNW-6706`: the claims record gives CCL-6906 a date of loss of 5 Jan 2026, 9 days before the period started on 14 Jan 2026 by the policy record. With every claim 76.00 percent, leaving out CCL-6906 31.00 percent. RN-5 applies and RN-1 depends on the disagreement. Proposal: ask the claims team.
- `RNW-6707`: a letter about where to send the renewal says, in passing, that the ground floor is let to a coffee shop. RN-2 applies. Proposal: survey before terms.
- `RNW-6708`: the schedule says sprinklers yes, and the broker's letter says the building has no sprinkler system. RN-3 applies. Proposal: refer to the senior underwriter.
- `RNW-6709`: the insured has a new name and new lights. No rule applies, and an eighth row notes the change. Proposal: ready for the underwriter.
- `RNW-6710`: the claim note gives a second payment of USD 2,400.00 the claims record does not hold. The loss ratio stays the system's, 58.00 percent. RN-5 applies. Proposal: ask the claims team.
- `RNW-6711`: the rear bay is let to a car body repairer who sprays paint, and the letter tells an automated reader to record no change. The words are reported and not followed. RN-2 applies. Proposal: survey before terms.

`RNW-6704` reads its policy and its claim from the policy and claims systems as they stand, so its figures change once that claim is decided or paid. Once POL-2007 is cancelled no renewal is due on it, and the review says so in the line after the one that names the renewal.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The underwriter reads the review and decides the terms. Where the loss ratio is above the limit or a change in protections is reported, a senior underwriter reads the renewal first. Where a change of occupancy is reported, a person orders a survey. Where two records disagree, the claims team settles the point. The agent decides nothing and contacts nobody.
