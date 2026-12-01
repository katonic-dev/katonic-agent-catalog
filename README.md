# Katonic Agent Catalog

Agents and applications you can build on the Katonic platform. Each one has its own folder: the instructions, what the agent needs connected, its tests and a build guide.

There are eight industry packs (banking, retail and restaurants, insurance, telecom, utilities, government and public sector, healthcare, and logistics and ports) and four department packs (finance, HR, procurement and sales) that suit a company in any industry. Each comes with an invented company to build against. The telecom pack is being built: its design is written, and its first four groups, twenty agents for network operations, fraud and security, customer care with billing, and orders and activation, are written and not yet built on a cluster. The utilities pack is a starter pack of twelve agents and three desks; its design is written, the invented utility's systems are built, and all twelve agents and three desks are written and not yet built on a cluster. The healthcare pack is a starter pack of twelve agents and three desks for a hospital and clinic network; its design is written, the invented organisation's systems are built, and all twelve agents and three desks are written and not yet built on a cluster. The government and public sector pack is a starter pack of twelve agents and three desks for a city authority; its design is written, the invented authority's systems are built, and all twelve agents and three desks are written and not yet built on a cluster. The logistics and ports pack is a starter pack of twelve agents and three desks for a port and logistics operator; its design is written, the invented operator's systems are built, and all twelve agents and three desks are written and not yet built on a cluster. The finance and HR department packs are twelve agents and three desks each, against one invented company; all twenty-four agents and six desks are written; none is built on a cluster yet.

In the three packs that are built, 97 agents are written and 77 of them have been built and tested on a development cluster. One rule holds for every agent here: it prepares the work, and a person makes the decision.

- **To see one in a quarter of an hour,** read [a short way in](insurance/README.md#a-short-way-in) in the insurance pack, or open any agent from a pack's table.
- **To try one,** [install the invented bank on the Katonic platform](demo-bank/docs/install-on-katonic.md), step by step with screens, and build an agent from its folder.
- **To talk to Katonic,** go to [katonic.ai](https://www.katonic.ai).

**Status: work in progress.** The tables inside each pack say what is built and what is planned. Nothing here is a tested integration with a named product.

## What is in this repository

| Folder | What it holds |
|---|---|
| [`banking/`](banking/README.md) | The banking pack: 30 agents, and the desks people use them through |
| [`demo-bank/`](demo-bank/README.md) | Meridian Trust Bank, an invented bank: nineteen back-office systems behind an API, each with an OpenAPI file and an MCP address, and an invented regulator's publication feed. [How to install it on the Katonic platform](demo-bank/docs/install-on-katonic.md), step by step with screens |
| [`retail/`](retail/README.md) | The retail and restaurants pack: 36 agents, the desks people use them through, and a store website with a chat box for the crew |
| [`demo-retailer/`](demo-retailer/README.md) | Rowanmere Group, an invented retailer and restaurant operator: its back-office systems behind an API, each with an OpenAPI file and an MCP address |
| [`insurance/`](insurance/README.md) | The insurance pack: 31 agents, and the desks people use them through |
| [`demo-insurer/`](demo-insurer/README.md) | Thornmere Mutual Insurance, an invented insurer: nine back-office systems behind an API, each with an OpenAPI file and an MCP address |
| [`telecom/`](telecom/README.md) | The telecom pack: 32 agents and eight desks, specified against Larkstone Telecom, an invented operator. The design, the build plan and the review of open source that came first. The twenty agents of the first four groups (network operations, fraud and security, customer care with billing, orders and activation) are written; none is built on a cluster yet |
| [`demo-operator/`](demo-operator/README.md) | Larkstone Telecom, an invented operator: the first ten of its fourteen systems behind an API, each with an OpenAPI file and an MCP address |
| [`utilities/`](utilities/README.md) | The utilities starter pack: 12 agents and three desks for an electricity, water and gas utility, specified against Quillmoor Utilities, an invented utility. The design, the build plan and the review of open source that came first. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`demo-utility/`](demo-utility/README.md) | Quillmoor Utilities, an invented utility: its network model, outage, assets, meter and customer systems behind an API, each with an OpenAPI file and an MCP address |
| [`government/`](government/README.md) | The government and public sector starter pack: 12 agents and three desks for a city authority (permits and licensing, citizen services, grants and procurement), specified against Port Ilvane Municipality, an invented authority. The design, the build plan and the review of open source that came first. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`demo-municipality/`](demo-municipality/README.md) | Port Ilvane Municipality, an invented city authority: its register, licensing, cases, benefits, grants and procurement systems behind an API, each with an OpenAPI file and an MCP address |
| [`healthcare/`](healthcare/README.md) | The healthcare starter pack: 12 agents and three desks for a hospital and clinic network (patient access and flow, revenue cycle, quality and compliance), specified against Halverne Health, an invented organisation. The design, the build plan and the review of open source that came first. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`demo-health/`](demo-health/README.md) | Halverne Health, an invented hospital and clinic network: its register, access, inpatient, revenue and quality systems behind an API, each with an OpenAPI file and an MCP address |
| [`logistics/`](logistics/README.md) | The logistics and ports starter pack: 12 agents and three desks for a port and logistics operator (port and terminal, customs and trade, freight and fleet), specified against Ilvane Ports and Logistics, an invented operator. The design, the build plan and the review of open source that came first. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`demo-port/`](demo-port/README.md) | Ilvane Ports and Logistics, an invented port and logistics operator: its register, terminal, customs and freight systems behind an API, each with an OpenAPI file and an MCP address |
| [`finance/`](finance/README.md) | The finance department pack: 12 agents and three desks (payables, close and controls, receivables and planning), specified against Tarnwell Group, an invented company. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`hr/`](hr/README.md) | The HR department pack: 12 agents and three desks (hiring and onboarding, pay and time, employee relations), against the same invented company. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`procurement/`](procurement/README.md) | The procurement department pack: 12 agents and three desks (requisitions and sourcing, suppliers, contracts), against the same invented company. The design is being written |
| [`sales/`](sales/README.md) | The sales department pack: 12 agents and three desks (leads and accounts, deals and quotes, pipeline with forecast and renewals), against the same invented company. All twelve agents and the three desks are written; none is built on a cluster yet |
| [`demo-company/`](demo-company/README.md) | Tarnwell Group, an invented company: its register, payables, ledger, receivables, people, payroll, procurement and sales systems behind an API, each with an OpenAPI file and an MCP address, shared by the finance, HR, procurement and sales packs |
| [`docs/`](docs/agent-folder-format.md) | The format every agent folder follows |

## How the pieces fit

- **An agent** is built in Katonic Studio from its folder here. The folder says which kind of agent it is, what starts it, what it reads, and where it stops for a person.
- **A desk** is an application: a queue of cases, the agent's findings and draft beside each one, approve or send back, and a register of who decided what. The desk engine is a separate project, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk). Each desk in this repository is a settings folder for it.
- **The invented bank** stands in for a bank's own systems, so that an agent which reads a payment queue or a screening alert has something to read. You run your own copy next to your platform. When you move to real systems, you swap the bank's API for your own.
- **The invented retailer** does the same for a retailer and a restaurant operator: an agent which reads a month of food safety records, a supplier's invoice or the guests' comments has something to read.
- **The invented insurer** does the same for an insurer: an agent which reads a loss report, a policy wording or a provider's invoice has something to read.

## Types and forms

Every agent is sorted the same way, by what starts it and who decides the next step.

| Type | Forms |
|---|---|
| Conversational | Answering agent, acting agent |
| Workflow | Scheduled agent, event-triggered agent, API agent |
| Autonomous | Autonomous agent |
| Multi-agent | Agent pipeline, manager agent, agent team, guardian agent |

The white paper [Types of AI agents](https://www.katonic.ai/resources/white-papers/types-of-ai-agents) explains each form.

## Invented data

Meridian Trust Bank does not exist. Every customer, account, payment, alert, loan and policy in this repository is invented, and is labelled as invented where it appears. Country codes in account numbers and bank identifiers are codes no real country uses.

Rowanmere Group does not exist either. Every store, restaurant, supplier, colleague, guest comment, invoice, reading and policy of it in this repository is invented, and is labelled as invented where it appears. It is set in the same invented country as the bank.

Thornmere Mutual Insurance does not exist either. Every policy, policyholder, member, claim, broker, provider, invoice and policy wording of it in this repository is invented, and is labelled as invented where it appears. It is set in the invented country Meridia.

Quillmoor Utilities does not exist either. Every customer, premises, network device, outage, meter, bill and work order of it in this repository is invented, and is labelled as invented where it appears. It is set in the invented country Meridia.

Port Ilvane Municipality does not exist either. Every resident, business, premises, application, licence, inspection, request, tender, grant and record of it in this repository is invented, and is labelled as invented where it appears. It is set in the invented country Meridia.

Halverne Health does not exist either. Every patient, practitioner, referral, admission, claim, bill, incident and record of it in this repository is invented, and is labelled as invented where it appears. No code set, drug or device named in it is real, and nothing in it is clinical advice. It is set in the invented country Meridia.

Ilvane Ports and Logistics does not exist either. Every party, vessel, container, declaration, shipment, invoice, driver and record of it in this repository is invented, and is labelled as invented where it appears. No port, shipping line, carrier, tariff or code set named in it is real. It is set in the invented country Meridia.

Tarnwell Group does not exist either. Every entity, employee, candidate, vendor, customer, invoice, journal and record of it in this repository is invented, and is labelled as invented where it appears. No bank, tax authority or employment law named in it is real. It is set in the invented country Meridia.

## Licence

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
