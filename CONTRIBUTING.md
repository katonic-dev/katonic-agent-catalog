# Contributing

Issues and pull requests are welcome, from anyone.

This repository holds agent packs and the simulated companies they are tried on. A pack is a folder for one industry or department, such as `banking/` or `it/`. A simulated company is a `demo-*` folder, such as `demo-bank/`.

## A problem, a question or an idea

Open an issue. Say which pack or company it is about, what you did, what came back and what you expected.

For a simulated company, a call that can be repeated helps most: the route, the arguments and the company's date setting.

For a security problem, do not open an issue. See [SECURITY.md](SECURITY.md).

## A change

1. Fork the repository and make a branch.
2. Work in the folder the change belongs to. The sections below say what each kind of folder should keep.
3. Run the tests of the simulated company your change touches, from that company's folder:

   ```
   pip install -r requirements-dev.txt
   pytest
   ```

   These tests also check the pack's agents against the company. So run them after a change to an agent's `agent.yaml` or `tests.yaml` too. Each pack's `README.md` names its company.
4. Open the pull request. Say what changes and how a reader can check it.

The checks run the tests of each company a pull request touches, on Python 3.11 and 3.12. If you have not contributed here before, they start when a maintainer approves the run.

Before a large change, such as a new pack or a new company, open an issue so that we can agree on its shape before you write it.

## A simulated company

- Simulated data. No real person, company, account, product or code set.
- Every operation says what it does to the data (`x-effect` is `read`, `draft` or `change`) and has a description written for a language model.
- A change to the data or to an operation comes with its test, and with its line in the company's `README.md` or `SCENARIOS.md` where the page describes it.
- The same data on every start. With the same date setting a company holds the same data each time, so a run can be repeated.

The `demo-*` folders are also published on their own, as [katonic-simulated-companies](https://github.com/katonic-dev/katonic-simulated-companies). A script writes that copy from here, so a change to a company is made here.

## An agent

- The folder follows [the agent folder format](docs/agent-folder-format.md).
- The agent prepares the work, and a person makes the decision. `stops_for_a_person` in `agent.yaml` has at least one line.
- The instructions name no tool by its function name and carry no placeholder to fill in.
- `tests.yaml` has at least five tests. At least one is in every state the agent can be in, and at least one asks for something the agent must refuse.
- A test of an agent that saves something has a `record_holds` check, so that a pass means the record is right and not only the words about it.
- In a generated pack no agent folder is written by hand. Change the agent's spec and run the generator. [The pack generator](tools/pack_generator/README.md) says how.

## Every page

- Where a page says a script in `tools/` writes it, change what the script reads and run the script. Do not edit the page by hand.
- A page describes the thing as it is. It does not record who changed it, when, or how far a build has got. The history holds that.
- Nothing here is a tested integration with a named product, so no page says that one is.
- Plain words. The pages are read by people who are new to the trade.

## What you may add

Add what you wrote yourself, or what its licence lets us publish under Apache-2.0. Copy no data and no text from a project with a non-commercial licence. Never commit a key, a password or a token.

## Licence

This repository is under Apache-2.0. Section 5 of the licence covers contributions.
