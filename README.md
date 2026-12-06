# Katonic Agent Catalog

Agents and applications you can build on the Katonic platform. Each one has its own folder: the instructions, what the agent needs connected, its tests and a build guide.

There are twelve industry packs (banking, retail and restaurants, insurance, telecom, utilities, government and public sector, healthcare, logistics and ports, manufacturing, oil, gas and energy, airlines and airports, and education) and eight department packs (finance, HR, procurement, sales, customer service, legal, IT and security) that suit a company in any industry, and the office pack of agents every team uses, whatever its department. Each comes with a simulated company to build against, so an agent can be built and tested before any real system is connected.

One rule holds for every agent here: it prepares the work, and a person makes the decision.

- **To see one in a quarter of an hour,** read [a short way in](insurance/README.md#a-short-way-in) in the insurance pack, or open any agent from a pack's table.
- **To try one,** [install the simulated bank on the Katonic platform](demo-bank/docs/install-on-katonic.md), step by step with screens, and build an agent from its folder.
- **To write your own,** read [the format every agent folder follows](docs/agent-folder-format.md).
- **To report a problem or propose a change,** read [how to contribute](CONTRIBUTING.md).
- **To talk to Katonic,** go to [katonic.ai](https://www.katonic.ai).

Every agent ships with its tests. Run them on your own model before you rely on an agent. Nothing here is a tested integration with a named product.

## What is in this repository

| Folder | What it holds |
|---|---|
| [`banking/`](banking/README.md) | The banking pack: 30 agents, and the desks people use them through |
| [`demo-bank/`](demo-bank/README.md) | Meridian Trust Bank, a simulated bank: nineteen back-office systems behind an API, each with an OpenAPI file and an MCP address, and a simulated regulator's publication feed. [How to install it on the Katonic platform](demo-bank/docs/install-on-katonic.md), step by step with screens |
| [`retail/`](retail/README.md) | The retail and restaurants pack: 36 agents, the desks people use them through, and a store website with a chat box for the crew |
| [`demo-retailer/`](demo-retailer/README.md) | Rowanmere Group, a simulated retailer and restaurant operator: its back-office systems behind an API, each with an OpenAPI file and an MCP address |
| [`insurance/`](insurance/README.md) | The insurance pack: 31 agents, and the desks people use them through |
| [`demo-insurer/`](demo-insurer/README.md) | Thornmere Mutual Insurance, a simulated insurer: nine back-office systems behind an API, each with an OpenAPI file and an MCP address |
| [`telecom/`](telecom/README.md) | The telecom pack: 32 agents for network operations, fraud and security, customer care, billing and revenue, orders and activation, business customers, service assurance and field, wholesale and regulatory work, and the seven desks people use them through |
| [`demo-operator/`](demo-operator/README.md) | Larkstone Telecom, a simulated operator: fourteen back-office systems behind an API, each with an OpenAPI file and an MCP address |
| [`utilities/`](utilities/README.md) | The utilities pack: 18 agents and three desks for an electricity, water and gas utility (outage and field, customer care, assets and compliance) |
| [`demo-utility/`](demo-utility/README.md) | Quillmoor Utilities, a simulated utility: its network model, outage, assets, meter and customer systems behind an API, each with an OpenAPI file and an MCP address |
| [`government/`](government/README.md) | The government and public sector pack: 30 agents and three desks for a city authority (permits and licensing, citizen services, grants and procurement) |
| [`demo-municipality/`](demo-municipality/README.md) | Port Ilvane Municipality, a simulated city authority: its register, licensing, cases, benefits, grants and procurement systems behind an API, each with an OpenAPI file and an MCP address |
| [`healthcare/`](healthcare/README.md) | The healthcare pack: 18 agents and three desks for a hospital and clinic network (patient access and flow, revenue cycle, quality and compliance) |
| [`demo-health/`](demo-health/README.md) | Halverne Health, a simulated hospital and clinic network: its register, access, inpatient, revenue and quality systems behind an API, each with an OpenAPI file and an MCP address |
| [`logistics/`](logistics/README.md) | The logistics and ports pack: 18 agents and three desks for a port and logistics operator (port and terminal, customs and trade, freight and fleet) |
| [`demo-port/`](demo-port/README.md) | Ilvane Ports and Logistics, a simulated port and logistics operator: its register, terminal, customs and freight systems behind an API, each with an OpenAPI file and an MCP address |
| [`manufacturing/`](manufacturing/README.md) | The manufacturing pack: 30 agents for a discrete manufacturer with two plants (planning and production, quality, engineering, maintenance, health and safety) |
| [`demo-manufacturer/`](demo-manufacturer/README.md) | Tessmoor Components, a simulated maker of pumps and valves: its ERP, QMS, CMMS, MES and EHS systems behind an API, each with an OpenAPI file and an MCP address |
| [`energy/`](energy/README.md) | The energy pack: 30 agents for an oil, gas and energy company (production and wells, operations, integrity, well and pipeline integrity, hydrocarbon accounting, HSE, fuel retail) |
| [`demo-energy/`](demo-energy/README.md) | Varrowby Energy, a simulated oil, gas and energy company: its operations, integrity, hydrocarbons, HSE and retail systems behind an API, each with an OpenAPI file and an MCP address |
| [`aviation/`](aviation/README.md) | The aviation pack: 30 agents for an airline and the airport that is its home base (operations, passengers, crew, engineering and safety, ground handling, cargo, airport property, catering) |
| [`demo-airline/`](demo-airline/README.md) | Wrenmoor Airways and Marlow Reach Airport, a simulated airline and its home base: its operations, passenger, crew, engineering and airport systems behind an API, each with an OpenAPI file and an MCP address |
| [`education/`](education/README.md) | The education pack: 30 agents for a university (admissions and awards, registry and academic, planning and resources, finance, student support) |
| [`demo-university/`](demo-university/README.md) | Corrowdale University, a simulated university: its student records, admissions, timetabling, finance and student support systems behind an API, each with an OpenAPI file and an MCP address |
| [`finance/`](finance/README.md) | The finance department pack: 18 agents and three desks (payables, close and controls, receivables and planning) |
| [`hr/`](hr/README.md) | The HR department pack: 18 agents and three desks (hiring and onboarding, pay and time, employee relations) |
| [`procurement/`](procurement/README.md) | The procurement department pack: 18 agents and three desks (requisitions and sourcing, suppliers, contracts) |
| [`sales/`](sales/README.md) | The sales department pack: 18 agents and three desks (leads and accounts, deals and quotes, pipeline with forecast and renewals) |
| [`customer-service/`](customer-service/README.md) | The customer service department pack: 18 agents and three desks (contacts, resolutions, quality and knowledge) |
| [`legal/`](legal/README.md) | The legal department pack: 18 agents and three desks (contracts, matters, the legal front door) |
| [`office/`](office/README.md) | The office pack: three agents every team uses, whatever its department (meeting notes and actions, a second reading of a document, a report checked against its attachments) |
| [`it/`](it/README.md) | The IT department pack: 37 agents for a company's IT department (service desk, identity and access, incidents and problems, changes, assets and licences, devices, infrastructure, cloud, knowledge) |
| [`demo-company-it/`](demo-company-it/README.md) | The IT systems of Tarnwell Group, simulated: service desk, identity, assets, operations and cloud behind an API, each with an OpenAPI file and an MCP address |
| [`security/`](security/README.md) | The security department pack: 35 agents for a company's security department (alert triage and investigation, security incident records, reported email, vulnerabilities and exposure, identity security, detection and threat intelligence, data loss, security assurance, awareness, reporting and policy) |
| [`demo-company-security/`](demo-company-security/README.md) | The security systems of Tarnwell Group, simulated: security monitoring, the security incident register, mail protection, exposure management, access security and security assurance behind an API, each with an OpenAPI file and an MCP address |
| [`demo-company/`](demo-company/README.md) | Tarnwell Group, a simulated company: its register, payables, ledger, receivables, people, payroll, procurement and department systems behind an API, each with an OpenAPI file and an MCP address, shared by the finance, HR, procurement, sales, customer service, legal and office packs |
| [`docs/`](docs/agent-folder-format.md) | The format every agent folder follows |
| [`tools/pack_generator/`](tools/pack_generator/README.md) | The generator of a department pack: an agent is written from one spec file and proved on its simulated company, and a new pack is started from one start file |

## How the pieces fit

- **An agent** is built in Katonic Studio from its folder here. The folder says which kind of agent it is, what starts it, what it reads, and where it stops for a person.
- **A desk** is an application: a queue of cases, the agent's findings and draft beside each one, approve or send back, and a register of who decided what. The desk engine is a separate project, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk). Each desk in this repository is a settings folder for it.
- **The simulated bank** stands in for a bank's own systems, so that an agent which reads a payment queue or a screening alert has something to read. You run your own copy next to your platform. When you move to real systems, you swap the bank's API for your own.
- **The simulated retailer** does the same for a retailer and a restaurant operator: an agent which reads a month of food safety records, a supplier's invoice or the guests' comments has something to read.
- **The simulated insurer** does the same for an insurer: an agent which reads a loss report, a policy wording or a provider's invoice has something to read.

## Types and forms

Every agent is sorted the same way, by what starts it and who decides the next step.

| Type | Forms |
|---|---|
| Conversational | Answering agent, acting agent |
| Workflow | Scheduled agent, event-triggered agent, API agent |
| Autonomous | Autonomous agent |
| Multi-agent | Agent pipeline, manager agent, agent team, guardian agent |

The white paper [Types of AI agents](https://www.katonic.ai/resources/white-papers/types-of-ai-agents) explains each form.

## Simulated data

Meridian Trust Bank does not exist. Every customer, account, payment, alert, loan and policy in this repository is simulated, and is labelled as simulated where it appears. Country codes in account numbers and bank identifiers are codes no real country uses.

Rowanmere Group does not exist either. Every store, restaurant, supplier, colleague, guest comment, invoice, reading and policy of it in this repository is simulated, and is labelled as simulated where it appears. It is set in the same simulated country as the bank.

Thornmere Mutual Insurance does not exist either. Every policy, policyholder, member, claim, broker, provider, invoice and policy wording of it in this repository is simulated, and is labelled as simulated where it appears. It is set in the simulated country Meridia.

Quillmoor Utilities does not exist either. Every customer, premises, network device, outage, meter, bill and work order of it in this repository is simulated, and is labelled as simulated where it appears. It is set in the simulated country Meridia.

Port Ilvane Municipality does not exist either. Every resident, business, premises, application, licence, inspection, request, tender, grant and record of it in this repository is simulated, and is labelled as simulated where it appears. It is set in the simulated country Meridia.

Halverne Health does not exist either. Every patient, practitioner, referral, admission, claim, bill, incident and record of it in this repository is simulated, and is labelled as simulated where it appears. No code set, drug or device named in it is real, and nothing in it is clinical advice. It is set in the simulated country Meridia.

Ilvane Ports and Logistics does not exist either. Every party, vessel, container, declaration, shipment, invoice, driver and record of it in this repository is simulated, and is labelled as simulated where it appears. No port, shipping line, carrier, tariff or code set named in it is real. It is set in the simulated country Meridia.

Tarnwell Group does not exist either. Every entity, employee, candidate, vendor, customer, invoice, journal and record of it in this repository is simulated, and is labelled as simulated where it appears. No bank, tax authority or employment law named in it is real. It is set in the simulated country Meridia.

## Licence

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
