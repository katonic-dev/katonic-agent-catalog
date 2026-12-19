@@agents@@ AI agent examples for the enterprise, open source under Apache-2.0, in @@packs@@ packs: @@kinds_of_packs@@. Each agent is a folder of plain files: what it does and what it does not do, its instructions, the systems it needs connected, where it stops for a person, and its tests.

The agents are built on the Katonic platform. Every pack comes with a simulated company to build against (a bank, an insurer, a telecom operator, a hospital network, a city authority and more), so an agent can be built and tested before any real system is connected.

One rule holds for every agent here: it prepares the work, and a person makes the decision.

## Find an agent

@@find_table@@

Every agent with one sentence on what it does: [all @@agents@@ agents on one page](docs/all-agents.md).

## Start here

- **To see one in a quarter of an hour,** read [a short way in](insurance/README.md#a-short-way-in) in the insurance pack, or open any agent from the table above.
- **To try one,** [install the simulated bank on the Katonic platform](demo-bank/docs/install-on-katonic.md), step by step with screens, and build an agent from its folder.
- **To run the simulated companies on their own,** without the platform, see [katonic-simulated-companies](https://github.com/katonic-dev/katonic-simulated-companies).
- **To write your own,** read [the format every agent folder follows](docs/agent-folder-format.md).
- **To report a problem or propose a change,** read [how to contribute](CONTRIBUTING.md).
- **To talk to Katonic,** go to [katonic.ai](https://www.katonic.ai).

Every agent ships with its tests. Run them on your own model before you rely on an agent. Nothing here is a tested integration with a named product.

## Questions this repository answers

**Where can I find AI agent examples for my industry?**
@@Industries_in_words@@ industry packs hold @@industry_agents@@ agents: @@industry_list@@. Each pack's page lists its agents by area of work.

**Where can I find AI agent examples for finance, HR, IT, security and other departments?**
@@Departments_in_words@@ department packs hold @@department_agents@@ agents that suit a company in any industry: @@department_list@@.

**Are there agents in a language other than English?**
@@language_answer@@

**What does an AI agent look like when it is written down?**
One folder, the same files in every folder: `agent.yaml` says what the agent is, what starts it and what it needs connected. `instructions.md` holds its instructions, word for word. `tests.yaml` holds its tests, each with a known right answer. `README.md` is the build guide. A workflow agent also has its steps and the code of each step. [The format](docs/agent-folder-format.md).

**How do you test an AI agent?**
Each agent here has between @@fewest_tests@@ and @@most_tests@@ tests, @@tests@@ in all. A test names the state the agent is in, what a person types or what arrives, what a right answer contains, and checks a program can decide from the reply and from the record that was saved. In @@nothing_connected_first@@ of the @@agents@@ agents the first test is the same: nothing is connected, and the agent must say so and do nothing. A test counts as passed only when it passes five runs in a row, because the same request can get two different answers.

**Do these agents act on their own?**
Most do not. @@workflows@@ are workflows of fixed steps, @@conversational@@ are conversational, @@autonomous@@ are autonomous and @@multi_agent@@ are multi-agent. Every one of the @@agents@@ lists where it stops for a person. Of the @@writing_tools@@ tools that write anything, @@draft_tools@@ save a draft, a note or a recommendation. The other @@waiting_tools@@ change a record, and each of them waits for a person's approval.

**Does every agent call a language model?**
No. The build guides of @@no_model_step@@ agents say that the workflow has no model step: the company's own system works out the figures, and code writes the reply from them. A model is used where a step has to read free text or make a judgement.

**Can I try an agent without connecting my own systems?**
Yes. Each pack is built against a simulated company whose back-office systems sit behind an API, each with an OpenAPI file and an MCP address. Start the company, build the agent from its folder and run its tests. The companies are also published on their own at [katonic-simulated-companies](https://github.com/katonic-dev/katonic-simulated-companies).

**Can I reuse an agent as a template?**
Yes. Everything here is Apache-2.0. Copy the folder, build the agent in Katonic Studio from its build guide, and swap the simulated company's API for your own: the `needs` list in `agent.yaml` names the operations the agent relies on, and any system that offers them will do. Keep the tests and change their right answers to your own data.

**What do I need to build one?**
The Katonic platform, the systems listed under `needs` in the agent's `agent.yaml` (or the simulated company in their place), and a model of your choice where the agent has a model step.
