"""Write the published copy of the simulated companies into a folder.

The companies are written and tested in this repository, in the demo-* folders, next to the agent packs built on
them. The copy is those folders alone, with a page of its own, for people who want a simulated company to test an
agent on and have no use for the packs. This repository stays the one source: nothing is edited in the copy.

The copy is one folder, companies, and one workflow file. The repository that holds the copy may hold more than
the copy: a front page, other folders, other workflows. This script writes the companies folder and that one
workflow, and leaves everything else in the folder it is given as it is.

What the copy holds, in the companies folder:
  - every demo-* folder as it is at HEAD, with every file;
  - links in its pages that pointed at a pack, turned into links to this repository;
  - in each company, a conftest.py that leaves out the tests which check the agent packs (see needs_packs.py);
  - the page of the companies, a guide for contributors, the security page, the licence and the notice;
  - start_all.py, which starts all the companies together, and companies.json, the list it reads;
  - an examples folder, with one example that marks a run with no model and a moving picture of one run of it
    (see draw_a_run.py);
  - COPIED-FROM, which names this repository and the commit.
And outside that folder, .github/workflows/companies.yml, which runs each company's tests and starts all the
companies together.

Use:  python tools/published_copy/write_copy.py <folder>
The folder is made if it is not there. If its companies folder holds an earlier copy, that copy is replaced, and
so is the workflow. Nothing else in the folder is touched, so the folder can be a clone of the repository that
holds the copy. The packages of demo-bank/requirements.txt must be installed, because each company is built once
to count what it serves.
"""
from __future__ import annotations

import io
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from needs_packs import needs_packs  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FRONT = HERE / "front"
SOURCE = "https://github.com/katonic-dev/katonic-agent-catalog"
COPY = "katonic-dev/katonic-simulated-companies"  # the repository the copy is published to
MARK = "COPIED-FROM"
HOME = "companies"                            # the folder of the copy's repository that this script writes
WORKFLOW = ".github/workflows/companies.yml"  # and the one file it writes outside that folder

LINK = re.compile(r"\]\(((?:\.\./)+)([^)\s#]+)(#[^)\s]*)?\)")
DATE = re.compile(r'^TODAY\s*=\s*"(20\d\d-\d\d-\d\d)"', re.M)
SETTING = re.compile(r'"([A-Z][A-Z_]*_TODAY)"\s*:\s*TODAY\b')
KEY = re.compile(r'"([A-Z][A-Z_]*_API_KEY)"\s*:\s*KEY\b')
FIRST_PORT = 8101  # start_all.py gives the companies the ports from here on, in the order of their folders

COUNT = r'''
import contextlib, io, json, sys
sys.path.insert(0, ".")
found = {"systems": 0, "read": 0, "draft": 0, "change": 0, "unmarked": 0}
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    import main
    for route in main.app.routes:
        sub = getattr(route, "app", None)
        if sub is None or not hasattr(sub, "openapi") or not getattr(route, "path", ""):
            continue
        operations = [op for item in sub.openapi().get("paths", {}).values() for op in item.values()
                      if isinstance(op, dict) and "operationId" in op]
        if operations:
            found["systems"] += 1
        for op in operations:
            found[op.get("x-effect") if op.get("x-effect") in ("read", "draft", "change") else "unmarked"] += 1
print(json.dumps(found))
'''

CONFTEST = '''"""Written by tools/published_copy/write_copy.py of katonic-agent-catalog. Do not edit it here.

Some of this company's tests check the agent packs of the catalogue against it. The packs are not in this
repository, so those tests are left out here. They run in the catalogue: {source}
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent

# Files in which every test checks the packs, or which read a pack while they are imported.
collect_ignore = {ignore}

# Tests that check the packs, in files whose other tests do not.
NEEDS_THE_PACKS = {tests}


def pytest_collection_modifyitems(config, items):
    left = []
    for item in items:
        try:
            file = Path(str(item.path)).resolve().relative_to(HERE).as_posix()
        except ValueError:
            continue  # a test of another folder
        name = getattr(item, "originalname", None) or item.name.split("[")[0]
        if name in NEEDS_THE_PACKS.get(file, ()):
            left.append(item)
    if left:
        config.hook.pytest_deselected(items=left)
        items[:] = [item for item in items if item not in left]
'''


def git(*args: str, binary: bool = False):
    out = subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", *args], cwd=REPO,
                         capture_output=True, check=True).stdout
    return out if binary else out.decode("utf-8").strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text.replace("\r\n", "\n"))


def front(name: str) -> str:
    return (FRONT / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def clear(target: Path) -> Path:
    """Make room for a new copy, and give the folder it is written into.

    Only an earlier copy is removed: the companies folder and the one workflow. Everything else in the target is
    left as it is. A companies folder or a workflow that is not of an earlier copy is refused.
    """
    target = target.resolve()
    if target == REPO or REPO in target.parents or target in REPO.parents:
        raise SystemExit("STOP: the folder must be outside this repository")
    home, workflow = target / HOME, target / WORKFLOW
    if home.is_symlink() or home.is_file():
        raise SystemExit(f"STOP: {home} is not a folder; nothing was touched")
    if not (home / MARK).is_file():
        if home.is_dir() and any(home.iterdir()):
            raise SystemExit(f"STOP: {home} holds files and no earlier copy (no {MARK} file); nothing was touched")
        if workflow.exists():
            raise SystemExit(f"STOP: {workflow} is there and {home} holds no earlier copy, so the workflow is not "
                             f"this script's; nothing was touched")
    if home.is_dir():
        shutil.rmtree(home)
    if workflow.is_file():
        workflow.unlink()
    home.mkdir(parents=True)
    return home


def point_links_at_the_source(target: Path, companies: list[str]) -> int:
    """A link from a company's page to a pack would lead nowhere in the copy; point it at this repository.

    A link is read from where its page stands. A section or a template below the top of a company's folder is
    written for the page it becomes, at the top of the folder, so a link that leads nowhere from where the file
    stands is read from there. The page and its sections then get the same new link, and a page still equals the
    sections it is joined from.
    """
    changed = 0
    for company in companies:
        for page in sorted((target / company).rglob("*.md")):
            text = page.read_text(encoding="utf-8")
            stands = page.parent.relative_to(target).as_posix()

            def swap(match: re.Match) -> str:
                nonlocal changed
                link, anchor = match.group(1) + match.group(2), match.group(3) or ""
                for start in (stands, company):
                    found = posixpath.normpath(posixpath.join(start, link))
                    if found.startswith("..") or not (REPO / found).exists():
                        continue
                    if found.split("/")[0] in companies:
                        return match.group(0)  # the copy holds it
                    changed += 1
                    kind = "tree" if (REPO / found).is_dir() else "blob"
                    return f"]({SOURCE}/{kind}/main/{found}{anchor})"
                return match.group(0)  # not a path of this repository

            new = LINK.sub(swap, text)
            if new != text:
                write(page, new)
    return changed


def count(folder: Path) -> dict:
    done = subprocess.run([sys.executable, "-c", COUNT], cwd=folder, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"STOP: {folder.name} could not be built to count what it serves. Install "
                         f"demo-bank/requirements.txt first.\n{done.stderr[-800:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def date_of(folder: Path) -> tuple[str, str, str]:
    """The setting that holds the company's date, the date its tests start it with, and the setting of its key."""
    shared = (folder / "tests" / "conftest.py").read_text(encoding="utf-8-sig")
    setting, date, key = SETTING.search(shared), DATE.search(shared), KEY.search(shared)
    if not setting or not date or not key:
        raise SystemExit(f"STOP: {folder.name}/tests/conftest.py does not say which date and key setting the tests use")
    return setting.group(1), date.group(1), key.group(1)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    target = Path(sys.argv[1]).resolve()
    companies = sorted(line for line in git("ls-tree", "-d", "--name-only", "HEAD").splitlines() if line.startswith("demo-"))
    named = json.loads(front("companies.json"))
    missing = [c for c in companies if c not in named]
    if missing:
        raise SystemExit(f"STOP: add a line for {', '.join(missing)} to tools/published_copy/front/companies.json")

    home = clear(target)
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "HEAD", "--", *companies, binary=True))) as tar:
        tar.extractall(home, filter="data")
    links = point_links_at_the_source(home, companies)

    listed = []
    rows, total, carried, left = [], {"systems": 0, "read": 0, "draft": 0, "change": 0, "unmarked": 0}, 0, 0
    for company in companies:
        folder = home / company
        if (folder / "conftest.py").exists():
            raise SystemExit(f"STOP: {company}/conftest.py exists; the copy writes its own there")
        tests = needs_packs(folder)
        carried += tests["carried"]
        left += tests["left"]
        write(folder / "conftest.py", CONFTEST.format(
            source=SOURCE, ignore=json.dumps(sorted(tests["leave_out"]), indent=4),
            tests=json.dumps(tests["tests"], indent=4, sort_keys=True)))
        served = count(folder)
        if served["unmarked"]:
            raise SystemExit(f"STOP: {company} serves {served['unmarked']} operations that do not say what they do to the data")
        for key in total:
            total[key] += served[key]
        setting, date, key = date_of(folder)
        port = FIRST_PORT + len(listed)
        listed.append({"folder": company, "name": named[company]["name"], "plays": named[company]["plays"], "port": port,
                       "date_setting": setting, "date": date, "key_setting": key})
        operations = served["read"] + served["draft"] + served["change"]
        rows.append(f"| [{named[company]['name']}]({company}/README.md) | {named[company]['plays']} | {served['systems']} "
                    f"| {operations:,} | `{setting}={date}` | {port} |")
        print(f"{company:20} {served['systems']:3} systems {operations:5} operations   "
              f"{tests['carried']:4} tests carried {tests['left']:4} left in the catalogue")

    operations = total["read"] + total["draft"] + total["change"]
    names = [named[c]["name"] for c in companies]
    facts = {
        "{count}": str(len(companies)),
        "{table}": "\n".join(rows),
        "{systems}": f"{total['systems']:,}", "{operations}": f"{operations:,}", "{reads}": f"{total['read']:,}",
        "{drafts}": f"{total['draft']:,}", "{changes}": f"{total['change']:,}", "{tests}": f"{carried:,}",
        "{names}": ", ".join(names[:-1]) + " and " + names[-1],
        "{matrix}": ", ".join(companies),
        "{source}": SOURCE, "{copy}": COPY, "{copy_name}": COPY.split("/")[1], "{home}": HOME, "{workflow}": WORKFLOW,
    }
    pages = {"README.md": f"{HOME}/README.md", "CONTRIBUTING.md": f"{HOME}/CONTRIBUTING.md",
             "SECURITY.md": f"{HOME}/SECURITY.md", "NOTICE": f"{HOME}/NOTICE", "companies.yml": WORKFLOW}
    for name, place in pages.items():
        text = front(name)
        for key, value in facts.items():
            text = text.replace(key, value)
        write(target / place, text)
    write(home / "start_all.py", front("start_all.py"))
    for example in sorted(p for p in (FRONT / "examples").iterdir() if p.is_file()):
        write(home / "examples" / example.name, front(f"examples/{example.name}"))
    write(home / "companies.json", json.dumps(listed, indent=2) + "\n")
    write(home / "LICENSE", (REPO / "LICENSE").read_text(encoding="utf-8"))  # with the line ends git holds, on any machine
    write(home / ".gitignore", (REPO / ".gitignore").read_text(encoding="utf-8"))
    write(home / MARK, f"{SOURCE}\n{git('rev-parse', 'HEAD')}\n")

    print(f"\n{len(companies)} companies, {total['systems']} systems, {operations:,} operations "
          f"({total['read']:,} read, {total['draft']:,} save a draft, {total['change']:,} change a record)")
    print(f"{carried:,} test functions carried, {left:,} left in the catalogue, {links} links pointed at the catalogue")
    print(f"written to {home}, and the workflow to {target / WORKFLOW}")
    if (target / MARK).is_file():
        print(f"\nnote: {target} also holds a copy in the old place, at its top. This script left it as it is: "
              f"tools/published_copy/README.md says how to remove it.")


if __name__ == "__main__":
    main()
