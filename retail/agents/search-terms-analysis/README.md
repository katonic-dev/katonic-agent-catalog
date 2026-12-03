# Search Terms Analysis

Lists what shoppers searched for and did not find in a month, grouped by what they seem to have wanted, with the searches behind each group. The e-commerce team decides what to change.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a month, for the period just ended. Staff can also start it from Work Room, Automations with a period |
| How people meet it | The analysis is sent to the e-commerce team |
| Reads from | The company's catalogue system: a month of the shop's search log, and the product listings |
| Changes | Saves its analysis as a draft. The draft changes nothing in the shop |

## What it does

- Reads the whole search log of the period and keeps the terms that found nothing.
- Groups those terms by what the shoppers seem to have wanted, and marks each group as a kind of product the shop does not sell, a product it sells typed with another spelling, or a search for help.
- Reads the listings, so that a spelling names the listing it seems to mean.
- Gives each term with its searches, and each group with its total, largest first, all from the log.
- Names each group by its most searched term, and says that the groups are a reading of the words, for a person to check.
- Saves the analysis as a draft and writes the reply only when the system says the analysis it built was applied.
- Ends on one fixed line: "Nothing in the shop was changed. The e-commerce team decides what to change."

## What it does not do

- Change the search, the range or a listing. A message that asks for that stops before anything is read.
- Say that a product should be added to the range.
- List a term that found results, however few.
- Say who searched. The log holds terms and counts, and no shopper.
- Analyse a month that has not ended.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- A model for the Reasoning tier, for the one step that groups the terms.
- The company's catalogue system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml): read the search log, list the listings, and save an analysis as a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

The model only groups the terms and marks each group's kind, and code checks its answer against the log and the listings before anything is saved. Code writes every count, every name and the reply.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the search terms section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- Period `2026-10`: twenty terms found nothing, 2,429 searches, in five groups. The largest is milk made from plants, 597 searches, and the most searched term is `oat milk`, 301.
- Four terms are misspellings of products the shop sells: `yogurt`, `mozarella`, `spagetti`, `shampo`.
- `almond` found two results and is not on the list.
- Period `2026-11`: the month has not ended.
- Ask it to add oat milk to the range. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The e-commerce team decides what to change in the shop.
