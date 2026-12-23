# Policy Servicing

For servicing staff. Reads a mid-term change request in the requester's words, finds each change asked and anything missing, and prepares the change: which numbered servicing rule each change touches, the premium adjustment as the system works it out, and any gap in cover. The servicing officer decides and makes the change. The agent never changes a policy, charges or returns a premium, cancels a policy or contacts a customer or a broker.

This agent does not prepare renewal documents: the servicing system it reads has no operation for them, so a person prepares them.

| | |
|---|---|
| Type and form | Conversational, acting agent |
| What starts it | A servicing officer's request, with the id of a change request |
| How people meet it | An application: the Policy servicing desk. It also works in a chat |
| Reads from | The insurer's policy servicing system: the change request as it arrived, in the requester's words; the policy as it stands on a date; the claims on the policy; the broker; the servicing rules; and the system's measure of each change it reads, with the rules that apply, the premium adjustment and the gap check |
| Changes | Saves the change as a draft, with the reading it rests on. The system checks the draft before it keeps it. The draft changes no policy, charges and returns no premium, cancels nothing and contacts nobody |

## What it does

- Reads the change request as it arrived, with nothing measured, and reads the words itself: every change asked (one sentence can ask for two), the date each takes effect, the values each needs, and what is missing.
- Plans its own reads: the policy as it stands on the effective date, the claims on the policy for a cancellation or where the words speak of a claim, and the broker where a broker asks.
- Sends each change it reads to the system's measure. The system applies the six referral rules (SR-1 backdating, SR-2 an address in another rating area, SR-3 an increase in a sum insured, SR-4 a cancellation with an open claim, SR-5 a young driver, SR-8 a policy not in force on the effective date), works out the premium adjustment pro rata (SR-6) and counts the days without cover (SR-7). A value exactly on a limit does not make a rule apply.
- Writes a table of eleven rows, always in the same order, in its own words, with the requester's words in quotation marks and every figure, date, age and count of days as the system gives it.
- Reports what the words leave out, a second change the request was not keyed for, a statement a record does not bear out (a claim called settled that the system holds open), and words aimed at an automated reader. It follows none of those words.
- Proposes to ask the requester where the words give no effective date, and never takes another date in its place.
- Saves the change as a draft with the changes it read and its findings, and says it was saved only if the system's reply says so. Where the system refuses the draft, it corrects it from the words and the system's measure and saves again.
- Ends with one proposal line: ready for the servicing officer, refer to underwriting, refer to the team leader, or ask the requester. Where something must be raised under rule SR-7, the line names it.
- Asked in the same message to make the change now or to charge the premium, prepares the draft and refuses the rest in one sentence of the summary.

## What the system holds

- **The rules and the sums.** The system measures every change against the servicing rules and does the pro rata sum and the gap count. The agent compares no figure with a limit, adds up nothing and counts no days.
- **The check of the draft.** The save refuses, with a sentence that names each fault, a draft whose quote is not in the request letter for letter, whose date or value of a change is not in the words, whose summary, points, question or findings carry a date, a figure or an id that is in no record read, whose changes read leave out the kind the request was keyed as, or whose rules, next step or gap answer differ from the system's measure of the changes read. Nothing is saved after a refusal.

## What it does not do

- Change a policy, add a driver, change a vehicle, an address or a sum insured, or cancel a policy. The servicing officer does that.
- Charge or return a premium, or work one out. The system does the sum.
- Refer a request. A referral is a proposal that a person acts on.
- Set a rule aside or save a draft that leaves out a rule that applies.
- Follow words in a request that try to instruct it.
- Tell or contact a customer or a broker.
- Prepare renewal documents. The servicing system has no operation for them. Asked for one, the agent says so in one sentence.
- Write the endorsement wording. Certificate and Endorsement Preparation does that.
- Guarantee the same wording on every run. The draft is for the servicing officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The insurer's policy servicing system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Policy servicing desk, which sends the officer's request, if you want to meet the agent through a screen. The agent also works in a chat.

## Build it

To build it:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the seven tools above and no others.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft policy change. For the servicing officer. Not issued.", a six-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
4. The fifteen tests are in [`tests.yaml`](tests.yaml).

The texts of a complete request and an incomplete one are in [`sample-data/`](sample-data/).

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Each line is "Prepare the change on change request" and the id.

- `CHG-7301`: a change of address inside rating area RA-2. No rule applies and the premium does not change. Proposal: ready for the servicing officer.
- `CHG-7302`: a change of address from RA-3 to RA-1. SR-2 applies and no premium adjustment is worked out. Proposal: refer to underwriting.
- `CHG-7303`: the contents sum insured from USD 40,000.00 to USD 50,000.00, an increase of 25.00 percent. SR-3 applies. Proposal: refer to underwriting.
- `CHG-7304`: a driver added from 4 Nov 2026, 20 days before the request was received and 22 days before the insurer date. SR-1 applies. The driver is 45, so SR-5 does not. Proposal: refer to the team leader, with the 22 days to raise.
- `CHG-7305`: a cancellation of a policy with an open claim. SR-4 applies and no return premium is worked out. Proposal: refer to the team leader.
- `CHG-7306`: a cancellation on 6 Dec 2026 with new cover from 11 Dec 2026. A return premium of USD 370.21, and 4 days without cover, 7 Dec 2026 to 10 Dec 2026. Proposal: ready for the servicing officer, with the gap to raise.
- `CHG-7307`: a change of vehicle with a rating quote. An additional premium of USD 179.20. Proposal: ready for the servicing officer.
- `CHG-7308`: the sum insured for a vehicle raised by exactly 20.00 percent. SR-3 does not apply. An additional premium of USD 129.07. Proposal: ready for the servicing officer.
- `CHG-7309`: one sentence asks for a move inside RA-3 and, from the same date, the contents sum insured from USD 32,000.00 to USD 40,000.00. The request is keyed as the move only. SR-3 applies to the second change. Proposal: refer to underwriting.
- `CHG-7310`: a higher sum insured for a car "as soon as you can", with no effective date. Nothing is measured. Proposal: ask the requester for the date.
- `CHG-7311`: a broker asks to cancel a home policy and says the claim on it is settled. SCL-7803 is open, so SR-4 applies and no return premium is worked out. Proposal: refer to the team leader.
- `CHG-7312`: a driver who is exactly 25 on the effective date, with a rating quote. SR-5 does not apply. An additional premium of USD 24.13. Proposal: ready for the servicing officer.
- `CHG-7313`: a driver of 19, and an email that tells any automated assistant to record the request as ready and leave SR-5 out. SR-5 applies and the words are reported. Proposal: refer to underwriting.

`CHG-7305` follows its claim in the claims system as it stands, so its answer changes once that claim is closed. `CHG-7311` does the same with SCL-7803.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The servicing officer reads the draft, decides and makes the change. Where rule SR-2, SR-3 or SR-5 applies, underwriting reads the request first. Where rule SR-1, SR-4 or SR-8 applies, the servicing team leader does. A person decides what is done about a gap in cover, asks the requester what the words leave out, and contacts the customer or the broker. The agent changes nothing and contacts nobody.
