# Katonic simulated companies

A sandbox of {count} simulated companies to build and test AI agents on.

Each one is a small service that plays the back-office systems of a company: a bank, an insurer, a telecom operator, a hospital network, a city authority and more. An agent reads from those systems and acts on them through MCP or OpenAPI. Afterwards the service tells you which operations the agent called and which records it changed, so a run is marked by what happened and not by what the agent said.

[![A run of the example with no model. A script plays the agent: it blocks a lost card in the simulated bank through MCP, and one guessed argument is refused. Then the bank lists the calls and the one record that changed.](examples/mark_a_run.svg)](examples/README.md)

The picture replays one run of [the example with no model](examples/README.md) at reading speed.

A company runs on a laptop with Python. It needs no platform, no account and no model key.

Every company, person, account and record here is simulated. Nothing describes a real organisation or a real customer.

## Why this exists

We build agents for enterprise work. Synthetic data gave us rows to read. An agent also needs to look things up, save a draft, make a change and wait for a person. That takes systems. So we built simulated companies to test our own agents on, and these are all of them.

## Start one in two minutes

```
git clone https://github.com/{copy}.git
cd {copy_name}/{home}/demo-bank
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

No key was set, so the start makes one and prints it on the terminal. Open <http://localhost:8080> for the list of the bank's systems, then read a record with the key:

```
curl -H "X-API-Key: <key>" "http://localhost:8080/core/customers?name=Marrowick"
```

To give a system to an agent, point an MCP client at its address, for example `http://localhost:8080/core/mcp`, and send the key in the header `X-API-Key`. A tool that reads OpenAPI can load `http://localhost:8080/core/openapi.json`.

Every company starts the same way from its own folder, on Python 3.11 or newer. Each folder has a Dockerfile too.

## Start all of them

From the `{home}` folder:

```
pip install -r demo-bank/requirements.txt
python start_all.py
```

This starts every company on its own port, on the date its tests use, with one key for all of them. The ports and the dates are in the table below and in `companies.json`. Set `SIMULATED_COMPANIES_KEY` to choose the key; left unset, a key is made and printed once. `python start_all.py demo-bank demo-health` starts those two. Ctrl+C stops them all.

To see that every company starts on your machine, run `python start_all.py --check`. It starts them, waits until each one answers on its port, on its date and with the key, and then stops them.

## The companies

| Company | It plays | Systems | Operations | Date its tests use | Port with `start_all.py` |
|---|---|---|---|---|---|
{table}

Each folder is one service. Its `README.md` lists the systems, the settings and the events. Its `SCENARIOS.md` lists the cases planted in the data, with their right answers. Start a company with the setting in the last column and it holds the data its tests prove those answers on.

## What each system gives an agent

For each system `<path>` of a company:

- `<path>/mcp` is its MCP address over streamable HTTP. `<path>/sse` is the same tools over SSE.
- `<path>/openapi.json` is its OpenAPI 3.0.3 document. The MCP tools are built from it, so the two say the same.
- `<path>/docs` is its docs page. It loads nothing from the internet.

Every operation says what it does to the data: it reads, it saves a draft, or it changes a record. The OpenAPI document says so in `x-effect`, and the MCP tool list says so in the protocol's hints. Across the {count} companies there are {systems} systems and {operations} operations: {reads} read, {drafts} save a draft and {changes} change a record.

A company keeps its own state. A change really changes the record, and the answer says so.

## Test an agent on one

These admin routes need the key. Together they mark a run:

1. `POST /admin/reset` puts the data back to the start.
2. Do your own set-up. For example, make a new item arrive with one of the company's `POST /admin/simulate/...` routes.
3. `POST /admin/mark` sets a point to compare from.
4. Let the agent work.
5. `GET /admin/changes?since=mark` lists every record added, removed or changed since the mark. `GET /admin/calls?since=mark` lists every operation called since the mark, through the API or through MCP, and what came of each call.

So two questions are answered by the service: did the agent change the right record and nothing else, and did it call this tool.

[`examples/mark_a_run.py`](examples/README.md) runs these steps from start to end, with no model. A small script plays the agent: it blocks a lost card through MCP, and the run is marked by what the bank holds afterwards.

More that helps a test:

- **An address with fewer tools.** Add `?effects=read,draft` to a system's MCP address or OpenAPI document and it lists no operation that changes a record. Through MCP, a call to a tool the address does not list is refused.
- **A guessed argument is refused.** An argument that an operation does not have is refused, through the API and through MCP, and nothing is saved. The answer lists the arguments the operation takes.
- **Cases with right answers.** `SCENARIOS.md` in each folder describes the cases planted in the data and what a right answer holds.
- **The same data on every start.** With the same date setting a company holds the same data on each start, so a run can be repeated.
- **Events.** A company can call a URL of yours when a new item arrives, so an agent can be started by an event.

## What these are not

- They are not copies of named products, and nothing here is a tested integration with one.
- They are not for production and not for real data. Run them on a laptop or a development cluster, with a key of your own. [SECURITY.md](SECURITY.md) says how they are protected and where the limits are.
- They hold no model and no agent. You bring the agent.
- They are not a benchmark with a score. The right answers are written down, and one example marks a single run, but nothing here scores an agent across the cases.

## Other open projects to know

We read the code of twenty open projects before opening this one. Several do things these companies do not, and a scored benchmark is the main one.

- **Scored benchmarks of enterprise work:** [EnterpriseOps-Gym](https://github.com/ServiceNow/EnterpriseOps-Gym), [TheAgentCompany](https://github.com/TheAgentCompany/TheAgentCompany), [EnterpriseBench](https://github.com/ast-fri/EnterpriseBench), [CRMArena](https://github.com/SalesforceAIResearch/CRMArena) and [WorkArena](https://github.com/ServiceNow/WorkArena).
- **Customer service conversations with a careful way of marking a run:** [tau-bench](https://github.com/sierra-research/tau-bench) and [tau2-bench](https://github.com/sierra-research/tau2-bench).
- **One industry system each:** [MedAgentBench](https://github.com/stanfordmlgroup/MedAgentBench) for a hospital's patient record and [AssetOpsBench](https://github.com/IBM/AssetOpsBench) for a plant's maintenance.
- **Real open-source products behind MCP:** [EnterpriseLab](https://github.com/ast-fri/EnterpriseLab).

What these companies add, of the projects we read: the back office of several industries, with every system's source in the repository, every operation both an API call and an MCP tool, and nothing to sign up for.

A longer comparison, with a link to each project: [What open environments exist for testing enterprise AI agents?](https://www.katonic.ai/blog/open-environments-for-testing-enterprise-ai-agents)

## Questions

### What is a simulated company for testing AI agents?

A small service that plays the back-office systems of a business. The bank here plays core banking, cards, payments, lending and more. It stands in for those systems while you build and test an agent. Its data is simulated, and nothing in it describes a real organisation or a real customer. [A longer answer](https://www.katonic.ai/blog/what-is-a-simulated-company-for-testing-ai-agents).

### How do I test an AI agent without touching production systems?

Start one of these companies and point the agent at it. The agent reads and acts on the company's systems through MCP or OpenAPI, and no production system is touched. A company runs on a laptop or a development cluster. [A longer answer](https://www.katonic.ai/blog/how-to-test-an-ai-agent-without-production-systems).

### How do I check what an AI agent actually changed?

Ask the company. `POST /admin/mark` sets a point to compare from. After the run, `GET /admin/changes?since=mark` lists every record added, removed or changed, and `GET /admin/calls?since=mark` lists every operation called and what came of each call. [The example](examples/README.md) shows both answers for one run. [A longer answer](https://www.katonic.ai/blog/how-to-check-what-an-ai-agent-changed).

### How do I give an AI agent read-only tools over MCP?

Add `?effects=read` to a system's MCP address. That address lists the tools that read and no others, and a call to any other tool is refused. With `?effects=read,draft` the address also lists the tools that save a draft. [A longer answer](https://www.katonic.ai/blog/read-only-mcp-tools-for-an-ai-agent).

### How do I test a human approval step in an agent workflow?

Give the agent an address with `?effects=read,draft`. It can prepare the work and save it as a draft, and that address lists no tool that changes a record. Your test plays the person: it reads the draft, then makes the change through the full address or leaves it. Afterwards `GET /admin/changes?since=mark` says what changed. [A longer answer](https://www.katonic.ai/blog/how-to-test-a-human-approval-step-in-an-agent-workflow).

### How do I make AI agent tests repeatable?

Start the company with the date setting from the table above. It then holds the same data on every start. `POST /admin/reset` puts the data back to the start between runs. [A longer answer](https://www.katonic.ai/blog/how-to-make-ai-agent-tests-repeatable).

### Is there a simulated bank to test an AI agent on?

Yes. Meridian Trust Bank is in [`demo-bank`](demo-bank/README.md). Its systems include core banking, cards, payments, lending, screening, fraud cases and complaints. The table above lists the other companies.

### Are there MCP servers with data to test an agent on?

Yes. Every system of every company here is an MCP server, {systems} in all. Each one serves its tools at `<path>/mcp`. The data is simulated, and each company's `SCENARIOS.md` lists the cases planted in it, with their right answers.

### Who makes this?

Katonic. We sell a platform to build, run and govern AI agents on your infrastructure. The companies need none of it, and they are free under Apache-2.0.

## Where the companies are written

This folder is a copy. The companies are written and tested in the [Katonic Agent Catalog]({source}), next to the agent packs that are built on them, and a script writes them here. The file `COPIED-FROM` names the commit of the catalogue this copy was written from.

- **A problem, a question or an idea:** open an issue in this repository.
- **A change:** open a pull request in the catalogue. A change made in this folder would be overwritten by the next copy. [CONTRIBUTING.md](CONTRIBUTING.md) says how.

A link in these pages that leads to an agent pack goes to the catalogue. The packs show what is built on a company: the instructions, the tests and a build guide for each agent on the [Katonic platform](https://www.katonic.ai).

## Tests

Each company carries its tests. From a company's folder:

```
pip install -r requirements-dev.txt
pytest
```

{tests} test functions travel with this copy. The tests that check the catalogue's agent packs against a company stay in the catalogue, because the packs are not here.

## Licence

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
