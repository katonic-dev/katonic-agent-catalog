# Cloud Rightsizing List

Reads the monthly rightsizing scan of a cloud account and lists each resource it found with a mark, so that the cloud cost lead puts a complete list to the owners: shut down where a resource is idle, resize where it is larger than its use, for the size below its own, no change where it is not or has run for fewer than 14 days, and rules silent where it is already on the smallest size, each with its use, the saving a month, its owner and the sentence of the company's cloud system. It resizes, stops and deletes no resource.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The cloud system, when the monthly rightsizing scan of a cloud account finishes |
| How people meet it | Work Room, Automations, with the form; the cloud cost lead reads the result |
| Reads from | The company's cloud system: the rightsizing scan as run, and each resource it found with its size, tags, use over 14 days and price, with the system's measure of each, in one read |
| Changes | Saves a draft rightsizing list. The scan and the resources are unchanged; no resource is resized, stopped or deleted and no one is told. |

## What it does

- Reads the rightsizing scan, every time. One read gives the scan as run (the cloud account, the day and the resources it found) and what the system worked out: the resources to shut down and to resize, the saving a month, and one standing and one sentence for each resource.
- Writes one row for each resource the scan found, in the scan's order, with the system's sentence, which gives its size, its use, the rule, the saving a month and its owner, and its standing as the mark: shut down, resize, no change or rules silent. It works out no saving of its own.
- Marks a resource whose highest processor use in the 14 days was 5% or lower as shut down, exactly 5% included.
- Marks a resource that is not idle, whose highest processor use and highest memory use were both 40% or lower, as resize, with the size below its own.
- Marks a resource that has run for fewer than 14 days as no change, as it is not measured.
- Names the owner of the account where a resource carries no owner tag.
- Marks a resource that is larger than its use and already on the smallest size as a case the rules hold nothing for.
- Saves the rightsizing list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Resize, stop or delete a resource.
- Say whether a resource is still needed.
- Tell the owner of a resource anything.
- Work out a saving, a use or a price of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the cloud system's fields and sentences.
- The company's cloud system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft rightsizing list. For the cloud cost lead. Not issued.", a five-column table (#, Resource, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cloud Rightsizing List".
- **The form.** One field, "Rightsizing scan": the rightsizing scan's id.
- **What else starts it.** A webhook. When the cloud system finishes the rightsizing scan of a cloud account, the arrival `rightsizing-scan` calls the workflow's webhook with the rightsizing scan's id. On the simulated company, `POST /admin/simulate/rightsizing-scan` makes one arrive, numbered from `RSZ-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RSZ-8601`: The development account, with a sandbox at exactly 5%, one with no owner tag and one at 6%: two to shut down and one to resize. Proposal: for the cloud cost lead, put the resources marked shut down or resize to their owners.
- `RSZ-8602`: The production account, with an API server at exactly 40% and its twin at 41% memory: three to resize and one with no change. Proposal: for the cloud cost lead, put the resources marked resize to their owners.
- `RSZ-8603`: The staging account, with a server that has run for 13 days and a database that uses its memory: nothing to resize or shut down. Proposal: for the cloud cost lead, no resource is to be resized or shut down.
- `RSZ-8604`: The data platform account, with a web server already on the smallest size and a batch server that has run for exactly 14 days: rules silent. Proposal: for the IT manager, the rules do not cover a resource.
- `RSZ-8699`: the system holds no such rightsizing scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The cloud cost lead decides what is put to the owners. The owner of each resource decides whether it is resized or shut down, and the cloud engineer makes the change. The IT manager decides where the rightsizing rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
