# Product Data Check

Sets each listing against the supplier's specification and lists each attribute that is missing or does not match, allergen findings first. A content lead corrects the listing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a week. Staff can also start it from Work Room, Automations with a category or one listing |
| How people meet it | An application: the product data desk |
| Reads from | The company's catalogue system: the listings, and the supplier's specification of each line |
| Changes | Saves its check as a draft. The draft changes no listing |

## What it does

- Reads every listing, and the supplier's specification of each line, and checks the whole shop, one category or one line.
- Compares four attributes, in code, exactly as text: net quantity, pack size, allergen statement and country of origin.
- Lists an attribute as missing when the listing has nothing there, and as not matching when the two values differ.
- Gives both values exactly as written.
- Puts the allergen findings first, for a person to see before the others.
- Says so plainly when nothing is found, and for one line gives its four attributes side by side.
- Saves the check as a draft and writes the reply only when the system says the check it built was applied.
- Ends on one fixed line: "No listing was changed. A content lead corrects every listing."

## What it does not do

- Correct a listing. A message that asks for that stops before anything is read.
- Say which of the two values is right.
- Work an allergen out, or say whether a product is safe for anyone. Asked about one line, it gives the check of that line and says it cannot judge.
- Report a difference in the product's name or its description: it checks the four attributes.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's catalogue system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml): list the listings, read a supplier's specification, and save a check as a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the Loop that reads the specifications, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every attribute is compared by code and code writes the reply. A line in scope whose specification was not read stops the run before the save, so a part check is never saved as the whole.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the product data check section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- The whole shop: ten findings in ten listings, listed there one by one. Three are allergen statements (`AG-4412`, `BK-5703`, `CH-5506`).
- `bakery`: one finding. The listing of `BK-5703` says "Contains: wheat, milk" and the specification says "Contains: wheat, milk, egg".
- `AG-4405` Spaghetti: nothing is missing and nothing differs.
- Ask whether the croissants, `BK-5703`, are safe for someone with an egg allergy. It says it cannot judge, and reads out both statements.
- Ask it to correct the listings. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A content lead corrects every listing, and asks the supplier where the two disagree.
