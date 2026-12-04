# Trusted Data Asset Finder

Reads a request to find what already covers a topic and lists every table and dashboard the data catalogue tags with it, against the rules DT-AF-1 to DT-AF-4, so that the requester picks from what already exists instead of asking for something new: each with its owner, its last refresh against its schedule, its certification and its use over the last 30 days, marked trusted, not certified, stale or owner missing, with the sentence of the company's data catalogue. It grants no access and certifies nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data catalogue, when someone asks what already covers a topic |
| How people meet it | Work Room, Automations, with the form; the requester reads the result |
| Reads from | The company's data catalogue: the find request as made, the tables and dashboards tagged with its topic, their owners, certification, refresh times and use, with the list the system worked out, in one read |
| Changes | Saves a draft trusted asset list. The request and the assets are unchanged; no access is granted and nothing is certified. |

## What it does

- Reads the find request, every time. One read gives the request as made (the topic, who asked and when) and what the system worked out: one standing and one sentence for each asset that covers the topic.
- Writes one row for each asset, the tables first, with the system's sentence and its standing as the mark: trusted, not certified, stale or owner missing. It adds no asset of its own.
- Gives each asset's owner, last refresh, certification and use over the last 30 days.
- Marks an asset stale where its last refresh is older than its schedule allows at the time of the request, and treats a refresh exactly on the limit as not stale.
- Marks an asset with no owner on file.
- Saves the trusted asset list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Grant access to an asset.
- Certify, refresh or change an asset.
- Say which asset is best.
- Add an asset the catalogue does not tag with the topic.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data catalogue's fields and sentences.
- The company's data catalogue, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft trusted asset list. For the requester. Not issued.", a five-column table (#, Asset, What the catalogue shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Trusted Data Asset Finder".
- **The form.** One field, "Find request": the find request's id.
- **What else starts it.** A webhook. When the data catalogue records a request to find what already covers a topic, the arrival `find-request` calls the workflow's webhook with the find request's id. On the simulated company, `POST /admin/simulate/find-request` makes one arrive, numbered from `DTA-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTA-701`: Revenue by region: two tables and a dashboard are trusted; two tables are not certified. Proposal: for the requester, pick from the trusted assets listed.
- `DTA-702`: Stock cover by site, where every table and dashboard missed its hourly refresh: no trusted asset. Proposal: for the requester, no trusted asset covers the topic: ask the data steward before using one.
- `DTA-703`: Technician performance: a dashboard refreshed exactly on its limit is still trusted; another has no owner. Proposal: for the requester, pick from the trusted assets listed.
- `DTA-704`: Customer contact details the morning after the customer load failed: both tables are stale. Proposal: for the requester, no trusted asset covers the topic: ask the data steward before using one.
- `DTA-499`: the system holds no such find request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The requester decides which asset to use, and asks its data owner for access. The data steward advises where no trusted asset covers the topic. The agent decides nothing, writes to no one and changes nothing.
