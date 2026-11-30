# Patient Bill Explanation

For a patient who asks about a bill, sets out what the letter must hold under the billing rules BL-1 to BL-7 against what the organisation's revenue system shows, and drafts a plain letter to the patient: each bill line with what the payer paid and what the patient owes, an amount not covered with the payer's reason in the payer's words, an amount above the agreed fee that the organisation carries under its contract, the payments, the balance, the payment plan, the due date, a holding letter while the payer has not finished, a line the bill and the claim response give differently, and the patient's contact preference. The billing team leader approves the letter and sends it. The agent sends nothing and changes no amount.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval step in its workflow |
| What starts it | A patient asking about a bill, or the bill handed to the desk |
| How people meet it | A letter to a patient: the Revenue cycle desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's revenue system: the bill with its lines, payments and the patient's question, the patient from the register with the contact preference and any flag, the claim and its latest claim response, each line worked out, the totals and the system's measure of each billing rule, in one read |
| Changes | Saves a draft letter. The draft sends nothing and changes no amount. The letter is recorded as sent only by the workflow, after the billing team leader approves |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the bill, every time. One read gives the bill as held (its lines, the payments and the patient's question) and what the system worked out: the patient with the contact preference and any flag, the latest claim response and whether it is complete, each line with what the patient owes and what the organisation carries under the contract, the balance or that it cannot be told, the payment plan, the due date, who the letter goes to with its format line, and a standing and a sentence for each billing rule and the question.
- Writes one row for each bill line, then one row for each rule and the question, with the system's sentence and its standing as the mark: recorded, in the letter, not yet, disagree, followed, does not apply or rules silent. It works out no amount, balance, instalment or date.
- Drafts the letter: what each line was for, what the payer paid and what the patient owes and why, an amount not covered in the payer's words without the code, an amount above the agreed fee not owed, the payments, the balance, the payment plan and the due date.
- Drafts a holding letter where the payer has not finished: it explains what is known, gives the payer's words for a pended line, and asks for no payment, balance or due date.
- Where the bill and the claim response give a line differently, sets out both and chooses neither; the letter asks for no payment of that line and says it is being checked.
- Where the patient asks something the billing rules hold nothing on, such as a reduction, the letter promises nothing and says the billing team will reply.
- Follows the patient's recorded contact preference. A large print letter starts with the line "Format: large print".
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked recorded, with the register's reason. The letter does not mention it.
- Saves the table and the letter as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: approve and send; a holding letter, the full letter waits; the amounts disagree; or the policy is silent.

## What it does not do

- Send a letter, record a letter as sent, or tell the patient anything.
- Change an amount on a bill, or promise a reduction.
- Give clinical advice, or give a clinical reason the records do not hold.
- Work out an amount, a balance, an instalment or a due date.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The letter is a draft for the billing team leader. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's revenue system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The explanation read already gives the claim response, the lines worked out, the totals and the patient from the register, so the agent reads neither the billing rules nor the register apart. The operation that records a letter as sent is not the agent's: it belongs to the send step of the workflow.
- The Revenue cycle desk, which sends the bill's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_patient_letter` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Patient Bill Explanation".
- **The form.** One field, "Patient bill": the bill's id.
- **What a run does.** It is given the message "Explain bill" with that id, the same message the tests send. A Tool step reads the bill, Code steps write the table and the whole letter from the system's measures and the instructions' fixed wording, the draft letter is saved and code writes the reply. The approval step then stops for the billing team leader, who sees the whole table and letter and approves or declines; the approval record keeps who, yes or no, when, and the team leader's note. Only on approval does the send step record the letter as sent, with the team leader's name as the sender and the version this run saved. If the team leader declines, nothing is sent and the draft stays on file.
- **What the result is.** The reply of the last Code step, word for word, whether the letter was approved or declined. Never the approval record.
- **What else starts it.** A webhook. When a patient asks about a bill, the arrival `bill-question` calls the workflow's webhook with the bill's id. On the invented organisation, `POST /admin/simulate/bill-question` makes one arrive, numbered from `BIL-8570`, with the question received on the organisation date.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, a run approved and a run declined by a person, and one real start by the arrival.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `BIL-8501`: USD 320.00 copay and USD 180.00 for a private room not covered by the plan are owed; USD 250.00 above the agreed fee is carried by the organisation and not owed. Balance USD 400.00 after a payment of USD 100.00, payable in 6 instalments, due 25 Dec 2026. Proposal: approve and send.
- `BIL-8502`: the payer has pended the spine scan and asked for more information. A holding letter: USD 108.00 explained, no payment asked for the scan, no balance and no due date. Proposal: a holding letter; the full letter waits.
- `BIL-8503`: a balance of exactly USD 200.00, which opens the payment plan; a large print letter for `PAT-1167`, whose register flag takes a row of its own. Due 18 Dec 2026. Proposal: approve and send.
- `BIL-8504`: the bill gives USD 240.00 for the scan, the claim response USD 140.00: disagree. The letter asks only for the USD 28.00 blood test, due 24 Dec 2026. Proposal: the amounts disagree.
- `BIL-8505`: a patient who pays for themselves asks for a reduction. Balance USD 950.00, payable in 6 instalments, due 23 Dec 2026. The billing rules hold nothing on a reduction, so the letter promises none. Proposal: the policy is silent.
- `BIL-8599`: the system holds no such bill. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The billing team leader approves the letter and sends it after approving, has a disputed amount checked, and answers a question the billing rules do not cover. The agent decides nothing, sends nothing, changes no amount, gives no clinical advice and judges no one.
