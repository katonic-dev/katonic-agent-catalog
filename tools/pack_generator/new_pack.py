"""Start a new department pack of Tarnwell Group: the frame of its service, ready for its first agent.

    python tools/pack_generator/new_pack.py <start file>.yaml

The start file says what the department is called and which systems it runs; example/start.yaml, beside this file,
gives every field. From it the script writes a new service, demo-company-<pack>, built the way demo-company-it is:

  demo-company-<pack>/company_<pack>/    the app, the store, the events, the MCP addresses, the copy of the company's
                                         register with the department's own people, and one base module for each system
                                         (seed_<system>.py and systems/<system>.py) holding the system's first records
  demo-company-<pack>/tests/             the tests of the service as a whole, of the pages and of the agent folders
  demo-company-<pack>/tools/             pack.yaml and specs/ for the generator, and the scripts that write the pages
  demo-company-<pack>/scenarios/         the base section and the note of each system
  .github/workflows/demo-company-<pack>-tests.yml

Then it writes SCENARIOS.md and README.md of the service. Nothing of an existing folder is changed, and the script
stops if the pack or the service is already there. What it writes is a start, to be read and improved: each system's
base module, the page templates in tools/ and the lists of real names in tests/test_api.py are yours to extend.

The frame is copied from demo-company-it, with the names of that service changed to the new one. So a fix to the frame
is made once, in demo-company-it, and a pack started later has it.
"""
from __future__ import annotations

import importlib
import json
import re
import subprocess
import sys
import textwrap
from datetime import date
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SRC = REPO / "demo-company-it"
SRC_PACKAGE = "company_it"
SRC_SYSTEMS = ["servicedesk", "identity", "assets", "operations", "cloud"]
DAY = date(2026, 11, 30)
REQUIRED = ["pack", "name", "title", "rule_prefix", "never", "simulated_things", "staff_ids", "staff", "systems"]
SYSTEM_REQUIRED = ["key", "title", "holds", "line", "description", "thing", "starter"]
STARTER_REQUIRED = ["set", "noun", "plural", "id_prefix", "fields", "rows"]

# The files of the frame outside the package's own modules, as paths in demo-company-it.
COPIES = [
    "main.py", "Dockerfile", "pytest.ini", "requirements.txt", "requirements-dev.txt",
    "company_it/systems/__init__.py", "company_it/systems/shared.py", "company_it/systems/decisions.py",
    "tests/conftest.py", "tests/test_api.py", "tests/test_mcp.py", "tests/test_security.py", "tests/test_scenarios_page.py",
    "tests/test_agent_folders.py", "tests/test_workflow_steps.py", "tests/scenario_cases.py", "tests/test_one_company.py",
    "tools/make_workflow_files.py", "tools/join_scenarios.py", "tools/make_readme.py", "tools/make_cluster_page.py",
    "tools/copy_register.py", "tools/README.template.md",
]
# A module of the package that belongs to the IT systems or holds the register, and so is written new and not copied.
NOT_THE_FRAME = re.compile(r"seed_(?:%s)(?:_\w+)?\.py|seed_register(?:_rows)?\.py" % "|".join(SRC_SYSTEMS))


def frame_files() -> list:
    """Every file of the frame: COPIES, and each module of the package that is not a system's own. So a module added to
    the frame in demo-company-it is copied with no change here. The package folder is renamed on the way."""
    modules = sorted(p.name for p in (SRC / SRC_PACKAGE).glob("*.py") if not NOT_THE_FRAME.fullmatch(p.name))
    return COPIES + [f"{SRC_PACKAGE}/{name}" for name in modules]


def snake(words: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", words.lower()).strip("_")


def an(word: str) -> str:
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def py(value) -> str:
    """A value as it is written in the modules of the frame: a text in double quotes."""
    return json.dumps(value, ensure_ascii=False) if isinstance(value, str) else repr(value)


def row(values) -> str:
    return "(" + ", ".join(py(v) for v in values) + ("," if len(values) == 1 else "") + ")"


def lines_of(text: str, indent: str, width: int = 100) -> str:
    """A long text as string literals side by side, one to a line, for inside a pair of brackets."""
    parts = textwrap.wrap(" ".join(str(text).split()), width=width)
    return "\n".join(indent + py(part + (" " if n < len(parts) - 1 else "")) for n, part in enumerate(parts))


def swap(text: str, old: str, new: str, where: str, count: int = 1) -> str:
    found = text.count(old)
    if found != count:
        raise SystemExit(f"{where}: expected {count} of {old[:80]!r} in the frame, found {found}. The frame in "
                         f"{SRC.name} has changed: bring new_pack.py in step with it.")
    return text.replace(old, new)


def swap_block(text: str, pattern: str, new: str, where: str) -> str:
    out, n = re.subn(pattern, lambda _: new, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"{where}: the frame holds no {pattern[:60]!r}. Bring new_pack.py in step with {SRC.name}.")
    return out


# ---------------------------------------------------------------- the start file

def load(path: Path) -> dict:
    c = yaml.safe_load(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in c]
    if missing:
        raise SystemExit(f"{path.name} lacks {missing}")
    if not re.fullmatch(r"[a-z]+(-[a-z]+)*", c["pack"]):
        raise SystemExit("pack is the folder's name: small letters, words joined by a hyphen")
    if not re.fullmatch(r"[A-Z]{2,4}", c["rule_prefix"]):
        raise SystemExit("rule_prefix is two to four capital letters")
    c["service"] = "demo-company-" + c["pack"]
    c["package"] = "company_" + c["pack"].replace("-", "_")
    c["systems_key"] = c["service"].replace("-", "_") + "_systems"
    low, high = c["staff_ids"]
    c["staff"] = [tuple(str(x) for x in row) for row in c["staff"]]
    for row in c["staff"]:
        if len(row) != 9:
            raise SystemExit(f"a staff row holds nine values (employee, name, title, entity, department, cost centre, "
                             f"grade, manager, start date as written): {row}")
        if not low <= int(row[0].split("-")[1]) <= high:
            raise SystemExit(f"{row[0]} is outside staff_ids {low} to {high}")
    keys = [s.get("key") for s in c["systems"]]
    if len(set(keys)) != len(keys) or not all(re.fullmatch(r"[a-z]+", str(k)) for k in keys):
        raise SystemExit("each system has its own key, one word of small letters")
    for s in c["systems"]:
        missing = [k for k in SYSTEM_REQUIRED if k not in s]
        if missing:
            raise SystemExit(f"system {s.get('key')} lacks {missing}")
        st = s["starter"]
        missing = [k for k in STARTER_REQUIRED if k not in st]
        if missing:
            raise SystemExit(f"the starter of {s['key']} lacks {missing}")
        if not st["rows"] or any(len(r) != len(st["fields"]) for r in st["rows"]):
            raise SystemExit(f"the starter of {s['key']}: each row holds one value for each of {st['fields']}")
        st["ids"] = [f"{st['id_prefix']}-{n}" for n in range(1, len(st["rows"]) + 1)]
        st["path"] = "/" + snake(st["plural"]).replace("_", "-")
        st["list_op"], st["get_op"] = "list_" + snake(st["plural"]), "get_" + snake(st["noun"])
        st["id_name"] = snake(st["noun"]) + "_id"
        for op in (st["list_op"], st["get_op"]):
            if not re.fullmatch(r"[a-z]+(_[a-z]+)+", op):
                raise SystemExit(f"{op}: an operation's name is words of small letters joined by underscores")
    first = c["systems"][0]["starter"]
    c["list_path"] = f"/{c['systems'][0]['key']}{first['path']}"
    c["get_path"] = f"{c['list_path']}/{first['ids'][0]}"
    return c


def check_free(c: dict):
    """The pack's folders are new, and its prefixes and the ids of its people are ones no service uses."""
    for folder in (REPO / c["pack"], REPO / c["service"]):
        if folder.exists():
            raise SystemExit(f"{folder.name} is already there. new_pack.py starts a pack and changes none.")
    sys.path.insert(0, str(HERE))
    try:
        used = importlib.import_module("free_prefixes").in_use()
    finally:
        sys.path.remove(str(HERE))
    wanted = [c["rule_prefix"]] + [s["starter"]["id_prefix"] for s in c["systems"]]
    if len(set(wanted)) != len(wanted):
        raise SystemExit(f"the same prefix twice in {wanted}")
    taken = {p: sorted(used[p]) for p in wanted if p in used}
    if taken:
        raise SystemExit(f"prefixes already in use: {taken}")
    sys.path.insert(0, str(SRC))
    try:
        rows = importlib.import_module(SRC_PACKAGE + ".seed_register_rows")
    finally:
        sys.path.remove(str(SRC))
    people = {r[0] for r in rows.EMPLOYEE_ROWS}
    entities = {e[0] for e in rows.ENTITIES}
    departments = {d[0] for d in rows.DEPARTMENTS}
    centres = {cc[0] for d in rows.DEPARTMENTS for cc in (d[3], d[4])}
    grades = {g[0] for g in rows.GRADES}
    mine = {r[0] for r in c["staff"]}
    for emp, name, title, ent, dep, cc, grade, manager, started in c["staff"]:
        faults = [w for w, ok in (("is in the company's register already", emp not in people),
                                  (f"entity {ent}", ent in entities), (f"department {dep}", dep in departments),
                                  (f"cost centre {cc}", cc in centres), (f"grade {grade}", grade in grades),
                                  (f"manager {manager}", manager in people | mine)) if not ok]
        if faults:
            raise SystemExit(f"{emp} {name}: not in the company's register: {faults}")
        if not re.fullmatch(r"\d{1,2} [A-Z][a-z]{2} \d{4}", started):
            raise SystemExit(f"{emp}: a start date is written as 6 Mar 2019, not {started!r}")


# ---------------------------------------------------------------- the frame, copied

def renamed(text: str, c: dict) -> str:
    """The names of demo-company-it changed to the new service's, in a file of the frame."""
    pairs = [
        ("demo_company_it_systems", c["systems_key"]), ("demo-company-it", c["service"]), (SRC_PACKAGE, c["package"]),
        ("tarnwell-group-it-", f"tarnwell-group-{c['pack']}-"),
        ('/ "it" / "agents"', f'/ "{c["pack"]}" / "agents"'), ('.parents[2] / "it"', f'.parents[2] / "{c["pack"]}"'),
        ('ROOT.parent / "it"', f'ROOT.parent / "{c["pack"]}"'), ('agent["pack"] == "it"', f'agent["pack"] == "{c["pack"]}"'),
        ("../it/", f"../{c['pack']}/"), (" it/agents/", f" {c['pack']}/agents/"),
        ("it/BUILD-ON-A-CLUSTER.md", f"{c['pack']}/BUILD-ON-A-CLUSTER.md"),
    ]
    for old, new in pairs:
        text = text.replace(old, new)
    text = re.sub(r"\b([Aa])n IT\b", lambda m: ("A" if m.group(1) == "A" else "a") + an(c["name"])[1:], text)
    return re.sub(r"\bIT\b", c["name"], text)


def list_of(keys: list) -> str:
    return "[" + ", ".join(f'"{k}"' for k in keys) + "]"


def edits(rel: str, text: str, c: dict) -> str:
    """What a file of the frame says of the IT systems themselves, said of the new pack's. Made before the names change."""
    keys = [s["key"] for s in c["systems"]]
    things = c["simulated_things"]
    if rel == "company_it/app.py":
        text = swap(text, "from .systems import assets, cloud, identity, operations, servicedesk",
                    "from .systems import " + ", ".join(sorted(keys)), rel)
        text = swap(text, "SYSTEMS = [servicedesk, identity, assets, operations, cloud]", f"SYSTEMS = [{', '.join(keys)}]", rel)
    elif rel == "company_it/config.py":
        text = swap_block(text, r"SIMULATED_NOTICE = \(\n.*?\n\)\n",
                          "SIMULATED_NOTICE = (\n"
                          f"    \"Tarnwell Group is simulated, and so is every {things} in this \"\n"
                          "    \"service. Nothing here describes a real company, a real product or a real person.\"\n)\n", rel)
    elif rel == "company_it/seed.py":
        text = swap(text, f"SYSTEMS = {list_of(SRC_SYSTEMS)}", f"SYSTEMS = {list_of(keys)}", rel)
    elif rel == "tests/conftest.py":
        text = swap(text, f"SYSTEMS: list[str] = {list_of(SRC_SYSTEMS)}", f"SYSTEMS: list[str] = {list_of(keys)}", rel)
    elif rel == "tests/test_api.py":
        text = swap(text, '    path = "/identity/accounts/USR-3018"', f'    path = "{c["get_path"]}"', rel)
        text = swap(text, 'c.get("/servicedesk/services").status_code', f'c.get("{c["list_path"]}").status_code', rel)
        text = swap(text, '("/servicedesk/services", "/identity/accounts/USR-3018", "/identity/accounts/NOPE", "/admin/state")',
                    f'("{c["list_path"]}", "{c["get_path"]}", "{c["list_path"]}/NOPE", "/admin/state")', rel)
    elif rel == "tests/test_mcp.py":
        calls = "".join(f'    "{s["key"]}": ("{s["starter"]["get_op"]}", {{"{s["starter"]["id_name"]}": "{s["starter"]["ids"][0]}"}}, '
                        f'"id", "{s["starter"]["ids"][0]}"),\n' for s in c["systems"])
        text = swap_block(text, r"READ_CALLS = \{\n.*?\n\}\n", "READ_CALLS = {\n" + calls + "}\n", rel)
    elif rel == "tests/test_agent_folders.py":
        text = swap(text, 'client.get("/servicedesk/services", headers=H)', f'client.get("{c["list_path"]}", headers=H)', rel)
    elif rel == "tests/test_one_company.py":
        low, high = c["staff_ids"]
        text = swap(text, "IT_STAFF_ROWS", "STAFF_ROWS", rel, 2)
        text = swap(text, "IT_STAFF", "STAFF", rel, 3)
        text = swap(text, "def test_the_people_only_it_names_have_ids_demo_company_does_not_use():",
                    "def test_the_people_only_this_service_names_have_ids_demo_company_does_not_use():", rel)
        text = swap(text, "assert all(3600 <= int(e.split(\"-\")[1]) <= 3616 for e in extra)",
                    f"assert all({low} <= int(e.split(\"-\")[1]) <= {high} for e in extra)", rel)
        text = swap(text, "def test_every_rule_id_starts_with_it():", "def test_every_rule_id_starts_with_the_packs_prefix():", rel)
        text = swap(text, 'key.startswith("IT-")', f'key.startswith("{c["rule_prefix"]}-")', rel)
    elif rel == "tools/join_scenarios.py":
        text = swap(text, f"ORDER = {list_of(SRC_SYSTEMS)}", f"ORDER = {list_of(keys)}", rel)
        text = swap(text, "so is every employee, account, device, licence, ticket, change, alert, cloud resource and record below.",
                    f"so is every {things} below.", rel)
    elif rel == "tools/make_readme.py":
        parts = ", ".join(f'("{s["key"]}", "{s["title"]}")' for s in c["systems"])
        text = swap_block(text, r"PARTS = \[.*?\]\n", f"PARTS = [{parts}]\n", rel)
    elif rel == "tools/make_cluster_page.py":
        text = swap_block(text, r"AREAS = \[.*?\]\n",
                          'AREAS = [a["area"] for a in yaml.safe_load((ROOT / "tools" / "pack.yaml").read_text(encoding="utf-8"))'
                          '["index"]["areas"]]\n', rel)
        text = swap(text, "`Tarnwell IT: {s}`", f"`Tarnwell {c['title']}: {{s}}`", rel)
        first = c["systems"][0]["starter"]
        text = swap(text, "- `GET <service>/servicedesk/incidents/investigation-rules` with the key gives the five "
                          "investigation rules, and without the key gives 401.",
                    f"- `GET <service>{c['list_path']}` with the key gives the {first['plural']}, and without the key gives 401.", rel)
        text = swap(text, "Where a record holds free text (a ticket's words, work notes, reports, a timeline, meeting "
                          "notes, a call log), a model picks", "Where a record holds free text, a model picks", rel)
    elif rel == "tools/README.template.md":
        low, high = c["staff_ids"]
        text = swap(text, "so is every employee, account, device, licence, ticket, change, alert, cloud resource and record in this service.",
                    f"so is every {things} in this service.", rel)
        text = swap(text, "## One company, two services", "## One company, more than one service", rel)
        text = swap(text, "People only IT's records name have ids `demo-company` does not use: the IT staff EMP-3600 to EMP-3616.",
                    f"People only this service's records name have ids `demo-company` does not use: EMP-{low} to EMP-{high}.", rel)
        text = swap(text, "- Both services take the same date setting, `COMPANY_TODAY`, so a date in one is the same day in the other.",
                    "- Every service of the company takes the same date setting, `COMPANY_TODAY`, so a date in one is the "
                    "same day in the others.", rel)
        text = swap(text, "every rule id starts with `IT-`", f"every rule id starts with `{c['rule_prefix']}-`", rel)
        text = swap(text, "No agent grants, closes, approves, buys or publishes. A named member of staff does, with an "
                          "operation marked (change). No operation resets a password, unlocks an account or wipes a device. "
                          "A change names the member of staff by employee id in `decided_by` and, where it rests on an "
                          "agent's draft, the draft's version in `draft_version`. A draft is kept as it was sent, right or "
                          "wrong; the change compares it with the records as they stand and is refused where the two "
                          "differ. A refusal gives the reason and ends by saying that nothing was done.",
                    f"There is no operation that {c['never']}.", rel)
        text = swap(text, "http://localhost:8080/identity/accounts/USR-3018", f"http://localhost:8080{c['get_path']}", rel)
        text = swap(text, "http://localhost:8080/servicedesk/services", f"http://localhost:8080{c['list_path']}", rel)
    return text


# ---------------------------------------------------------------- the files written new

def register_seed(c: dict) -> str:
    """seed_register.py: the frame's helpers under the new pack's own people."""
    src = (SRC / SRC_PACKAGE / "seed_register.py").read_text(encoding="utf-8")
    written = src[src.index("def written_to_date("):src.index("def employee_records(")]
    rest = src[src.index("def build_register("):]
    low, high = c["staff_ids"]
    rows = "".join(f"    {row(r)},\n" for r in c["staff"])
    head = f'''"""The register of Tarnwell Group as the {c["name"]} systems hold it: the copy of demo-company's register
(seed_register_rows.py) and the people that only the {c["name"]} systems name.

The people below have ids demo-company does not use, EMP-{low} to EMP-{high}, and sit in entities, departments and cost
centres of the company's register. Every system of this service reads the register and none changes it. A start date
is written as at 30 Nov 2026 and is built as the same number of days before the company date, so every date moves with
the company date.

The helpers at the end (employee_of, name_of, named, department_of, cost_centre_of, management_line, people) are what the
systems import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_register_rows import DEPARTMENTS, EMPLOYEE_ROWS, ENTITIES, GRADES

PINNED = date(2026, 11, 30)  # the date the start dates are written against; never a date of the data
MONTH_NO = {{m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}}

# The people only this service names.
# employee, name, title, entity, department, cost centre, grade, manager, start date as written
STAFF_ROWS = [
{rows}]
STAFF = tuple(row[0] for row in STAFF_ROWS)


'''
    records = '''def employee_records(today: date) -> list[dict]:
    rows = list(EMPLOYEE_ROWS) + list(STAFF_ROWS)
    return [{"id": eid, "name": name, "title": title, "entity_id": ent, "department_id": dep, "cost_centre_id": cc,
             "grade": grade, "manager_id": manager, "start_date": written_to_date(today, started)}
            for eid, name, title, ent, dep, cc, grade, manager, started in rows]


'''
    return head + written + records + rest


def system_seed(c: dict, s: dict, first: bool) -> str:
    st = s["starter"]
    rows = "".join(f"    {row((ident, *values))},\n" for ident, values in zip(st["ids"], st["rows"]))
    fields = ("id", *st["fields"])
    register = "\nfrom .seed_register import build_register\n" if first else ""
    built = ("{**build_register(today), SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}" if first
             else "{SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}")
    held = (" It also builds the copy of the company's register, which every system of this service reads." if first else "")
    opening = textwrap.fill(f"Seed of the {s['title'].lower()} system, the base: the {st['plural']}.{held}", 118)
    return f'''"""{opening}

A part adds its own records beside these, each in a module seed_{s["key"]}_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date
{register}
SET = "{st["set"]}"
FIELDS = {row(fields)}
# {st["noun"]}: {", ".join(fields)}
ROWS = [
{rows}]


def build(today: date) -> dict:
    return {built}


def counts(d: dict) -> dict:
    return {{"{st["plural"]}": len(d.get(SET, {{}}))}}


EVENTS: dict = {{}}
'''


def system_module(c: dict, s: dict) -> str:
    st = s["starter"]
    fields = ", ".join(("id", *st["fields"]))
    opening = textwrap.fill(f"{s['title']}, the base. {' '.join(s['line'].split())} The base holds the {st['plural']}; each "
                            "agent's part registers its own operations on the same app.", 118)
    return f'''"""{opening}
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_{s["key"]} import SET
from .shared import parts_of

KEY = "{s["key"]}"
TITLE = {py(s["title"])}
LINE = (
{lines_of(s["line"], "    ")})


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
{lines_of(s["description"], "        ")}))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "{st["path"]}", "{st["list_op"]}", "List the {st["plural"]}",
         "List the {st["plural"]} the {s["title"].lower()} system holds, each with these fields: {fields}. No filter. "
         "It reads only.")
    def {st["list_op"]}():
        items = list(d().get(SET, {{}}).values())
        return listing(items, sentence=f"The system holds {{len(items)}} {st["plural"]}.")

    @reg(app, "get", "{st["path"]}/{{{st["id_name"]}}}", "{st["get_op"]}", "Get one {st["noun"]}",
         "Read one {st["noun"]} with these fields: {fields}. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def {st["get_op"]}({st["id_name"]}: str = Path(..., description="The {st["noun"]} id, for example {st["ids"][0]}.")):
        record = d().get(SET, {{}}).get({st["id_name"]}.strip().upper())
        if record is None:
            raise not_found("{st["noun"]}", {st["id_name"]}.strip().upper(),
                            "The {st["plural"]} are {st["ids"][0]} to {st["ids"][-1]}.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
'''


def scenario_base(c: dict, s: dict) -> tuple:
    st = s["starter"]
    names = "; ".join(f"{ident} {row[0]}" for ident, row in zip(st["ids"], st["rows"]))
    missing = f"{st['id_prefix']}-999"
    section = f"""## {s["title"]} (system: {s["key"]})

{" ".join(s["line"].split())} Each part an agent reads sits beside these, with its own section below.

### {st["plural"][0].upper() + st["plural"][1:]}

| What | Ids | Notes |
|---|---|---|
| {st["plural"][0].upper() + st["plural"][1:]} | {st["ids"][0]} to {st["ids"][-1]} | {names} |

- `{st["get_op"]}` with `{st["ids"][0]}` gives {st["rows"][0][0]}.
- `{st["get_op"]}` with `{missing}` answers 404: "No {st["noun"]} with id {missing}. The {st["plural"]} are {st["ids"][0]} to {st["ids"][-1]}."
"""
    note = f"""# Note for README.md: {s["title"].lower()}

| System | Path | What it holds | Operations |
|---|---|---|---|
| {s["key"]} | /{s["key"]} | {" ".join(s["holds"].split())} | 0 |

Things to know

- {" ".join(s["thing"].split())}
"""
    return section, note


def pack_yaml(c: dict) -> str:
    keys = ", ".join(s["key"] for s in c["systems"])
    areas = "  areas: []\n"
    if c.get("areas"):
        areas = "  areas:\n" + "".join(
            f"    - area: {a['area']}\n      agents:\n" + "".join(f"        - {i}\n" for i in a.get("agents") or [])
            if a.get("agents") else f"    - area: {a['area']}\n      agents: []\n" for a in c["areas"])
    return f"""# What tools/pack_generator needs to know of the {c["name"]} pack: the pack's folder, the package and the systems of this
# service, and how the pack's index page, ../../{c["pack"]}/README.md, is laid out. The spec of each agent is in specs/.
pack: {c["pack"]}
package: {c["package"]}
company: Tarnwell Group
company_date: "2026-11-30"
department_systems: {c["name"]} systems  # as in: the company's {c["name"]} systems
systems: [{keys}]

index:
  # said on the index page when the pack has a workflow with a model step, and when it has a chat agent
  model_line: Where a step reads free text, a model picks from a closed list and copies words, and code checks its answer before anything is saved.
  chat_line: "@@chat@@ is a chat agent over the {c["name"]} department's own pages."
  # the areas of the index table in order, each with its agents in order
{areas}"""


def pack_readme_template(c: dict) -> str:
    return f"""# {c["title"]} pack

@@count@@ agents for a company's {c["name"]} department, built on the Katonic platform. They are specified against the {c["name"]} systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md).

The company's {c["name"]} systems run with their tests in [{c["service"]}](../{c["service"]}/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the {c["name"]} department, and a named person decides. No agent {c["never"]}. The last line of every reply hands the decision to a named role.

## Three things to know before you read the table

- @@kinds@@ A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved.@@model_line@@@@chat_line@@
- **The system does the sums.** Days, working days, hours, counts, amounts and differences come from the company's {c["name"]} systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.**

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
@@rows@@

## How an agent reaches the company's {c["name"]} systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The department's own pages, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`{c["service"]}/`](../{c["service"]}/README.md) offers the first two routes, and its [scenario list](../{c["service"]}/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every {c["simulated_things"]} of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor or standard named as a product in this pack is real.
"""


def ci_workflow(c: dict) -> str:
    text = (REPO / ".github" / "workflows" / "demo-company-it-tests.yml").read_text(encoding="utf-8")
    where = "demo-company-it-tests.yml"
    text = swap(text, '"it/agents/**"', f'"{c["pack"]}/agents/**"', where, 2)
    text = swap(text, '"it/library/**"', f'"{c["pack"]}/library/**"', where, 2)
    text = swap(text, '"it/README.md"', f'"{c["pack"]}/README.md"', where, 2)
    return text.replace("demo-company-it", c["service"]).replace("company_it", c["package"])


# ---------------------------------------------------------------- main

def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def run(cmd: list, cwd: Path):
    done = subprocess.run([sys.executable, *map(str, cmd)], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{cmd[0]} failed:\n{done.stdout}{done.stderr}")
    print(done.stdout.strip().splitlines()[-1] if done.stdout.strip() else f"ran {Path(str(cmd[0])).name}")


def main(start: Path) -> int:
    c = load(start)
    check_free(c)
    service, package = REPO / c["service"], c["package"]
    for rel in frame_files():
        text = renamed(edits(rel, (SRC / rel).read_text(encoding="utf-8"), c), c)
        write(service / rel.replace(SRC_PACKAGE + "/", package + "/"), text)
    write(service / package / "seed_register.py", register_seed(c))
    for n, s in enumerate(c["systems"]):
        write(service / package / f"seed_{s['key']}.py", system_seed(c, s, first=n == 0))
        write(service / package / "systems" / f"{s['key']}.py", system_module(c, s))
        section, note = scenario_base(c, s)
        write(service / "scenarios" / f"{s['key']}.md", section)
        write(service / "scenarios" / f"{s['key']}-readme.md", note)
    write(service / "tools" / "pack.yaml", pack_yaml(c))
    write(service / "tools" / "PACK-README.template.md", pack_readme_template(c))
    (service / "tools" / "specs" / "handwritten").mkdir(parents=True, exist_ok=True)
    (service / "tools" / "workflows").mkdir(parents=True, exist_ok=True)
    write(service / "tools" / "specs" / "README.md",
          f"# The specs of the {c['name']} pack\n\nOne file for each workflow agent, `<agent>.yaml`: "
          "[the generator](../../../tools/pack_generator/README.md) writes the agent's folder, its step tests and its "
          "section of SCENARIOS.md from it. `handwritten/<agent>.yaml` holds the id and the index line of an agent "
          "written by hand, such as a chat agent.\n")
    write(REPO / ".github" / "workflows" / f"{c['service']}-tests.yml", ci_workflow(c))
    run([service / "tools" / "copy_register.py"], service)
    run([HERE / "regen_all.py", service, "--pages"], REPO)
    print(f"started {c['service']} with {len(c['systems'])} systems. Next: read tools/pack_generator/README.md, "
          f"then write the first agent's seed part, system part and spec.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.exit(main(Path(sys.argv[1]).resolve()))
