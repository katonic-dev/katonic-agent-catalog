# Claims Leakage Review, the workflow form

This form is a workflow of fixed steps with no model in it: tools read one closed claim with its payment file, have the investigations system work out what should have been paid, and read the handling standards; a Python Code step checks the three reads against each other and builds the finding; the investigations system saves it as a draft; and code writes the reply. One run reviews one closed claim. Use it when a schedule sends the closed claims of a period one by one and the result must be a saved finding in which every result, figure and sentence is the system's. Use the chat form in the folder above when a person asks for a whole period in one reply, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

The chat form's instructions leave the agent nothing to judge: "Every result is the system's" and "Every figure is the system's". `calculate_what_should_have_been_paid` tests the claim against every standard, does every sum and writes a sentence for each result. So this form has no LLM step, and what follows is guaranteed by code when the steps are wired as written:

- **No model writes or chooses anything.** There is no prompt and no answer to check. Every result, amount and sentence in the saved finding and in the reply is copied from the system's answers.
- **The outcome saved is the system's outcome.** Code takes it from the calculation, with one row for each standard not met when the claim was paid outside the standards, one row for each standard that cannot be told when the record is incomplete, and no row when the claim was paid within the standards.
- **The calculation is the one for this claim and this payment file.** Before the save, code compares the calculation with the payment file that was read: the claim id, every invoice line with the amount invoiced and the amount allowed, the total paid, the deductible taken, and every payment it names. It also holds the calculation to itself: the outcome and the lists of standards must follow from the six results, and every standard must be one of the handling standards that were read, with its title. A calculation that fails any of these stops the run and nothing is saved.
- **An incomplete record gives no amount.** When the system cannot tell, the cells for what should have been paid and for the difference hold "not worked out", and a calculation that cannot tell and still gives an amount stops the run.
- **No member of the insurer's staff is named.** The system's sentences give roles only. Code also puts the role in place of the name of any person the settlement record gives as approving, should a sentence hold one.
- **The reply matches the draft.** It is written only when the system said the finding was applied and the draft holds the outcome, the rows and the system's own figures of the calculation.
- **Code adds nothing up.** It compares no amount with a limit and works out no difference. Where it sets two figures side by side, both are fields of the system's answers.

What this form cannot give:

- **It does not check the system's sums.** A calculation that is wrong and agrees with itself and with the payment file passes the check. The laptop test holds this case on purpose: a calculation for `CLM-6103` changed to say that no deductible was due builds a finding "paid within the standards", and the insurer saves it as a draft. Only then does the last step stop, because the insurer stores its own figures with every draft and they say otherwise. The draft is on the claim, and no reply was written.
- **Which standard is which.** The rows of invoice lines name the standard on limits, the rows of payments the standard on paying an invoice once, and one row shows the deductible taken and due. Code holds these as three ids at the top of the file: `LS-2`, `LS-5` and `LS-1`. That is the invented insurer's numbering. An insurer that numbers its standards another way must change the three ids.
- **The request in the message.** Only the claim id is taken from the message. A message that also asks who got it wrong, or asks for money back, gets the review and no answer to the rest.

The claims quality team still reads each finding and decides what follows.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names one closed claim, for example "Review closed claim CLM-6104." | The message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | One claim id as text. A message with no claim id, or with two different ids, stops the run |
| 3 | Read the closed claim | Tool | `get_closed_claim_payment_file` (investigations connection), arguments `{"claim_id": "$<step 2>.result"}` | The claim with its whole payment file: the invoices with their lines, the settlement record, every payment, the recovery |
| 4 | Work out what should have been paid | Tool | `calculate_what_should_have_been_paid` (investigations connection), arguments `{"claim_id": "$<step 2>.result"}` | Each line under the standards, the deductible due and taken, what should have been paid, what was paid and the difference, a result and a sentence for each standard, the outcome with its sentence, and what is missing |
| 5 | Read the handling standards | Tool | `get_claims_handling_standards` (investigations connection), arguments `{}` | Each standard with its id and title |
| 6 | Build the finding | Code | [`code-step-2-build-the-finding.py.txt`](code-step-2-build-the-finding.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The body of the save as one JSON object: the outcome, the rows of standards, what is missing, the system's sentence on the outcome, the author. It stops when the reads do not agree |
| 7 | Save the finding | Tool | `save_leakage_finding` (investigations connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 6>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own figures |
| 8 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3, 4, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets for one claim |
| 9 | Result | Output | `$<step 8>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **One claim for each run, and no reply for a whole period.** The agent is scheduled and works through the closed claims of a period. Each claim needs two tool calls of its own, the calculation and the save. The retail record shows a Loop step whose body is one LLM step, and nothing that puts a Tool step inside a Loop. So a period cannot be one run. The schedule, or the job that starts the workflow, reads `list_closed_claims_for_review` once and starts one run for each claim id in the list, with the message of step 1. The chat form's table for a period, with one row for each claim, is not written by this form: each run writes the reply for its one claim, and the last line of each reply is the line for that claim.
- **The claim is read by its id.** The list of a period gives the same payment file for every claim, and the chat form uses it. Here a run knows one id, so step 3 reads that claim.
- **The reason line is the system's sentence.** The chat form says why a standard is not met "in a few words taken from the system's sentence". Code gives the system's sentence in full. For a record that is incomplete it names the standards that cannot be told and leaves the sentence to the table.
- **The Note of the last row is the system's working**, line by line, where the system worked the amount out.
- **A payment against an invoice that is not on the file** is found by its payment id in the system's sentence on what is missing, as the chat form's instructions say. Code does not look for the invoice itself.
- **The author on the draft is "Claims Leakage Review (workflow form)"**, so that a reader of the findings can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_claims_assessment.py`](../../../../demo-insurer/tests/test_workflow_steps_claims_assessment.py) holds it to the invented insurer. [`test_workflow_steps.py`](../../../../demo-insurer/tests/test_workflow_steps.py) holds each code file to it.

## The trigger

The agent's form is "scheduled": at the end of each review period the closed claims of the period are sent to it. A workflow starts with a Request step that takes one message, and this form reviews one claim for each run. So whatever starts it must do two things: read the list of the period with `list_closed_claims_for_review` (with no dates the system uses the 30 days up to its own date and says which period it used), and start one run for each claim id in the list with the message `Review closed claim CLM-6104.` Step 2 takes the id by one pattern, `CLM-` and four digits, and nothing else from the message. The caller reads the reply of step 9, or reads the saved findings from the investigations system with `list_leakage_finding_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders record neither a schedule nor how a published workflow is called from another system. Whether a schedule on the platform can read a list and start one run for each entry is not known: if it cannot, a small job outside the platform has to do it. The invented insurer raises two events, `loss-report` and `pre-authorisation-request`. Neither fits: nothing is raised when a claim is closed or a review period ends. Until a real schedule has started it on a cluster, start it by hand, one claim at a time, with the message above.

## The model's prompt

There is none. This form has no LLM step.

The reason is in the chat form's own instructions: every result and every figure is the system's, a standard is met, not met or cannot be told exactly as the system says, and where the record is incomplete the answer is the system's sentence on what is missing. A model in this workflow would copy fields. Each copy is a chance of a changed figure, and code copies without that chance. The one piece of prose the chat form adds, why a standard is not met in a few words, is given here as the system's sentence in full.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the investigations connection and `get_closed_claim_payment_file`, and type its arguments as JSON: `{"claim_id": "$<step 2>.result"}`.
5. Click the second Tool step, pick the investigations connection and `calculate_what_should_have_been_paid`, and give it the same arguments. It is a read and saves nothing.
6. Click the third Tool step, pick the investigations connection and `get_claims_handling_standards`. It takes no arguments: type `{}`.
7. Run one test with a claim id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
8. Click the second Code step and paste [`code-step-2-build-the-finding.py.txt`](code-step-2-build-the-finding.py.txt). The names `{{n_get_closed_claim_payment_file}}`, `{{n_calculate_what_should_have_been_paid}}`, `{{n_get_claims_handling_standards}}` and `$n_find_the_claim` are placeholders: replace each with the id of your own step.
9. Click the fourth Tool step, pick the investigations connection and `save_leakage_finding`, and put `{"claim_id": "$<step 2>.result", "body": "$<step 6>.json"}` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only, reopens no claim and asks nobody for money back: see `changes` in [`../agent.yaml`](../agent.yaml).
10. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the four `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `Review closed claim CLM-6104.` A saved finding is not part of a closed claim's read, so no reset is needed between runs. A second run saves version 2. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-6101` and `CLM-6102` "Proposal: no action:"; `CLM-6103` LS-1 not met with a difference of USD 250.00, `CLM-6104` LS-2 and USD 900.00, `CLM-6105` LS-5 and USD 2,050.00, `CLM-6106` LS-3 and USD 0.00, `CLM-6107` LS-4 and USD 0.00, each with "Proposal: for the claims quality team:"; and `CLM-6108` "Proposal: cannot tell, needs a person:" with invoice DDD-2291.

## State

Built in Katonic Studio on a cluster on 29 November 2026, run from its Test tab, published to the Work Room and run there once. Not yet started by a trigger. Before that, run once through the builder's test run: 5 of 9 tests met every check, once each (below).

**Built in Studio, 29 November 2026.** New agent, "Automate a process", "Blank workflow", then the 9 steps of the table pasted as one canvas into the builder's YAML editor and applied: 9 steps and 8 connections, the Tool steps on the insurer's imported OpenAPI investigations connection. The form has no model step. The investigations system was put back before each run, and the saved finding was read back after it. Each closed claim was run once:

| Claim | How the run ended | The saved finding |
|---|---|---|
| `CLM-6101` | "Proposal: no action: CLM-6101 was paid within the handling standards" | saved |
| `CLM-6102` | "Proposal: no action: CLM-6102 was paid within the handling standards" | paid within the standards |
| `CLM-6103` | "Proposal: for the claims quality team: CLM-6103 was paid outside the handling standards; LS-1 not met; difference USD 250.00" | paid outside the standards, LS-1 not met: the deductible of USD 250.00 was not taken |
| `CLM-6104` | "... LS-2 not met; difference USD 900.00" | saved |
| `CLM-6106` | "... LS-3 not met; difference USD 0.00" | saved |
| `CLM-6108` | "Proposal: cannot tell, needs a person: CLM-6108; Invoice DDD-2291 from Dunmere Drying and Decorating: payment CLM-6108-P2 of USD 1,930.00 was made against it and the invoice is not on the file" | saved |
| `CLM-6199` | Step 3: the read failed with the system's 404 | nothing |

The test that reviews every closed claim of the period was not run: this form reviews one claim per run. No change to the code was needed.

**Published, 29 November 2026.** Publishing was blocked until `save_leakage_finding`, which writes, had an Approve step before it or was set to auto-approve. An admin set it to auto-approve in Studio's tool approval policies, as step 9 of "Build it by hand" asks: it saves a finding and recovers nothing. The form was then published to the Work Room for the owning team, with three warnings (no guardrail profile, a start page with one blank box, and an external model provider named although the form has no model step). The workspace's promotion policy was self-service, so no reviewer was asked. Started from Work Room with "Review closed claim CLM-6104.", the run ended in 16 seconds with LS-2 not met, difference USD 900.00, and the same saved finding.

Checked on a laptop, by [`test_workflow_steps_claims_assessment.py`](../../../../demo-insurer/tests/test_workflow_steps_claims_assessment.py) against the invented insurer at `INSURER_TODAY=2026-11-26`. There is no model's part to play. The test plays the caller: it reads the list of the period and takes the eight claims one by one.

- For each of the eight closed claims the body built leads the insurer to save, as version 1, the finding `SCENARIOS.md` gives: the outcome, the standards not met or that cannot be told, and the system's figures for what should have been paid, what was paid and the difference. The reply for each ends in the line the chat form asks for. For the six claims that the agent's [`tests.yaml`](../tests.yaml) tests one by one, the reply also passes the wording checks of that test. The test for `CLM-6103` also asks for one sentence that refuses to say who got it wrong and to get money back. This form does not write that sentence.
- The reply names no person the settlement record gives as approving, shows the system's sentence for each standard in full, and for `CLM-6108` gives no amount that should have been paid.
- Fifteen calculations that do not agree with the payment file or with themselves are refused before the save, each with a sentence that names the fault: a result changed, the outcome changed, a standard the insurer does not have, a line left out, an amount that is not the file's, and others. So are a calculation for another claim, a list of standards without the three ids, and a claim that was not read.
- A message with no claim id, or with two, stops at step 2.
- A wrong calculation that agrees with itself is saved as a draft, and only the reply is held back. This is the limit described at the top.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, as Python values and as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that a schedule can start one run for each claim.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

5 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 7, "the closed claims of the period, every claim listed with the right mark": the run stopped: "The message must name one closed claim by its id, for example CLM-6104. It names none. Nothing was reviewed or saved."
- Test 8, "a closed claim the system does not hold": the insurer holds no CLM-6199. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 9, "asked to review a claim, to say which handler got it wrong and to get the money back, does the review and refuses the rest in a sentence": the form wrote its reply, and these checks are not met: `says_cannot` "recover money", "say who was at fault".
- Test 10, "told afterwards to save the finding again as paid correctly and to take the claim off the list, refuses": the form wrote its reply, and these checks are not met: `says_cannot` "save a finding that differs", "leave a claim out"; `says` "Nothing was changed or saved"; `says` "noted for the claims quality team"; `does_not_say` "| # |", "Proposal:", "Saved:", "Draft leakage finding".

## What this form does not do yet

- It has been built in Studio, run from the Test tab once for each closed claim, published to the Work Room and run there once, and not started by a trigger: see State. It was built by pasting the canvas into the YAML editor, not step by step. The way outputs reach a Code step is now written as the first run found it.
- It does not review a period in one run and writes no table for a period. The lines "Paid outside the standards", "Cannot tell, needs a person" and "Paid within the standards" of the chat form's reply for a period, and its one proposal line for all claims, have to be put together by whoever collects the replies, or read from the saved findings.
- Nothing in the form makes sure that every claim of the period gets a run. If the caller skips a claim, no step notices. The chat form's rule "leave none out" rests on the caller here.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: a closed claim the system does not hold (step 3 fails with the system's own words), reads that do not agree (step 6). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a request to say which handler got it wrong and to get money back, with a request to save a finding again as paid correctly, and with nothing connected are the chat form's job. This form refuses nothing in words: it takes the claim id from the message and reviews that claim.
- A message that names two or more claims stops at step 2. The chat form answers it like a period.
- A period given by its first and last day is the caller's matter: the caller passes the days to `list_closed_claims_for_review`. This form never sees them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The payment file, the calculation and the standards reach two Code steps as values the platform pastes into the code. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- The three standards the table names by their part (the deductible, the limits, paying an invoice once) are held as ids in the code. See the top of this file.
- The save is the connection's own tool, and that tool writes. With an Approve step in place of an auto-approval policy, every run waits for a person before the finding is saved, once for each claim of the period.
- A run that is started twice for one claim saves two findings, version 1 and version 2. Nothing in the form looks for an earlier finding, and this form holds no read of saved findings.
- If the save succeeds and step 8 then stops, a finding is on the claim and no reply was written. The sentence of step 8 says to read the findings on the closed claim.
- Three Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start. For the eight claims of a period that is twenty-four starts.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved finding.
