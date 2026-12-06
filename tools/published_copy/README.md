# The published copy of the simulated companies

The simulated companies are written and tested here, in the `demo-*` folders, next to the agent packs built on them. People who want a simulated company to test an agent on have no use for the packs, so the companies are also published on their own, in [katonic-simulated-companies](https://github.com/katonic-dev/katonic-simulated-companies). That repository is a copy. This folder writes it.

This repository stays the one source. Nothing is edited in the copy.

## What the copy holds

- Every `demo-*` folder as it is at `HEAD`, with every file, so a patch made against the copy applies here.
- Links in its pages that pointed at a pack, or at another folder of this repository, turned into links to this repository. Links between companies stay as they are.
- In each company, a `conftest.py` beside `pytest.ini` that leaves out the tests which check the agent packs. Those tests run here.
- A front page, a guide for contributors, the security page, the notice, the licence and one workflow that runs each company's tests and starts all the companies together. Their text is in [`front/`](front). The counts and the table of companies are filled in when the copy is written.
- `start_all.py`, which starts every company on its own port and on the date its tests use, and `companies.json`, the list it reads: each company's folder, name, port, date and settings. With `--check` it starts them, waits until each one answers and stops them.
- An `examples` folder, with one example that marks a run with no model, and a moving picture of one run of it, which the front page shows. Its files are in [`front/examples/`](front/examples).
- `glama.json`, which names the maintainers to the Glama directory of MCP servers.
- Three forms for an issue (a problem, an idea, a question) and a note that sends a pull request to this repository. Their text is in [`front/issue_forms/`](front/issue_forms) and [`front/pull_request_template.md`](front/pull_request_template.md).
- `COPIED-FROM`, which names this repository and the commit.

## Write the copy

```
pip install -r demo-bank/requirements.txt
python tools/published_copy/write_copy.py <folder>
```

The folder must be outside this repository. If it holds an earlier copy, that copy is replaced, and a `.git` folder in it is kept, so the folder can be a clone of the copy's repository. A folder that holds anything else is refused. The script builds each company once to count what it serves, and stops if an operation does not say what it does to the data.

To publish, write the copy into a clone of the copy's repository and commit what changed there.

## A new company

Add its line to [`front/companies.json`](front/companies.json): its name and what it plays. The script stops and says so when a `demo-*` folder has no line. Then draw the picture of the example again, because its last card says how many companies there are.

## The picture of the example

[`front/examples/mark_a_run.svg`](front/examples/mark_a_run.svg) is a moving picture of one run of the example, and the front page of the copy shows it. Its lines are the lines that run printed. Its pace is reading speed, which is slower than they came.

Draw it again when the example prints something else, or when the number of companies changes:

```
pip install -r demo-bank/requirements-dev.txt
python tools/published_copy/write_copy.py <folder>
python tools/published_copy/draw_a_run.py <folder>
```

The script runs the example from the written copy and writes the picture into `front/examples/`. Write the copy again to carry it there.

`python tools/published_copy/draw_a_run.py --check <folder>` runs the example from a written copy and says so if the picture in that copy shows other lines than the run printed, or another number of companies. The port and the time of the change differ from run to run, so they are not compared.

## Which tests travel

`needs_packs.py` reads the source of a company's `tests` and `tools` folders and runs nothing. A test stays here when it, or anything it uses, builds a path that climbs above the company's folder: a constant, a helper, a fixture, a decorator, or a name imported from another file of the tests folder or from a script of the tools folder. A file that reads such a path while it is imported, or imports a module that is not in the company's folder, is left out whole.

```
python tools/published_copy/needs_packs.py demo-bank
```

prints what it finds for one company and changes nothing.

The workflow [`published-copy.yml`](../../.github/workflows/published-copy.yml) writes the copy for each pull request that touches a company or this folder, runs each company's tests from the copy, starts all the companies from the copy with `python start_all.py --check`, runs the example from the copy, and checks that the picture shows what the example printed. A test that reads a pack in a way the script does not see fails there, before anything is published.
