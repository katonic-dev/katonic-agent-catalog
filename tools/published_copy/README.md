# The published copy of the simulated companies

The simulated companies are written and tested here, in the `demo-*` folders, next to the agent packs built on them. People who want a simulated company to test an agent on have no use for the packs, so the companies are also published on their own, in the `companies` folder of [katonic-simulated-companies](https://github.com/katonic-dev/katonic-simulated-companies). That folder is a copy. This folder writes it.

This repository stays the one source. Nothing is edited in the copy.

## The repository that holds the copy

The copy is one folder, `companies`, and one workflow file, `.github/workflows/companies.yml`. The repository that holds the copy may hold more than the copy: a front page, other folders, other workflows. The scripts here write the folder and the workflow, and leave everything else in that repository as it is. `send_copy.py` stops if the commit it builds would change any other file.

So the front page of that repository, its licence, its forms for an issue, its note for a pull request and `glama.json`, which names the maintainers to the Glama directory of MCP servers, are written there by hand. They are not in this folder.

## What the copy holds

In the `companies` folder:

- Every `demo-*` folder as it is at `HEAD`, with every file. The folders and the files have the same names there as here.
- Links in its pages that pointed at a pack, or at another folder of this repository, turned into links to this repository. Links between companies stay as they are.
- In each company, a `conftest.py` beside `pytest.ini` that leaves out the tests which check the agent packs. Those tests run here.
- The page of the companies, a guide for contributors, the security page, the notice and the licence. Their text is in [`front/`](front). The counts and the table of companies are filled in when the copy is written.
- `start_all.py`, which starts every company on its own port and on the date its tests use, and `companies.json`, the list it reads: each company's folder, name, port, date and settings. With `--check` it starts them, waits until each one answers and stops them.
- An `examples` folder, with one example that marks a run with no model, and a moving picture of one run of it, which the page of the companies shows. Its files are in [`front/examples/`](front/examples).
- `COPIED-FROM`, which names this repository and the commit.

Outside that folder, one workflow, `.github/workflows/companies.yml`. It runs each company's tests, starts all the companies together and runs the example, when the folder or the workflow changes. Its text is in [`front/companies.yml`](front/companies.yml).

## Write the copy

```
pip install -r demo-bank/requirements.txt
python tools/published_copy/write_copy.py <folder>
```

The folder must be outside this repository. The script writes `companies` and the workflow into it and touches nothing else, so the folder can be a clone of the repository that holds the copy. If `companies` holds an earlier copy, that copy is replaced. A `companies` folder that holds anything else is refused, and so is a workflow of that name where there is no earlier copy. The script builds each company once to count what it serves, and stops if an operation does not say what it does to the data.

The copy reaches its repository as a pull request, which the workflow sends: see [the pull request in the copy's repository](#the-pull-request-in-the-copys-repository).

## The pull request in the copy's repository

A copy that passed its tests is sent to the copy's repository as a pull request. A person reads it there and merges it. Nothing is merged by itself, and nothing is pushed to the main branch of that repository.

The workflow sends the copy on each push to `main` here that changes a company or this folder, once every other job of the run has passed. `send_copy.py` sets the written copy on the main branch of the copy's repository as one commit, pushes that commit to the branch `copy-from-the-catalogue` there, and opens a pull request from the branch. The commit replaces the `companies` folder and the workflow, and nothing else. The words of the pull request give the counts, and each company, before and after.

There is one pull request at a time. If it is still open when the next copy is sent, the branch is written again and the same pull request shows the later copy, with a new title and new words. Nothing is sent when the main branch there already holds the copy, or holds the copy of a later commit.

On a pull request here, and on any branch but `main`, nothing is sent. The job `the pull request for the copy` shows, on the page of the run, the pull request it would send. On a laptop this prints the same and sends nothing:

```
python tools/published_copy/send_copy.py <folder of a written copy>
```

To send the copy of `main` as it is now, start the workflow by hand: `gh workflow run published-copy.yml --ref main`.

### The token

The workflow pushes to another repository, so it needs a token for it. It reads the secret `SIMULATED_COMPANIES_TOKEN` of the environment `published-copy`. That environment allows the branch `main` and no other, so a workflow on another branch cannot read the token. While no token is saved, nothing is sent: on `main` the job shows the pull request it would send, as it does on a pull request here, and puts a warning on the page of the run that names the missing secret. The job does not fail for that.

The token is a fine-grained personal access token. Its resource owner is `katonic-dev`, it has access to the repository `katonic-simulated-companies` alone, and it has three repository permissions, each read and write: Contents, Pull requests and Workflows. It needs Workflows because the copy carries its own workflow file. [This link](https://github.com/settings/personal-access-tokens/new?name=simulated-companies-copy&description=Sends+the+copy+of+the+simulated+companies+as+a+pull+request&target_name=katonic-dev&expires_in=366&contents=write&pull_requests=write&workflows=write) opens the form with the owner, the permissions and a life of 366 days filled in. The repository is chosen by hand in the form. The pull request is opened in the name of the person the token belongs to.

When the token ends, the job fails and says the token was refused. Make a new one and save it under the same name:

```
gh secret set SIMULATED_COMPANIES_TOKEN --env published-copy --repo katonic-dev/katonic-agent-catalog
```

### By hand

`python tools/published_copy/send_copy.py --send <folder of a written copy>` does on a laptop what the workflow does, with the token in the setting `COPY_TOKEN`. Or write the copy into a clone of the copy's repository on a branch, commit what changed and open the pull request there.

## A copy in the old place

An earlier form of the copy filled its whole repository. The companies, `start_all.py`, `companies.json`, the example and `COPIED-FROM` stood at its top, and the script emptied the repository before it wrote.

The scripts here leave that copy as it is. They write `companies` beside it, so nothing in that repository breaks, and the pull request says that the companies are there twice.

Once that pull request is merged, remove the old copy by hand, in a pull request of its own in that repository:

```
git rm -r -q demo-* examples/README.md examples/mark_a_run.py examples/mark_a_run.svg start_all.py companies.json COPIED-FROM .github/workflows/tests.yml
```

The old script also wrote `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `NOTICE`, `LICENSE`, `.gitignore`, `glama.json`, the forms in `.github/ISSUE_TEMPLATE` and `.github/pull_request_template.md` at the top. No script writes those now. They stay where they are and belong to that repository from then on, so change by hand what they say about a repository that is a copy.

## A new company

Add its line to [`front/companies.json`](front/companies.json): its name and what it plays. The script stops and says so when a `demo-*` folder has no line. Then draw the picture of the example again, because its last card says how many companies there are.

## The picture of the example

[`front/examples/mark_a_run.svg`](front/examples/mark_a_run.svg) is a moving picture of one run of the example, and the page of the companies shows it. Its lines are the lines that run printed. Its pace is reading speed, which is slower than they came.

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

The workflow [`published-copy.yml`](../../.github/workflows/published-copy.yml) writes the copy for each pull request that touches a company or this folder, runs each company's tests from the copy, starts all the companies from the copy with `python start_all.py --check`, runs the example from the copy, and checks that the picture shows what the example printed. A test that reads a pack in a way the script does not see fails there, before anything is published. On `main`, when all of that has passed, the workflow sends the copy to its repository as a pull request.
