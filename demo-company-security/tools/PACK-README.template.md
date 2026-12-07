# AI agents for security: 35 examples with tests

@@count@@ AI agent examples for a security team: alert triage for the SOC, reported phishing email triage, vulnerability fix shortlists, risky sign-in investigation, privileged access reviews, incident timelines and reports, detection rule drafts, security questionnaires and more.

They are built on the Katonic platform and specified against the security systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md).

The company's security systems run with their tests in [demo-company-security](../demo-company-security/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the security department, and a named person decides. No agent closes an alert, isolates a host, disables an account, revokes a grant, blocks a sender, purges mail, deploys a rule, applies a fix, sends a message or changes a record. The last line of every reply hands the decision to a named role.

## Three things to know before you read the table

- @@kinds@@ A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved.@@model_line@@@@chat_line@@
- **The system does the sums.** Days, working days, hours, counts, amounts and differences come from the company's security systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.**

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
@@rows@@

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's security systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The department's own pages, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-company-security/`](../demo-company-security/README.md) offers the first two routes, and its [scenario list](../demo-company-security/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every employee, alert, case, incident, email, asset, finding, account, rule, report and record of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor or standard named as a product in this pack is real.
