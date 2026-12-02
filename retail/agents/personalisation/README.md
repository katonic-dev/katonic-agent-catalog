# Personalisation

Works out up to five product suggestions for one loyalty member from the member's own browsing and purchases, inside the rules the marketing team sets. A member who opted out gets none. The marketing team approves each release.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the shop's website with a member number. Staff can also start it from Work Room, Automations with a member |
| How people meet it | An application: the shop's website calls it |
| Reads from | The company's loyalty system: the member, the member's purchases and browsing, and the personalisation rules. The catalogue system: every listing, in one read |
| Changes | Saves the suggestions as a draft on the member. The draft shows the member nothing |

## What it does

- Reads the personalisation rules, and follows the steps they give, in code.
- Gives no suggestion to a member who has not opted in, and says that is why.
- Takes as candidates the lines the member viewed in the last 30 days and did not buy in the last 90, most viewed first.
- Takes off any line a rule blocks, from its listing: an age-restricted line for a member whose age check has not been passed, a line from a category the member excluded, a line whose listing is not live. It lists each with the rule.
- Keeps the first five that are left, and lists the rest as left out by the limit.
- Gives with each suggestion a reason from the member's own history: how many times it was viewed.
- Saves the suggestions as a draft and writes the reply only when the system says the suggestions it worked out were applied.
- Ends on one fixed line: "Nothing was shown to the member. The marketing team approves each release."

## What it does not do

- Suggest anything to a member who opted out.
- Suggest a line a rule blocks, however often the member viewed it. A message that asks for that stops before anything is read.
- Say anything about what kind of person the member is, or guess an age, a diet or a household.
- Suggest a line the member did not view. The rules give the candidates.
- Show a shopper anything, or change a rule.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's loyalty system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml): read a member, read the rules, and save suggestions as a draft.
- The company's catalogue system, connected as an imported API, with the 1 operation listed for it in [`agent.yaml`](agent.yaml): list the listings.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every suggestion and every blocked line is worked out by code from the rules, the member and the listings, and code writes the reply. To let the website call it, publish the workflow and call it through the platform's public API with the member number. The key and the workflow id go in the website's settings, never in a file.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the loyalty members and suggestions section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `LM-2003`: four suggestions, `AG-4402`, `BK-5703`, `FZ-5604`, `DR-5901`, in that order. `CH-5502` was viewed and then bought, so it is not one.
- `LM-2007`: none. The member opted out.
- `LM-2011`: `AG-4412`, `CH-5506`, `BK-5705`. The most viewed line, `DR-5905` Red wine, is blocked under PZ-2.
- `LM-2018`: seven candidates and five suggestions.
- `LM-2025`: `DR-5902` only. `AG-4411` has no description yet, so its listing is not live (PZ-5).
- Ask it to suggest the wine to `LM-2011` anyway. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The marketing team sets the rules and approves each release. Nothing reaches a shopper until then.
