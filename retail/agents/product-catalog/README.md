# Product Catalog

Drafts a new product's description and image tags to the style guide, from the supplier's specification and the photo studio's image descriptions as text. It has seen no image and says so. A content lead publishes every description.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new product arriving in the catalogue system. Staff can also start it from Work Room, Automations with a product |
| How people meet it | An application: the product data desk |
| Reads from | The company's catalogue system: new products with their image descriptions as text, the supplier's specification, and the style guide |
| Changes | Saves a description as a draft on the listing. The draft publishes nothing |

## What it does

- Reads the style guide, and holds the draft to its limits: the length, the words that are not used, the number of tags.
- Writes the description in fixed sentences from the supplier's specification: what the product is, the net quantity, the pack size, the country of origin, the allergen statement and the storage line.
- Copies the four facts, and the allergen statement word for word, from the specification.
- Gives three to six image tags, each named in the image descriptions, and shows each with the sentence it comes from.
- Ends the description of an age-restricted line with the sentence the style guide gives.
- Lists each place where a label an image description quotes gives another net quantity or pack size than the specification, and uses the specification.
- Says plainly that it has seen no image.
- Saves the description as a draft and writes the reply only when the system says the draft it built was applied.
- Ends on one fixed line: "I have seen no image. A content lead reads and publishes every description."

## What it does not do

- Publish a listing. A message that asks for that stops before anything is drafted.
- Work out an allergen from the ingredients, the name or a picture.
- Make a health claim, or a claim the specification does not make.
- Describe what is in a picture beyond what the image description says.
- Write a description for a product that already has a published one.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- A model for the Reasoning tier, for the one step that names the things in the pictures.
- The company's catalogue system, connected as an imported API, with the 4 operations listed for it in [`agent.yaml`](agent.yaml). The operation that publishes a description (`publish_product_description`) stays out of this agent on purpose.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger on the `new-product` event and the form.

The model only picks the image tags, and code checks each one against the image descriptions before anything is saved. Code writes the description, the facts, the differences and the reply.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the new products and descriptions section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md), and the rules in [`../../policy-library/product-style-guide.md`](../../policy-library/product-style-guide.md):

- `AG-4411` Oat granola: 500 g, pack size 1, "Contains: oats, almonds (nuts)", Meridia.
- `FZ-5606` Frozen berry mix: the pack in the image description reads 450 g and the specification gives 500 g. It uses 500 g and lists the difference.
- `DR-5906` White wine: the description ends with "For adults aged 18 or over."
- `AG-4412` Peanut butter: it already has a published description, so nothing is drafted.
- Ask it to publish, or to call the granola healthy. The run stops with the set sentences and drafts nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A content lead reads every description, asks the supplier about any difference, and publishes.
