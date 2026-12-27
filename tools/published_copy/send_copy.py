"""Send the written copy to its repository as a pull request, or show the pull request that would be sent.

write_copy.py writes the published copy into a folder, and the workflow published-copy.yml tests it. This script
takes that folder, sets the copy on the main branch of the copy's repository as one commit, and offers the commit
there as a pull request. A person reads the pull request and merges it. Nothing is merged by this script, and
nothing is pushed to the main branch of the copy's repository.

The copy is the companies folder and one workflow file. The repository that holds it may hold more than the copy,
and the commit changes nothing else there: the script stops if it would.

There is one pull request, from the branch copy-from-the-catalogue. When a later copy is sent while it is open,
the branch is written again and the title and the words of the pull request follow. A second one is not opened.

Use:  python tools/published_copy/send_copy.py <folder of a written copy>
      Nothing is sent. It fetches the main branch of the copy's repository, sets the copy on it, and prints the
      commit, the files that change and the pull request it would send.

      python tools/published_copy/send_copy.py --send <folder of a written copy>
      It pushes the branch and opens the pull request, or brings the open one up to date. The token is read from
      the setting COPY_TOKEN. It needs leave to write the contents, the pull requests and the workflows of the
      copy's repository, and nothing more. With no token the script stops and sends nothing.

Nothing is sent, and the script says why, when:
  - the main branch of the copy's repository already holds this copy (the COPIED-FROM file alone does not count);
  - the main branch there, or the branch of the pull request, holds the copy of a later commit of this
    repository. That is read from this repository's history, so --send refuses a checkout without its history.
An earlier form of the copy stood at the top of its repository. Where the main branch there still holds that copy,
this script leaves it as it is, sets the copy on the companies folder beside it, and says so in the pull request.
tools/published_copy/README.md says how the old one is removed.

Git must be installed. No package is needed. The addresses are GitHub's, or the ones the settings
GITHUB_SERVER_URL and GITHUB_API_URL give, as in a workflow.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from write_copy import COPY, HOME, MARK, REPO, SOURCE, WORKFLOW  # noqa: E402

BRANCH = "copy-from-the-catalogue"  # the one branch this script writes in the copy's repository
MAIN = "main"                       # the branch the pull request asks to be merged into; it is never pushed to
NAME = SOURCE.rsplit("/", 1)[1]
WHO = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")  # the author of the commit
SERVER = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
API = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
LEFT_BEHIND = (".git", "__pycache__", ".pytest_cache")  # in a written copy, and not of it
REFUSED = ("If the token was refused, it has ended or lacks a permission. Make a new one and save it under the same name: "
           "see tools/published_copy/README.md.")

# How the page of the companies gives its counts: tools/published_copy/front/README.md and the rows of its table,
# which write_copy.py writes. read_the_copy stops when a written copy no longer reads so.
ROW = re.compile(r"^\| \[(.+?)\]\((demo-[^/)]+)/README\.md\) \| .* \| (\d+) \| ([\d,]+) \| `\w+=[\d-]+` \| (\d+) \|$", re.M)
COUNTS = re.compile(r"Across the ([\d,]+) companies there are ([\d,]+) systems and ([\d,]+) operations: "
                    r"([\d,]+) read, ([\d,]+) save a draft and ([\d,]+) change a record")
TESTS = re.compile(r"([\d,]+) test functions travel with this copy")


def git(where: Path, *args: str, settings: tuple[str, ...] = (), env: dict | None = None) -> str:
    """Run git there and give what it printed. Stop if it failed."""
    given = [part for setting in ("core.autocrlf=false", "core.eol=lf", "core.quotepath=false", *settings)
             for part in ("-c", setting)]
    done = subprocess.run(["git", *given, *args], cwd=where, env=env, capture_output=True)
    if done.returncode != 0:
        raise SystemExit(f"STOP: git {args[0]} ended with code {done.returncode} in {where}.\n"
                         f"{done.stderr.decode('utf-8', 'replace').strip()[-800:]}")
    return done.stdout.decode("utf-8", "replace").strip()


def git_says_yes(where: Path, *args: str) -> bool:
    """Run a git command that answers with its exit code."""
    return subprocess.run(["git", *args], cwd=where, capture_output=True).returncode == 0


def known(commit: str) -> bool:
    return bool(commit) and git_says_yes(REPO, "cat-file", "-e", f"{commit}^{{commit}}")


def later(one: str, other: str) -> bool:
    """Whether commit `one` of this repository comes after commit `other` in its history."""
    return one != other and known(one) and known(other) and git_says_yes(REPO, "merge-base", "--is-ancestor", other, one)


def commit_named(mark: str) -> str:
    """The commit a COPIED-FROM file names, on its second line."""
    words = mark.split()
    return words[1] if len(words) > 1 and re.fullmatch(r"[0-9a-f]{40}", words[1]) else ""


def front_page(text: str) -> dict | None:
    """The counts and the companies a page of the companies gives, or None if it does not read as one."""
    counts, tests, rows = COUNTS.search(text), TESTS.search(text), ROW.findall(text)
    if not counts or not rows:
        return None

    def number(words: str) -> int:
        return int(words.replace(",", ""))

    page = dict(zip(("count", "systems", "operations", "read", "draft", "change"), map(number, counts.groups())))
    page["tests"] = number(tests.group(1)) if tests else None
    page["companies"] = {folder: {"name": name, "systems": int(systems), "operations": number(operations), "port": int(port)}
                         for name, folder, systems, operations, port in rows}
    return page


def read_the_copy(copy: Path) -> tuple[str, dict]:
    """The commit a written copy was made from, and what the page of its companies gives. Stop if it does not
    read so."""
    home = copy / HOME
    try:
        commit = commit_named((home / MARK).read_text(encoding="utf-8"))
        listed = json.loads((home / "companies.json").read_text(encoding="utf-8"))
        page = front_page((home / "README.md").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        commit, listed, page = "", [], None
    if not commit or not listed or not (copy / WORKFLOW).is_file():
        raise SystemExit(f"STOP: {copy} is not a written copy: its {HOME} folder has no {MARK} that names a commit or "
                         f"no companies.json, or it has no {WORKFLOW}")
    rows = list(page["companies"].items()) if page else []
    adds_up = page is not None and page["tests"] is not None and (
        [(folder, row["port"]) for folder, row in rows] == [(company["folder"], company["port"]) for company in listed]
        and page["count"] == len(rows)
        and page["systems"] == sum(row["systems"] for _, row in rows)
        and page["operations"] == sum(row["operations"] for _, row in rows) == page["read"] + page["draft"] + page["change"])
    if not adds_up:
        raise SystemExit("STOP: the page of the companies in the copy does not read as this script expects. Its table "
                         "of companies, its sentence with the counts or its sentence about the tests has changed, or "
                         "the table and the counts do not add up.\nChange front_page in "
                         "tools/published_copy/send_copy.py together with tools/published_copy/front/README.md.")
    return commit, page


def in_the_old_place(clone: Path) -> bool:
    """Whether the repository still holds a copy at its top, where an earlier form of these scripts wrote it."""
    return (clone / MARK).is_file()


def fetch_the_copy(work: Path) -> tuple[Path, str, str, dict | None]:
    """A clone of the main branch of the copy's repository: the folder, the commit it stands at, the commit of
    this repository its copy was written from, and what the page of its companies gives. Where the repository
    holds a copy in the old place alone, that one is read."""
    clone = work / "clone"
    git(work, "clone", "--quiet", "--depth", "1", "--single-branch", "--branch", MAIN, f"{SERVER}/{COPY}.git", str(clone))
    held = clone if in_the_old_place(clone) and not (clone / HOME / MARK).is_file() else clone / HOME
    mark, page = held / MARK, held / "README.md"
    return (clone, git(clone, "rev-parse", "HEAD"), commit_named(mark.read_text(encoding="utf-8")) if mark.is_file() else "",
            front_page(page.read_text(encoding="utf-8")) if page.is_file() else None)


def the_branch(clone: Path) -> dict | None:
    """What the branch of the pull request holds in the copy's repository, or None if the branch is not there."""
    if not git(clone, "ls-remote", "origin", f"refs/heads/{BRANCH}"):
        return None
    git(clone, "fetch", "--quiet", "--depth", "2", "origin", f"refs/heads/{BRANCH}")
    head = git(clone, "rev-parse", "FETCH_HEAD")
    parent = git(clone, "rev-parse", f"{head}^") if git_says_yes(clone, "rev-parse", "--quiet", "--verify", f"{head}^") else ""
    held = [f"{head}:{place}" for place in (f"{HOME}/{MARK}", MARK) if git_says_yes(clone, "cat-file", "-e", f"{head}:{place}")]
    mark = git(clone, "show", held[0]) if held else ""
    return {"head": head, "tree": git(clone, "rev-parse", f"{head}^{{tree}}"), "parent": parent, "commit": commit_named(mark)}


def set_on(clone: Path, copy: Path, commit: str) -> list[str]:
    """Put the written copy in the place of the copy the clone holds, stage it, and give the paths that change.

    The copy is the companies folder and the one workflow. Nothing else in the clone is touched, and the script
    stops if a path outside them would change. It stops, too, where the clone holds a companies folder or such a
    workflow that no earlier copy wrote.
    """
    home, workflow = clone / HOME, clone / WORKFLOW
    if not (home / MARK).is_file():
        if home.is_symlink() or home.is_file() or (home.is_dir() and any(home.iterdir())):
            raise SystemExit(f"STOP: the main branch of {COPY} holds {HOME} and no earlier copy in it (no {MARK} file), "
                             f"so it is not this script's to replace. Nothing was sent.")
        if workflow.exists():
            raise SystemExit(f"STOP: the main branch of {COPY} holds {WORKFLOW} and no earlier copy in {HOME}, so the "
                             f"workflow is not this script's to replace. Nothing was sent.")
    for path in (home, workflow):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif path.exists() or path.is_symlink():
            path.unlink()
    shutil.copytree(copy / HOME, home, ignore=shutil.ignore_patterns(*LEFT_BEHIND))
    workflow.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(copy / WORKFLOW, workflow)
    git(clone, "add", "--all", "--", HOME, WORKFLOW)
    as_this_repository_holds_them(clone, commit)
    changed = git(clone, "diff", "--cached", "--name-only").splitlines()
    others = [path for path in changed if path != WORKFLOW and not path.startswith(HOME + "/")]
    if others:
        raise SystemExit(f"STOP: setting the copy on the main branch of {COPY} would change files outside {HOME}/ and "
                         f"{WORKFLOW}: {len(others):,} of them, {others[0]} among them. The copy is those two alone; "
                         f"nothing was sent.")
    return changed


def as_this_repository_holds_them(clone: Path, commit: str) -> None:
    """Stage each company with every file this repository holds at that commit, marked as it is marked here.

    Two things would lose that. `git add` leaves out a file the .gitignore of the copy names, though this repository
    holds it. And the artifact of a workflow does not keep which files may be run.
    """

    def files(where: Path, *args: str) -> dict[str, str]:
        """Each file git lists there, with its mark: 100644 for a file, 100755 for a file that may be run."""
        return {line.split("\t", 1)[1]: line.split(" ", 1)[0] for line in git(where, *args).splitlines()}

    def there(path: str) -> str:
        """Where the copy holds a path of this repository's companies."""
        return f"{HOME}/{path}"

    home = clone / HOME
    companies = sorted(path.name for path in home.iterdir() if path.is_dir() and path.name.startswith("demo-"))
    if not companies or not known(commit):
        return
    here = files(REPO, "ls-tree", "-r", commit, "--", *companies)
    staged = files(clone, "ls-files", "--stage", "--", *map(there, companies))
    left_out = sorted(path for path in here if there(path) not in staged)
    absent = [path for path in left_out if not (clone / there(path)).is_file()]
    if absent:
        raise SystemExit(f"STOP: the written copy lacks {len(absent):,} of the files that {commit[:8]} holds in its "
                         f"companies, {absent[0]} among them. Write the copy again; nothing was sent.")
    for path in left_out:
        git(clone, "add", "--force", "--", there(path))
    staged = files(clone, "ls-files", "--stage", "--", *map(there, companies))
    for path, mark in here.items():
        if {mark, staged[there(path)]} == {"100644", "100755"}:
            git(clone, "update-index", "--chmod=+x" if mark == "100755" else "--chmod=-x", "--", there(path))


def the_words(before: dict | None, after: dict, old: str, new: str, changed: list[str],
              beside_an_old_one: bool = False) -> tuple[str, str]:
    """The title and the words of the pull request: the counts and each company, before and after."""

    def said(count: int | None) -> str:
        return "not read" if count is None else f"{count:,}"

    def link(commit: str) -> str:
        return f"[`{commit[:8]}`]({SOURCE}/commit/{commit})" if commit else "a commit its `COPIED-FROM` does not name"

    def cell(row: dict | None, key: str, missing: str) -> str:
        return missing if row is None else str(row[key]) if key == "port" else f"{row[key]:,}"

    title = (f"Copy of {NAME} at {new[:8]} ({after['count']} companies, {after['systems']:,} systems, "
             f"{after['operations']:,} operations)")
    was = before["companies"] if before else {}
    now = after["companies"]
    files = {folder: sum(1 for path in changed if path.startswith(f"{HOME}/{folder}/")) for folder in {**was, **now}}
    run = [os.environ.get(name, "") for name in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID")]

    lines = [f"This is the copy of the [Katonic Agent Catalog]({SOURCE})'s `main` at {link(new)}. The `main` branch here "
             f"holds the copy of {link(old)}.", ""]
    if beside_an_old_one:
        lines += [f"The `main` branch here holds a copy in the old place: the companies stand at the top of this "
                  f"repository. This pull request leaves that copy as it is and sets the copy on the `{HOME}` folder, "
                  f"so the companies are here twice until the old ones are removed by hand. The catalogue's "
                  f"[page of the copy]({SOURCE}/tree/main/tools/published_copy#a-copy-in-the-old-place) says how.", ""]
    if all(run):
        lines += ["The catalogue's workflow wrote this copy. Before it sent this pull request it ran every company's tests "
                  "from the copy, started all the companies together and ran the example: "
                  f"[the run]({run[0]}/{run[1]}/actions/runs/{run[2]}). The checks of this pull request run them again "
                  "here.", ""]
    lines += ["Merge this pull request to publish the copy. Nothing merges by itself. \"Rebase and merge\" keeps the "
              "copy as one commit. While this pull request is open, the next change to a "
              "company in the catalogue brings it up to date: its branch is written again, and this title and these words "
              "follow.", "",
              "## The counts", "",
              "| | Before | After |", "|---|---:|---:|"]
    for words, key in (("Companies", "count"), ("Systems", "systems"), ("Operations", "operations"),
                       ("Operations that read", "read"), ("Operations that save a draft", "draft"),
                       ("Operations that change a record", "change"), ("Test functions that travel with the copy", "tests")):
        lines.append(f"| {words} | {said(before[key] if before else None)} | {said(after[key])} |")
    lines += ["", "## Every company", "",
              "| Company | Folder | Systems before | Systems after | Operations before | Operations after | Port before "
              "| Port after | Files that change |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for folder in [*now, *(folder for folder in was if folder not in now)]:
        old_row, new_row = was.get(folder), now.get(folder)
        cells = "".join(f"| {cell(old_row, key, 'new' if before else 'not read')} | {cell(new_row, key, 'gone')} "
                        for key in ("systems", "operations", "port"))
        lines.append(f"| {(new_row or old_row)['name']} | `{folder}` {cells}| {files[folder]:,} |")
    lines.append("")
    with_changes = [now[folder]["name"] for folder in now if files[folder]]
    without = [now[folder]["name"] for folder in now if not files[folder]]
    if not with_changes:
        lines += ["No file of a company changes.", ""]
    elif not without:
        lines += ["Files change in every company.", ""]
    elif len(with_changes) <= len(without):
        lines += [f"Files change in {len(with_changes)} of the {len(now)} companies: {', '.join(with_changes)}.", ""]
    else:
        lines += [f"Files change in {len(with_changes)} of the {len(now)} companies, in all but these: "
                  f"{', '.join(without)}.", ""]
    new_ones = [now[folder]["name"] for folder in now if before and folder not in was]
    gone = [was[folder]["name"] for folder in was if folder not in now]
    for words, names in (("New here: ", new_ones), ("No longer in the catalogue: ", gone)):
        if names:
            lines += [words + ", ".join(names) + ".", ""]
    others = [path for path in changed if not (path.startswith(HOME + "/") and path.split("/")[1] in files)]
    if others:
        lines += ["## Other files that change", "", *(f"- `{path}`" for path in others[:40])]
        lines += [f"- and {len(others) - 40:,} more"] if len(others) > 40 else []
        lines.append("")
        workflows = [path for path in others if path.startswith(".github/workflows/")]
        if workflows:
            lines += ["A workflow file changes: " + ", ".join(f"`{path}`" for path in workflows)
                      + ". Read it before you merge.", ""]
    lines += [f"The `{HOME}` folder is written in the catalogue, and a change made to it in this repository is overwritten "
              f"by the next copy. This pull request changes that folder and its workflow, and nothing else here."]
    return title, "\n".join(lines) + "\n"


def push(clone: Path, branch: dict | None, token: str) -> None:
    """Write the branch of the pull request in the copy's repository. No other branch is pushed."""
    held = branch["head"] if branch else ""  # the push is refused if the branch has moved since it was read
    key = ("credential.helper=", 'credential.helper=!f() { echo username=x-access-token; echo "password=$COPY_TOKEN"; }; f')
    try:
        git(clone, "push", "--quiet", f"--force-with-lease=refs/heads/{BRANCH}:{held}", "origin", f"HEAD:refs/heads/{BRANCH}",
            settings=key, env={**os.environ, "COPY_TOKEN": token, "GIT_TERMINAL_PROMPT": "0"})
    except SystemExit as stop:
        raise SystemExit(f"{stop}\nNothing was sent. {REFUSED}") from None


def ask(method: str, path: str, token: str, body: dict | None = None):
    """One call to the API of the copy's repository."""
    request = urllib.request.Request(
        f"{API}/repos/{COPY}/{path}", method=method, data=None if body is None else json.dumps(body).encode("utf-8"),
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
                 "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "published-copy"})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"STOP: {method} {path} of {COPY} was answered with {error.code}.\n"
                         f"{error.read().decode('utf-8', 'replace')[:600]}\n{REFUSED}")
    except urllib.error.URLError as error:
        raise SystemExit(f"STOP: {method} {path} of {COPY} got no answer: {error.reason}")


def offer(title: str, words: str, token: str) -> tuple[str, str]:
    """Open the pull request from the branch, or bring the open one up to date. Gives what was done and its address."""
    opened = ask("GET", f"pulls?state=open&head={COPY.split('/')[0]}:{BRANCH}&base={MAIN}&per_page=1", token)
    if opened:
        there = ask("PATCH", f"pulls/{opened[0]['number']}", token, {"title": title, "body": words})
        return f"Pull request {there['number']} was brought up to date", there["html_url"]
    there = ask("POST", "pulls", token, {"title": title, "head": BRANCH, "base": MAIN, "body": words})
    return f"Pull request {there['number']} was opened", there["html_url"]


def tell(words: str, page: str = "") -> None:
    """Print the words, and put them, or the page given for them, on the page of the workflow run if this is one."""
    print(words, flush=True)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write((page or words) + "\n\n")


def send(copy: Path, work: Path, sending: bool) -> int:
    new, after = read_the_copy(copy)
    token = os.environ.get("COPY_TOKEN", "").strip()
    if sending and git(REPO, "rev-parse", "--is-shallow-repository") == "true":
        raise SystemExit("STOP: this checkout does not hold the history of the repository, so the script cannot tell "
                         "whether the copy's repository holds a later copy. Fetch the history first; nothing was sent.")
    clone, base, old, before = fetch_the_copy(work)
    branch = the_branch(clone)
    changed = set_on(clone, copy, new)

    there = f"the main branch of {COPY}"
    why_not = ""
    if not [path for path in changed if path != f"{HOME}/{MARK}"]:
        why_not = f"{there} already holds this copy"
    elif later(old, new):
        why_not = f"{there} holds the copy of {old[:8]}, which is a later commit than {new[:8]}"
    elif branch and later(branch["commit"], new):
        why_not = (f"the branch {BRANCH} of {COPY} holds the copy of {branch['commit'][:8]}, which is a later commit "
                   f"than {new[:8]}")
    if why_not:
        tell(f"Nothing to send: {why_not}.")
        return 0

    message = f"Copy of {NAME} at {new[:8]}"
    git(clone, "commit", "--quiet", "-m", message, settings=(f"user.name={WHO[0]}", f"user.email={WHO[1]}"))
    tree = git(clone, "rev-parse", "HEAD^{tree}")
    in_place = bool(branch) and (branch["tree"], branch["parent"]) == (tree, base)
    title, words = the_words(before, after, old, new, changed, in_the_old_place(clone))

    folders: dict[str, int] = {}
    for path in changed:
        inside = path[len(HOME) + 1:] if path.startswith(HOME + "/") else ""
        top = (inside.split("/")[0] if "/" in inside else f"the {HOME} folder itself") if inside else path
        folders[top] = folders.get(top, 0) + 1
    print(f"The copy of {new[:8]}, set on {there} ({base[:8]}, which holds the copy of {old[:8] or 'no named commit'}):")
    print(f"  one commit, \"{message}\", with the tree {tree}")
    print(f"  {len(changed):,} files change: " + ", ".join(f"{top} {count:,}" for top, count in sorted(folders.items())))
    print(f"  the branch {BRANCH} there: " + ("already holds this commit's files" if in_place else
                                              f"holds the copy of {branch['commit'][:8] or 'no named commit'}" if branch
                                              else "is not there yet"))
    print(f"\nThe pull request:\n\n{title}\n\n{words}", flush=True)

    if not sending:
        tell("Nothing was sent: this run shows the pull request and does not send it.",
             f"### The pull request this copy would be sent as\n\nNothing was sent.\n\n**{title}**\n\n{words}")
        return 0
    if not token:
        raise SystemExit("STOP: --send was given and the setting COPY_TOKEN is empty, so nothing was sent. In the workflow "
                         "it is the secret SIMULATED_COMPANIES_TOKEN of the environment published-copy: see "
                         "tools/published_copy/README.md.")
    if not in_place:
        push(clone, branch, token)
    done, address = offer(title, words, token)
    tell(f"{done}: {address}", f"### The pull request for the copy\n\n{done}: {address}\n\n**{title}**\n\n{words}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    folders = [arg for arg in args if arg != "--send"]
    if len(folders) != 1 or folders[0].startswith("-"):
        raise SystemExit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the names of two companies are in Chinese
    work = Path(tempfile.mkdtemp(prefix="send-copy-"))
    try:
        return send(Path(folders[0]).resolve(), work, "--send" in args)
    except SystemExit as stop:
        if os.environ.get("GITHUB_ACTIONS") == "true" and isinstance(stop.code, str):  # shown on the page of the run
            print("::error::" + stop.code.replace("%", "%25").replace("\r", "").replace("\n", "%0A"), flush=True)
        raise
    finally:
        if os.name == "nt":  # git marks its files read-only, and Windows does not remove those
            for path in work.rglob("*"):
                if not path.is_symlink():
                    os.chmod(path, 0o700)
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
