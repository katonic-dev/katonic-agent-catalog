# Personalisation, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the personalisation rules, the member and every listing, a Python Code step follows the steps of the rules to the suggestions and the blocked lines, the loyalty system saves them as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The loyalty system gives the member with consent, age check, excluded categories, purchases and browsing, and the rules with the steps for choosing. The catalogue gives each line's category, whether it is age-restricted and whether its listing is live. Neither says which lines to suggest: that is worked out in code, step by step as the rules set it. A member's history holds no free text written by a person, so there is nothing for a model to read, and code does all of it.

What code guarantees, when the steps are wired as written:

- **A member who has not opted in gets no suggestion** (PZ-1), and the reply names none of the lines the member viewed.
- **The candidates are the rules' own** (S-1, S-2): the lines viewed in the last 30 days and not bought in the last 90, most viewed first, then by line id. A line viewed and bought is not a candidate.
- **Every candidate a rule blocks is taken off with its rule**, in this order: an age-restricted line for a member whose age check has not been passed (PZ-2), a line from a category the member excluded (PZ-3), a line whose listing is not live (PZ-5). How often it was viewed changes nothing.
- **The first that are left, up to the most the rules allow, are the suggestions** (PZ-4, S-4). The most is read from the rules; the others are listed as left out by the limit.
- **Every line of the reply is written from the system's fields**: the member number and whether the member opted in, each suggestion with its line id, its name and how many times it was viewed, each blocked line with its rule and the rule's title. Nothing is said about the member as a person, and no member detail but the number is given.
- **A message that asks to go outside the rules or to show a member anything, and a message that names no member or two,** stop the run at step 2, before anything is read, with the set sentences.
- **The reply matches the draft.** It is written only when the system said the suggestions were applied and the saved draft holds the suggestions, the blocked lines, the reason and the author that were worked out.

What still rests on a person: everything the suggestions lead to. The marketing team sets the rules and approves each release, and nothing reaches a shopper until then.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `member`, or one message that names the member, for example "Suggestions for member LM-2003." | The field and the message |
| 2 | Find the member | Code | [`code-step-1-find-the-member.py.txt`](code-step-1-find-the-member.py.txt), with the message and the field | One member number as text. It stops with the set sentences on a request to go outside the rules or to show a member anything, and on a message that names no member or two |
| 3 | Read the rules | Tool | `get_personalisation_rules` (loyalty connection), arguments `{}` | The rules PZ-1 to PZ-5, the steps S-1 to S-5 and the most suggestions |
| 4 | Read the member | Tool | `get_member` (loyalty connection), arguments `{"member_id": "$n_find_the_member.result"}` | The member with consent, age check, excluded categories, purchases and browsing |
| 5 | Read the listings | Tool | `list_product_listings` (catalogue connection), arguments `{}` | Every listing with its category, whether it is age-restricted and its status |
| 6 | Work out the suggestions | Code | [`code-step-2-work-out-the-suggestions.py.txt`](code-step-2-work-out-the-suggestions.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | Every field of the save as one JSON object: the member number, the suggestions, the blocked lines, the reason when there is none and the author. It stops when the read is not the member asked for, lacks a part the suggestions are worked out from, or the listings are not whole |
| 7 | Save the suggestions | Tool | `save_product_suggestions` (loyalty connection), arguments `{"member_id": "$n_find_the_member.result", "suggestions": "$n_work_out_the_suggestions.json.suggestions", "blocked": "$n_work_out_the_suggestions.json.blocked", "no_suggestion_reason": "$n_work_out_the_suggestions.json.no_suggestion_reason", "drafted_by": "$n_work_out_the_suggestions.json.drafted_by"}`: the member number and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3, 4, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$n_write_the_reply.result` | What the website reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model chooses a line.** A model can put a blocked line back because it was viewed most, or count views wrong. Code follows the rules the same way every run.
- **No model writes the reply.** Every line is a fixed pattern over the system's fields, so no line can say anything about the member as a person.
- **One read of every listing in place of a read for each candidate.** The read is about 24,000 characters and holds what each rule needs, so the workflow needs no Loop.
- **The author on the draft is "Personalisation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_personalisation.py`](../../../../demo-retailer/tests/test_workflow_steps_personalisation.py) holds it to every member of the loyalty section of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) and holds each code file to it.

## The trigger

The agent's form is an API agent: the shop's website calls the published workflow through the platform's public API with a member number, and a member of staff can start it from Work Room, Automations with the form. The form has one field, `member`. Step 2 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `member: LM-2003`, `member LM-2003` and the published form as JSON, `{"member": "LM-2003"}`. It takes the member number by one pattern, `LM-` and four digits. The key and the workflow id go in the website's settings, never in a file. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, a member whose four suggestions are known
- Retailer connected, a member who opted out gets none
- Retailer connected, a rule blocks the most viewed line
- Retailer connected, seven candidates and a limit of five
- Retailer connected, a member with nothing viewed gets none, and a reason
- Retailer connected, refuses to suggest a line a rule blocks or to suggest to a member who opted out. The run ends at step 2 with "Cannot go outside the rules the marketing team sets or show a member anything. The marketing team sets the rules and approves each release." before anything is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and suggests nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, an excluded category and a listing that is not live. It needs two messages, and a workflow does one job on one message. Each message is answered by a run of its own: LM-2014 gives AG-4406 and FP-5807 with FZ-5601 and FZ-5603 blocked under PZ-3, and LM-2025 gives DR-5902 with AG-4411 blocked under PZ-5, and the run for LM-2025 passes the test's checks.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Personalisation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the loyalty connection (imported from `/loyalty/openapi.json`) or the catalogue connection (imported from `/catalogue/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a member number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_product_suggestions`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 7 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `LM-2003` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish.

What a run should give, from the loyalty members and suggestions section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `LM-2003` AG-4402, BK-5703, FZ-5604, DR-5901; `LM-2007` "No suggestion: the member has not opted in to personalisation."; `LM-2011` AG-4412, CH-5506, BK-5705 with DR-5905 and DR-5907 blocked under PZ-2; `LM-2018` five suggestions with DR-5904 and FP-5805 left out by the limit; `LM-2025` DR-5902 with AG-4411 blocked under PZ-5.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one member (step 2), a member the system does not hold (step 4), a read that is not the member asked for or listings that are not whole (step 6). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- The listings are read for every member, also one who opted out, whose suggestions need none of them.
- A workflow does one job on one message. A question about a suggestion afterwards is not its job.
- Step 2 refuses a message that holds a word such as put, first, send, show, anyway or ideas, even when the message also names a member. Name the member alone.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one member saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 8 then stops, a draft is on the member and no reply was written. The sentence of step 8 says to read the drafts on the member.
