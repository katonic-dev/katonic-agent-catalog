# Contributing

The simulated companies are written in the [Katonic Agent Catalog]({source}), in its `demo-*` folders. This folder is a copy of those folders, written again from the catalogue when they change.

## A problem, a question or an idea

Open an issue in this repository. Say which company and which system, what you called, what came back and what you expected. A call that can be repeated helps most: the route, the arguments and the company's date setting.

For a security problem, do not open an issue. See [SECURITY.md](SECURITY.md).

## A change

Open a pull request in the catalogue, not here. A change made in this folder is overwritten by the next copy.

1. Fork and clone {source}.
2. Work in the company's folder, for example `demo-bank/`. The folders and the files have the same names there as here.
3. Run that company's tests from its folder: `pip install -r requirements-dev.txt`, then `pytest`. In the catalogue this also runs the tests that check the agent packs against the company.
4. Open the pull request. The catalogue runs the tests of each company a pull request touches, on Python 3.11 and 3.12.

## What a change should keep

- Simulated data. No real person, company, account, product or code set.
- Every operation says what it does to the data (`x-effect` is `read`, `draft` or `change`) and has a description written for a language model.
- A change to the data or to an operation comes with its test, and with its line in the company's `README.md` or `SCENARIOS.md` where the page describes it.
- Where a page says a script in `tools/` writes it, change what the script reads and run the script. Do not edit the page by hand.
- Plain words. The pages are read by people who are new to the company's trade.

## Licence

The companies are under Apache-2.0. Section 5 of the licence covers contributions.
