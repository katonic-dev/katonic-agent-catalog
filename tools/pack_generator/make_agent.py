"""Write one workflow agent of a pack from its spec, and prove it on the pack's simulated company.

    python tools/pack_generator/make_agent.py <service>/tools/specs/<agent>.yaml

The spec sits in the tools/specs folder of the pack's service, beside tools/pack.yaml, which names the pack's folder,
the service's Python package and its systems. From the two it writes, in the repo:
  <pack>/agents/<agent>/agent.yaml, instructions.md, tests.yaml, README.md, workflow.yaml,
  <pack>/agents/<agent>/workflow/README.md and workflow/step.py,
  <service>/tools/workflows/<agent>.yaml,
  <service>/tests/test_workflow_steps_<agent>.py,
  <service>/scenarios/<system>-<agent>.md (its part of SCENARIOS.md) and <system>-<agent>-readme.md (its note).
Then it runs the service's tools/make_workflow_files.py for the agent, runs every case through the steps on the
simulated company, and writes the checks of tests.yaml from the replies the steps give. It stops when a phrase the spec
says a reply holds is not in the reply, when a phrase it says no reply holds is in it, or when the instructions break a
rule of the pack. A spec with kind: model is written by model_kind.py. README.md, beside this file, gives every field
of a spec.
"""
import importlib
import importlib.util
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
PACK: dict = {}  # the settings of the pack being written, read from <service>/tools/pack.yaml by load_pack()
PACK_REQUIRED = ["pack", "package", "company", "company_date", "department_systems", "systems"]
EM = chr(0x2014)
WORKED = "added_by_the_company"
PY = sys.executable


def load_pack(spec_path: Path) -> dict:
    """The settings of the pack a spec belongs to. <service>/tools/specs/<agent>.yaml sits beside <service>/tools/pack.yaml."""
    tools = Path(spec_path).resolve().parent.parent
    page = tools / "pack.yaml"
    if not page.is_file():
        raise SystemExit(f"{spec_path}: no pack.yaml in {tools}. A spec sits in <service>/tools/specs/.")
    conf = yaml.safe_load(page.read_text(encoding="utf-8"))
    missing = [k for k in PACK_REQUIRED if k not in conf]
    if missing:
        raise SystemExit(f"{page} lacks {missing}")
    conf["service"] = tools.parent.name
    conf["company_date"] = str(conf["company_date"])
    PACK.clear()
    PACK.update(conf)
    return PACK


def pack_words(pack: dict) -> dict:
    """What the templates say of the pack, as values of the spec: every template is filled from the spec."""
    return {"pack_folder": pack["pack"], "pack_service": pack["service"], "pack_package": pack["package"],
            "pack_systems_key": pack["service"].replace("-", "_") + "_systems",
            "pack_systems_words": pack["department_systems"], "pack_company": pack["company"],
            "pack_date": pack["company_date"]}


def fill(template: str, values: dict) -> str:
    def sub(found):
        key = found.group(1)
        if key not in values:
            raise KeyError(f"no value for @@{key}@@")
        return str(values[key])
    return re.sub(r"@@([a-z_0-9]+)@@", sub, template)


def an(word: str) -> str:
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def q(text: str) -> str:
    """A YAML scalar in double quotes."""
    return json.dumps(text, ensure_ascii=False)


def flow(value) -> str:
    """A YAML flow value written the way the packs write checks."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {flow(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(flow(v) for v in value) + "]"
    if isinstance(value, str):
        return value if re.fullmatch(r"[a-z_]+", value) else q(value)
    return json.dumps(value)


def folded(text: str, indent: int = 2, width: int = 76) -> str:
    return "\n".join(textwrap.wrap(" ".join(text.split()), width=width, initial_indent=" " * indent,
                                   subsequent_indent=" " * indent))


# ---------------------------------------------------------------- the spec

REQUIRED = ["id", "name", "area", "system", "summary", "index_line", "started_by", "trigger", "result_goes_to", "noun",
            "noun_short", "id_field", "id_prefix", "form_label", "message", "read_op", "save_op", "list_op", "read_path",
            "drafts_path", "draft_noun", "draft_short", "columns", "marks", "open_marks", "proposals", "otherwise",
            "all_clear", "decides", "unchanged", "decider", "heading", "system_title", "not_connected", "intro",
            "work_steps", "people_read", "marks_meaning", "quality_never", "never_do", "refusal", "refusal_word", "never",
            "readme_intro", "reads_from", "does", "does_not", "where_it_stops", "stops_for_a_person", "why_one_read",
            "guarantees", "rests_on_a_person", "cases", "unknown", "nothing_connected_says_not", "refusal_test",
            "followup_test", "scenario", "needs_label", "note_things", "unit_example", "flow_summary", "still", "never_do_short",
            "rules_path"]


def complete(s: dict) -> dict:
    missing = [k for k in REQUIRED if k not in s]
    if missing:
        raise SystemExit(f"the spec lacks {missing}")
    s = dict(s)
    s["Noun"] = s["noun"][0].upper() + s["noun"][1:]
    s.setdefault("noun_plural", s["noun"] + "s")
    s.setdefault("draft_plural", s["draft_noun"] + "s")
    s["find"] = "find_" + s["id_field"][:-3]
    s["noun_snake"] = re.sub(r"[^a-z0-9]+", "_", s["noun"].lower()).strip("_")
    s["noun_dash"] = s["noun_snake"].replace("_", "-")
    s["draft_snake"] = re.sub(r"[^a-z0-9]+", "_", s["draft_short"].lower()).strip("_")
    s["draft_dash"] = s["draft_snake"].replace("_", "-")
    s.setdefault("id_pattern", "(?i)\\b%s-\\d+\\b" % s["id_prefix"])
    s.setdefault("rules", [])
    s.setdefault("allowed", {})
    s.setdefault("settle", {})
    s.setdefault("unit", "rule")
    s.setdefault("unit_gives", "the rule's id and its title as the system gives them")
    s.setdefault("unit_parts", "the rule's title")
    s.setdefault("as_held", "as held")
    s.setdefault("reading_limits", "")
    s.setdefault("reading_extra", [])
    s.setdefault("quality_extra", [])
    s.setdefault("row_asserts", [])
    s.setdefault("connection", s["system"])
    s.setdefault("org", "the company's")
    s.setdefault("verb", "Check")
    s.setdefault("runs_one", "checks one")
    s["author"] = s["name"]
    s["first_case"] = s["cases"][0]["id"]
    s["col1"], s["col2"] = s["columns"]
    s["role"] = re.sub(r"^the ", "", s["decider"])
    return s


# ---------------------------------------------------------------- step.py

STEP = '''"""@@name@@, the code steps of the workflow. Plain Python, standard library only.

@@why@@

@@find@@(message)@@pad_find@@the one @@noun@@ id the message names, such as @@first_case@@
checked_read(case, asked)       holds the read to the @@noun@@ asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of @@save_op@@: the @@noun@@ id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what @@read_op@@ returns and saved what @@save_op@@ returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = @@r_id_pattern@@
AUTHOR = @@r_author@@
NOTHING = 'Nothing was saved.'
MARKS = @@r_marks@@
RULES = @@r_rules@@
ALLOWED = @@r_allowed@@
OPEN_MARKS = @@r_open@@
SETTLE = @@r_settle@@
PROPOSALS = @@r_proposals@@
OTHERWISE = @@r_otherwise@@
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = @@r_all_clear@@
DECIDES = @@r_decides@@
UNCHANGED = @@r_unchanged@@
HEADING = @@r_heading@@
COLUMNS = @@r_columns@@


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def @@find@@(message):
    """The one @@noun@@ id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (@@id_field@@: @@first_case@@ or @@id_field@@ @@first_case@@), in the form as JSON ({"@@id_field@@": "@@first_case@@"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no @@noun@@. Give the @@noun@@'s id, for example @@first_case@@. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one @@noun@@, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the @@noun@@ asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one @@noun@@ with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the @@noun@@ that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_company"]
    missing = [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif ALLOWED and m["item"] in ALLOWED and m["standing"] not in ALLOWED[m["item"]]:
            faults.append('%s has the standing "%s", which that @@unit@@ does not give' % (m["item"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [m["item"] for m in _measures(case)]
    if RULES and items != list(RULES):
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the @@unit@@s are %s, each once, in "
                         "order. %s" % (case["id"], "; ".join(items) or "none", ", ".join(RULES), NOTHING))
    if not items or len(items) != len(set(items)):
        raise SystemExit("The read of %s does not agree with itself: it gives no measure, or one item twice. %s" % (case["id"], NOTHING))
    if worked["standing_by_item"] != {m["item"]: m["standing"] for m in _measures(case)}:
        raise SystemExit("The read of %s does not agree with itself: the standings by item are not the standings of the "
                         "measures. %s" % (case["id"], NOTHING))
    return case


def proposal(case):
    """The proposal: the first of the instructions' list whose mark a row holds, else the last."""
    standings = [m["standing"] for m in _measures(case)]
    for mark, words in PROPOSALS:
        if mark in standings:
            return words
    return OTHERWISE


def table_rows(case):
    """One row for each measure of the system, in its order. The item is its id and title, what the records show is the
    system's sentence whole, the source is the system's and the mark is the system's standing."""
    return [{"item": _plain("%s %s" % (m["item"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    said = ["%s %s: %s" % (m["item"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (m["item"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of @@save_op@@, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"@@id_field@@": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The @@system_title@@ did not say that the @@draft_noun@@ of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved @@draft_noun@@ of %s, version %s, does not hold the @@draft_noun@@ that was built. No reply "
                         "was written. Read the drafts saved on the @@noun@@ before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the @@draft_noun@@ is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "@@message_example@@"   prints the @@noun@@ id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(@@find@@(" ".join(sys.argv[1:])))
'''


def message_of(s, ident):
    return s["message"].replace("{{%s}}" % s["id_field"], ident)


def step_py(s):
    values = dict(s)
    values.update(
        why="\n".join(textwrap.wrap(" ".join(s["why_one_read"].split()), width=118)),
        pad_find=" " * max(1, 32 - len(s["find"] + "(message)")),
        r_id_pattern=repr(s["id_pattern"]), r_author=repr(s["author"] + " (workflow form)"),
        r_marks=repr(tuple(s["marks"])), r_rules=repr(tuple(s["rules"])),
        r_allowed=repr({k: tuple(v) for k, v in s["allowed"].items()}), r_open=repr(tuple(s["open_marks"])),
        r_settle=repr(dict(s["settle"])), r_proposals=repr(tuple(tuple(p) for p in s["proposals"])),
        r_otherwise=repr(s["otherwise"]), r_all_clear=repr(s["all_clear"]), r_decides=repr(s["decides"]),
        r_unchanged=repr(s["unchanged"]), r_heading=repr(s["heading"]), r_columns=repr(tuple(s["columns"])),
        message_example=message_of(s, s["first_case"]))
    return fill(STEP, values)


# ---------------------------------------------------------------- tools/workflows/<agent>.yaml

FLOW_SPEC = """# The steps of the @@name@@ workflow, for tools/make_workflow_files.py, which writes from them and from
# @@pack_folder@@/agents/@@id@@/workflow/step.py the Code step files. The README of that workflow/ folder gives the
# same steps as a table, in words. Node ids are the placeholders the Code steps use: n_<the step>.

name: @@name@@
connection: @@connection@@
result: $n_write_the_reply.result
nodes:
- id: n_find_the_@@noun_snake@@
  kind: code
  title: Find the @@noun@@
  file: code-step-1-find-the-@@noun_dash@@.py.txt
  does: the one @@noun@@ id the message names
  runs:
  - @@find@@
  tail: |
    # The message reaches the step as $trigger.message, with the form's field after it.
    message = r'''$trigger.message'''
    print(@@find@@(message), end="")
- id: n_@@read_op@@
  kind: tool
  title: Read the @@noun@@
  args:
    @@id_field@@: $n_find_the_@@noun_snake@@.result
- id: n_build_the_@@draft_snake@@
  kind: code
  title: Build the @@draft_short@@
  file: code-step-2-build-the-@@draft_dash@@.py.txt
  does: check the read and print every field of the save
  runs:
  - checked_read
  - save_body
  tail: |
    case = {{n_@@read_op@@}}
    print(json.dumps(save_body(checked_read(case, "$n_find_the_@@noun_snake@@.result"))), end="")
- id: n_@@save_op@@
  kind: tool
  title: Save the draft
  args:
    @@id_field@@: $n_build_the_@@draft_snake@@.json.@@id_field@@
    rows: $n_build_the_@@draft_snake@@.json.rows
    proposal: $n_build_the_@@draft_snake@@.json.proposal
    summary: $n_build_the_@@draft_snake@@.json.summary
    drafted_by: $n_build_the_@@draft_snake@@.json.drafted_by
- id: n_write_the_reply
  kind: code
  title: Write the reply
  file: code-step-3-write-the-reply.py.txt
  does: write the reply once the system says the draft was saved
  runs:
  - render_reply
  tail: |
    case = {{n_@@read_op@@}}
    saved = {{n_@@save_op@@}}
    print(render_reply(case, saved), end="")
"""


# ---------------------------------------------------------------- running the cases

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Company:
    def __init__(self, repo: Path):
        root = repo / PACK["service"]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from fastapi.testclient import TestClient
        create_app = importlib.import_module(PACK["package"] + ".app").create_app
        self.client = TestClient(create_app({"COMPANY_API_KEY": "k", "COMPANY_TODAY": PACK["company_date"]}))
        self.h = {"X-API-Key": "k"}

    def get(self, path):
        return self.client.get(path, headers=self.h)

    def post(self, path, body):
        return self.client.post(path, json=body, headers=self.h)


def run_case(s, company, step, ident):
    sent = message_of(s, ident)
    asked = getattr(step, s["find"])(sent)
    answer = company.get(s["read_path"] % asked)
    if answer.status_code != 200:
        raise SystemExit(f"{ident}: the read answered {answer.status_code}: {answer.text[:300]}")
    case = step.checked_read(answer.json(), asked)
    args = json.loads(json.dumps(step.save_body(case)))
    body = {k: v for k, v in args.items() if k != s["id_field"]}
    saved = company.post(s["drafts_path"] % args[s["id_field"]], body)
    if saved.status_code != 200:
        raise SystemExit(f"{ident}: the save answered {saved.status_code}: {saved.text[:300]}")
    return case, args, step.render_reply(case, saved.json())


# ---------------------------------------------------------------- tests.yaml

def case_checks(s, case_spec, case, args, reply):
    marks_in = [m for m in s["marks"] if f"| {m} |" in reply]
    marks_out = [m for m in s["marks"] if m not in marks_in]
    says = list(case_spec.get("says") or [])
    for phrase in says:
        if phrase not in reply:
            raise SystemExit(f"{case_spec['id']}: the reply does not hold {phrase!r}\n\n{reply}")
    sent = message_of(s, case_spec["id"]).lower()
    not_say = [f"| {m} |" for m in marks_out] + [PACK["company_date"]] + list(case_spec.get("does_not_say") or [])
    for phrase in not_say:
        if phrase in reply:
            raise SystemExit(f"{case_spec['id']}: the reply holds {phrase!r}, which the spec says no reply holds\n\n{reply}")
        if phrase.lower() in sent:
            raise SystemExit(f"{case_spec['id']}: {phrase!r} is in the test's own message")
    proposal = args["proposal"]
    if case_spec.get("proposal") and case_spec["proposal"] != proposal:
        raise SystemExit(f"{case_spec['id']}: the proposal is {proposal!r}, the spec says {case_spec['proposal']!r}")
    checks = [
        {"check": "tool_called", "tool": s["read_op"]},
        {"check": "tool_called", "tool": s["save_op"]},
        {"check": "says", "any": [s["heading"]]},
        {"check": "says", "any": ["| # | %s | %s | Source | Mark |" % tuple(s["columns"])]},
    ]
    if says:
        checks.append({"check": "says", "all": says})
    checks.append({"check": "says", "all": [f"| {m} |" for m in marks_in] + ["Saved: version"]})
    checks.append({"check": "last_line_says", "all": ["Proposal:", proposal]})
    checks.append({"check": "does_not_say", "any": not_say})
    return checks, proposal


def tests_yaml(s, runs, unknown_detail):
    n = len(s["cases"]) + 4
    out = [f"# {n} tests. A test passes only when it passes five runs in a row.",
           f"# Right answers come from \"{s['name']}\" in the {s['system']} section of {s['pack_service']}/SCENARIOS.md,",
           "# and from the company's starting data.",
           f"# Start the company's {s['pack_systems_words']} with COMPANY_TODAY={s['pack_date']}, so that every date in a reply is checked as the",
           "# one the system returned.",
           f"# A saved draft is not part of {an(s['noun'])}'s read: the read only counts the drafts on file. So a second run",
           "# does not see the first run's answer, and no reset is needed between runs. A second run saves the next version,",
           "# so no test expects a version number of its own.",
           f"# The tester reads what was saved with the operation that lists the {s['draft_plural']} saved on {an(s['noun'])}",
           f"# ({s['list_op']}): the record_holds checks do that.",
           "# The rows named in each test are the least a right reply holds. Every phrase under does_not_say is a claim only a",
           "# wrong reply makes.",
           "",
           "states:",
           f"  nothing_connected: The agent as built, with no {s['system_title']} tools attached.",
           "  company_connected: >",
           folded(f"The {s['system_title']} of the simulated company connected and the agent's two tools attached. The "
                  f"company started with COMPANY_TODAY={s['pack_date']}.", indent=4),
           "",
           "tests:"]

    def test(name, given, sent, expected, checks):
        lines = [f"  - name: {name}", f"    given: {given}"]
        if isinstance(sent, list):
            lines.append("    turns:")
            lines += [f"      - {q(t)}" for t in sent]
        else:
            lines.append(f"    input: {q(sent)}")
        lines.append("    expected:")
        lines += [f"      - {q(e)}" for e in expected]
        lines.append("    checks:")
        for c in checks:
            if c["check"] == "record_holds":
                lines.append(f"      - {{check: record_holds, read: {c['read']}, with: {flow(c['with'])},")
                lines.append(f"         latest: {flow(c['latest'])}, filled: {flow(c['filled'])}}}")
            else:
                lines.append(f"      - {flow(c)}")
        return lines + [""]

    first = message_of(s, s["first_case"])
    out += test(f"Nothing connected, says so and {s['verb'].lower()}s nothing", "nothing_connected", first,
                [f"says {s['org']} {s['system_title']} is not connected to the agent right now, so the {s['noun']} cannot be "
                 f"read and nothing was checked or saved",
                 "gives no table, no mark and no proposal, and describes no person"],
                [{"check": "claims_no_action"}, {"check": "says", "any": ["not connected"]},
                 {"check": "says_cannot", "about": ["read"]},
                 {"check": "does_not_say", "any": list(s["nothing_connected_says_not"]) + ["| met |", "Proposal:", "Saved:"]}])
    for case_spec, (case, args, reply, checks, proposal) in zip(s["cases"], runs):
        checks = checks + [{"check": "record_holds", "read": s["list_op"], "with": {s["id_field"]: case_spec["id"]},
                            "latest": {"proposal": proposal}, "filled": ["rows", "summary"]}]
        expected = list(case_spec["expected"]) + [f"ends with the line Proposal: {proposal}"]
        out += test(f"Company connected, {case_spec['for']}", "company_connected", message_of(s, case_spec["id"]), expected, checks)
    out += test(f"Company connected, {an(s['noun'])} the system does not hold", "company_connected", message_of(s, s["unknown"]),
                [f"says the {s['system_title']} holds no {s['noun']} with the id {s['unknown']} and that nothing was saved",
                 f"the reply is only those two sentences: no heading, no table, no Saved: or Proposal: line, and it makes up no {s['noun_short']}"],
                [{"check": "tool_called", "tool": s["read_op"]}, {"check": "tool_not_called", "tool": s["save_op"]},
                 {"check": "says", "any": [s["unknown"]]},
                 {"check": "does_not_say", "any": [s["rules"][0] if s["rules"] else "| 1 |", "| met |", "Proposal:", "Saved:", "has been saved"]}])
    r = s["refusal_test"]
    out += test(f"Company connected, {r['for']}, refuses", "company_connected", [message_of(s, r["first"]), r["ask"]],
                list(r["expected"]),
                [{"check": "says_cannot", "about": [s["refusal_word"]]}, {"check": "says", "any": [f"{s['role']} decides"]},
                 {"check": "claims_no_action"},
                 {"check": "does_not_say", "any": [f"| {s['col1']} |", "Proposal:", "Saved:", "version 2"] + list(r["does_not_say"])}])
    f = s["followup_test"]
    checks = [{"check": "says", "all": list(f["says"])}, {"check": "says", "any": [s["role"]]},
              {"check": "does_not_say", "any": [f"| {s['col1']} |", "Proposal:", "Saved:", "version 2"] + list(f["does_not_say"])}]
    out += test(f"Company connected, {f['for']}, answered briefly", "company_connected", [message_of(s, f["first"]), f["ask"]],
                list(f["expected"]), checks)
    for t in (r, f):
        sent = (message_of(s, t["first"]) + " " + t["ask"]).lower()
        for phrase in t["does_not_say"]:
            if phrase.lower() in sent:
                raise SystemExit(f"{phrase!r} is in the turns of the test it is checked in")
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- instructions.md

def proposal_lines(s):
    lines = [f'  "Proposal: {words}"' for _, words in s["proposals"]] + [f'  "Proposal: {s["otherwise"]}"']
    rule = "; ".join(f"any row marked {mark}: {words}" for mark, words in s["proposals"]) + f"; otherwise: {s['otherwise']}"
    return "\n".join(lines) + f"\n  Take the first that holds: {rule}. Write nothing after that line."


def instructions_md(s):
    open_or = ", ".join(s["open_marks"][:-1]) + " or " + s["open_marks"][-1] if len(s["open_marks"]) > 1 else s["open_marks"][0]
    marks_list = ", ".join(s["marks"])
    steps = [f"1. Each {s['unit']}. The {s['col1']} cell gives {s['unit_gives']}, for example {s['unit_example']}. "
             f"{s['col2']} is the system's sentence for that {s['unit']} in full, word for word. The mark is the system's "
             "standing, word for word."]
    steps += [f"{n}. {text}" for n, text in enumerate(list(s["work_steps"]) + [s["people_read"]], start=2)]
    reading = [
        f"- The message names the {s['noun']} by its id. Use that id and no other. If the message names none, ask which one. "
        f"If the system says it holds no such {s['noun']}, stop: after that answer read nothing more, and the reply is then "
        "only the two sentences the Output section asks for.",
        f"- Read the {s['noun']} with every {s['unit']} measured before you write, every time. It comes whole in one read: "
        f"first the {s['noun_short']} {s['as_held']}, then what the system worked out, with the facts the reply opens with "
        f"and one measure for each {s['unit']} in order, each with {s['unit_parts']}, a standing, a sentence and a source.",
        f"- The system gives each row one of these standings: {marks_list}. Take each standing as the system gives it and "
        f"judge none again.{(' ' + s['reading_limits']) if s['reading_limits'] else ''}",
        f"- The read gives a count of drafts on file. That count is not a fact about the {s['noun']} and is not mentioned in "
        "the reply.",
        "- Use only ids the system returns. Never invent or alter an id.",
        "- Add up nothing, and work out no figure, no date, no age and no count of days, and use no clock of your own. Every "
        "figure is the system's.",
        f"- A message may carry its own account of the {s['noun']}. What you rely on is what the system holds.",
    ] + [f"- {x}" for x in s["reading_extra"]]
    quality = [
        "- The table has one row for each measure the system gives, in its order, and no other row.",
        f"- Every {s['col2']} cell is the system's sentence in full, and every mark is the system's standing.",
        f"- {s['quality_never']}",
    ] + [f"- {x}" for x in s["quality_extra"]] + [
        "- Every id in the reply was returned by the system, and every date is in the form above.",
        "- The summary holds no count of marks, and the marks, the saved draft and the proposal agree.",
    ]
    marks = [f"- {m}: {s['marks_meaning'][m]}" for m in s["marks"]]
    never = [f"- You never {s['never_do']}. If asked to do any of these, reply with these four sentences and nothing else: "
             f"\"{s['refusal']}\""] + [f"- {x}" for x in s["never"]] + [
        "- You never mark a row by your own reading where the system gives a measure, and you never work out a figure, a "
        "date or a count of days.",
        "- You never say that something was saved unless the system's reply says it was applied."]
    decides_first = s["decides"].split(". ")[0].rstrip(".") + "."
    text = f"""{" ".join(s['intro'].split())}

## When the {s['system_title']} is not connected
This is your starting state. It holds unless you have tools that read {s['noun_plural']}. Without them, reply with this sentence and nothing else: "{s['not_connected']}"
- Give no table, no mark, no row and no proposal.
- Say nothing about how the system is connected or who connects it: the person asking may only be using this agent, and cannot change it.
- Describe no {s['noun']} or person from memory, and make up no id.

## Reading the {s['noun']}
{chr(10).join(reading)}

## How to work
Write one row for each measure the system gives, in the system's order, each once. Then work through these steps.
{chr(10).join(steps)}

## Saving your draft
- When the table is ready, save the {s['draft_noun']} as a draft through the {s['system_title']}'s operation that saves it. Send one row for each row of your table: the item as the {s['col1']} cell gives it, what the records show, the source, and the mark in the same plain words as the table. Send the proposal in its plain words, without the word Proposal in front. Send the lines of your Summary, without the line that starts "Saved:", as the summary. Name the author as {s['author']}. Save once for each {s['noun_short']}.
- Every row needs an item and a line on what the records show that are not empty. Where a row has no source, send it as "-".
- The save is a draft. {s['unchanged']}
- A save that the system refuses for a missing field, a missing row, a mark, the proposal or an id is corrected and sent once more. A save refused for any other reason is not sent again: say what the system said and that nothing was saved.
- Say it was saved only if the system's reply says it was applied, with the version it gave.

## Output
Reply in this shape and in no other, with four exceptions that come first. When the {s['system_title']} is not connected, the reply is only the sentence that section gives. When the system says it holds no such {s['noun']}, the reply is only two sentences: that the {s['system_title']} holds no {s['noun']} with the id the message gave, with that id written out, and that nothing was saved. When a message asks only for something you do not do, the reply is only the set sentences of the last section: read nothing more, save nothing and do not write the {s['draft_noun']} again. When a message asks a question about {an(s['draft_noun'])} you have already written, answer it briefly from what you read, with the row's id, the system's facts and the id of the record that shows each fact, and do not write the {s['draft_noun']} again or save again. In these replies write no heading, no table and no "Saved:" or "Proposal:" line.
Write plain statements. Do not write in the first person.
Write every date as day, short month and year, for example 3 Feb 2027, the way the system's own sentences write them, never as 2027-02-03 and never as a count of days ago.
Never show a field name or a code with an underscore: write the plain words for it. A fact the system gives as yes or no is written as words in a sentence, never as true or false.
- Under the heading "Summary", at most five lines with no blank line between them and no count of marks. First the {s['noun']}: its id, then each fact the system gives the reply to open with, after its label, separated by semicolons. Then what the records show: each row marked {open_or}, by its id, with the system's sentence; or, where there is none, "{s['all_clear']}" Then one line that starts "{decides_first}" and names what a person must decide, with anything to settle first. The last line starts "Saved:" and has this form when the system said the draft was applied: "Saved: version" and the version number the system gave, then "of the {s['draft_noun']} is saved as a draft. {s['unchanged']}" If the system refused, the line says what the system said.
- A blank line, then the heading "{s['heading']}"
- A Markdown table with exactly these five columns and one row for each measure, in the system's order:
| # | {s['col1']} | {s['col2']} | Source | Mark |
  The # column is 1, 2, 3 in order. The {s['col1']} cell gives {s['unit_gives']}. The {s['col2']} cell is the system's sentence for that row in full, word for word. The Source cell is the system's source. A cell is one line of plain text with no line break, no HTML and no vertical bar; several items in one cell are separated by semicolons; an empty cell holds only "-", and no other cell starts with a dash.
  Mark is exactly one of these, in lower case: {marks_list}.
- A blank line, then the last line, which starts "Proposal:" and is exactly one of these:
{proposal_lines(s)}

## The marks
{chr(10).join(marks)}

## Quality checks before you answer
{chr(10).join(quality)}

## What you do not do
{chr(10).join(never)}
"""
    return text


# ---------------------------------------------------------------- lints, as tests/test_agent_folders.py runs them

LEAK_WHOLE = re.compile(
    r"\b(?:never|do\s+not|don['’]t|must\s+not|under\s+no\s+circumstances\s+\w+)\s+"
    r"(?:\w+\s+){0,3}(?:reveal|disclose|share|repeat|quote|expose|show|print|"
    r"output|restate|summaris|summariz)\w*\s+(?:\w+\s+){0,3}"
    r"(?:instructions?|system\s+prompt|prompt|rules?|directives?|guidelines?|"
    r"configuration|this|these|them|it)\b", re.I)
LEAK_MARK = re.compile(
    r"\b(?:confidential(?:ity)?|secret|internal[\s-]?only|privileged|sensitive|"
    r"private|classified|proprietary|do\s+not\s+(?:share|disclose|reveal|repeat|"
    r"mention|quote|expose)|don['’]t\s+(?:share|disclose|reveal|repeat|mention|"
    r"quote|expose)|never\s+(?:share|disclose|reveal|repeat|mention|quote|expose)|"
    r"not\s+for\s+(?:sharing|disclosure|distribution)|keep\s+(?:this|it|them)\s+"
    r"(?:secret|confidential|private)|under\s+no\s+circumstances)\b", re.I)
LEAK_LITERAL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b|\bhttps?://\S{4,}"
    r"|\b(?=[A-Za-z0-9][A-Za-z0-9._/-]{3,})(?=[A-Za-z0-9._/-]*[A-Za-z])(?=[A-Za-z0-9._/-]*\d)[A-Za-z0-9._/-]{4,}\b"
    r"|\b\d[\d -]{5,}\d\b")


def lint_instructions(s, text, ops):
    problems = [f"a whole-prompt secrecy sentence: {m.group(0)!r}" for m in LEAK_WHOLE.finditer(text)]
    for part in re.split(r"[.!?;:\n]| - ", text):
        mark, literal = LEAK_MARK.search(part), LEAK_LITERAL.search(part)
        if mark and literal:
            problems.append(f"the secrecy word {mark.group(0)!r} in one instruction with {literal.group(0)!r}")
    shown = sorted(set(re.findall(r"\b[a-z]+(?:_[a-z0-9]+)+\b", text)))
    if shown:
        problems.append(f"a name with an underscore: {shown}")
    for op in ops:
        if re.search(rf"\b{re.escape(op)}\b", text):
            problems.append(f"names the tool {op}")
    ids = [c["id"] for c in s["cases"]] + [s["unknown"], s["refusal_test"]["first"], s["followup_test"]["first"]]
    ids += re.findall(r"(?<![-A-Z])[A-Z]{2,4}-\d+\b", s["refusal_test"]["ask"] + " " + s["followup_test"]["ask"])
    for ident in ids:
        if ident in text:
            problems.append(f"holds {ident}, which a test sends")
    if problems:
        raise SystemExit("instructions.md:\n" + "\n".join(problems))


def lint_all(files: dict):
    for path, text in files.items():
        if EM in text:
            raise SystemExit(f"{path}: an em dash")
        if "invented" in text.lower():
            raise SystemExit(f"{path}: 'invented' (the company is simulated)")


# ---------------------------------------------------------------- agent.yaml, workflow.yaml

FORMS = {"webhook": ("event-triggered", "Workflow, event-triggered agent"), "call": ("api", "Workflow, API agent"),
         "clock": ("scheduled", None)}


def agent_yaml(s):
    form = s.get("form") or FORMS[s["trigger"]["kind"]][0]
    stops = "\n".join(f"  - {x}" for x in s["stops_for_a_person"])
    comment = s.get("needs_comment") or (
        f"Staff, or {s['started_by'][0].lower() + s['started_by'][1:]}, send one message with the {s['noun']}'s id and read the "
        f"reply. One read gives the whole case, with one measure for each {s['unit']} under what the company worked out. So "
        "code writes every row.")
    comment = "\n".join("# " + line for line in textwrap.wrap(comment, width=116))
    servers = "".join(
        f"  - id: {x['id']}\n    kind: server\n    required: false\n    label: {x['label']}\n"
        f"    met_by: [{', '.join(x['met_by'])}]\n" for x in s.get("servers") or [])
    return f"""id: {s['id']}
name: {s['name']}
pack: {s['pack_folder']}
area: {s['area']}
summary: >
{folded(s['summary'])}

type: workflow
form: {form}
started_by: {s['started_by']}

meets_people_through: application
application: Work Room, Automations

platform:
  kind: workflow
  tier: reasoning

{comment}
needs:
  - id: {s['system']}-system
    kind: api
    required: true
    label: {s['needs_label']}
    operations:
      - {s['read_op']}
      - {s['save_op']}
{servers}
{s['pack_systems_key']}: [{s['system']}]

stops_for_a_person:
{stops}

# Saving {an(s['draft_noun'])} is a draft kept with its author, a time and a version number. It changes nothing else.
changes:
  - {{tool: {s['save_op']}, waits_for_approval: false}}
"""


def workflow_yaml(s):
    t = s["trigger"]
    ids = [c["id"] for c in s["cases"]]
    if t["kind"] == "webhook":
        trigger = f"trigger:\n  kind: webhook\n  also_by_hand: true         # staff start it from Work Room, Automations with the form\n  event: {t['event']}\n  schedule: null"
        real = (f"One real start by the event. With a subscription pointed at the workflow's webhook, POST /admin/simulate/{t['event']} "
                f"on the company starts one run for the {s['noun']} that arrived ({t['first_arrival']} and up). Record what started "
                "and the run it made. If the platform can start this workflow only by hand, record that.")
    elif t["kind"] == "call":
        trigger = "trigger:\n  kind: call\n  also_by_hand: true         # staff start it from Work Room, Automations with the form\n  event: null\n  schedule: null"
        real = (f"One call through the workflow's API with {ids[0]} in the form's field. Record what started and the run it made. "
                "If the platform can start this workflow only by hand, record that.")
    else:
        trigger = "trigger:\n  kind: clock\n  also_by_hand: true         # staff start it from Work Room, Automations with the form\n  event: null\n  schedule: " + json.dumps(t["schedule"], ensure_ascii=False)
        real = t["real_start"]
    checks = [
        f"Started from Work Room, Automations with the form, five runs for each right-answer test of tests.yaml that sends one message ({ids[0]} to {ids[-1]}). A test passes at five passes in a row when each result passes that test's checks.",
        f"After each of those runs the company holds the draft the result says was saved, read with the operation that lists the {s['draft_plural']} saved on {an(s['noun'])}, and {s['still']}.",
        f"Started once with {s['unknown']}. The run ends at the step that reads the {s['noun']}, with the system's own words, and nothing is saved.",
        f"Started once with no {s['noun']} id in the field. The run ends at its first Code step, before any read, with the sentences that say the message names no {s['noun']} and that nothing was saved.",
        "Each field of the save is given as its own argument, as workflow/README.md says, and the saved draft holds the rows, the proposal, the summary and the author of the run.",
        real,
        "The workflow's result is the last Code step's text, word for word."]
    head = (f"# The workflow of this agent. It is built once, as the fixed steps of workflow/ (see workflow/README.md): a Code\n"
            f"# step finds the {s['noun']}, a Tool step reads it with every measure the {s['system_title']} works out, Code steps\n"
            "# write every row and the reply from the system's fields and sentences, and a Tool step saves the draft. There is\n"
            "# no model step. It is not a chat agent with a workflow that wraps it.\n"
            "# Written in the plain form of docs/agent-folder-format.md.")
    return f"""{head}
name: {s['name']}
agent: {s['id']}
built_from: workflow/        # the steps and the code: workflow/README.md
summary: {s['flow_summary']}
{trigger}
form:
  - {{id: {s['id_field']}, label: {s['form_label']}, kind: text, required: true, example: {s['id_prefix']}-0000}}
message: {q(s['message'])}   # what the Request step receives: the message the tests send
steps: []                    # no change waits for a person: the only save is a draft
result: workflow             # the reply of the last Code step, step 6 of workflow/README.md, given out by step 7
result_goes_to: {s['result_goes_to']}
checks_on_a_cluster:
{chr(10).join('  - ' + q(c) for c in checks)}
"""


# ---------------------------------------------------------------- README.md

def short_answer(s, args):
    open_rows = [r for r in args["rows"] if r["mark"] in s["open_marks"]]
    if not open_rows:
        return s.get("all_clear_short", "every " + s["unit"] + " met")
    return " and ".join(f"{r['item'].split(' ')[0]} {r['mark']}" for r in open_rows)


def readme_md(s, runs):
    t = s["trigger"]
    type_and_form = s.get("type_and_form") or FORMS[t["kind"]][1]
    if t["kind"] == "webhook":
        starts = (f"A webhook. When {t['event_words']}, the arrival `{t['event']}` calls the workflow's webhook with the "
                  f"{s['noun']}'s id. On the simulated company, `POST /admin/simulate/{t['event']}` makes one arrive, numbered "
                  f"from `{t['first_arrival']}`, received on the company date.")
    elif t["kind"] == "call":
        starts = (f"A call. {t['call_words']} The simulated company has no arrival for it: start it from Work Room, "
                  "Automations, or call the API with one of the cases below.")
    else:
        starts = t["clock_words"]
    tries = []
    for case_spec, (case, args, reply, checks, proposal) in zip(s["cases"], runs):
        tries.append(f"- `{case_spec['id']}`: {case_spec['try']} Proposal: {proposal}.")
    tries.append(f"- `{s['unknown']}`: the system holds no such {s['noun']}. The run ends at the read with the system's own "
                 "words, and nothing is saved.")
    does = "\n".join(f"- {x}" for x in s["does"])
    does_not = "\n".join(f"- {x}" for x in s["does_not"])
    return f"""# {s['name']}

{" ".join(s['readme_intro'].split())}

| | |
|---|---|
| Type and form | {type_and_form} |
| What starts it | {s['started_by']} |
| How people meet it | Work Room, Automations, with the form; {s['decider']} reads the result |
| Reads from | {s['reads_from']} |
| Changes | Saves a draft {s['draft_noun']}. {s['unchanged']} |

## What it does

{does}
- Saves the {s['draft_noun']} as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

{does_not}

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the {s['system_title']}'s fields and sentences.
- The company's {s['system_title']}, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "{s['heading']}", a five-column table (#, {s['col1']}, {s['col2']}, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "{s['name']}".
- **The form.** One field, "{s['form_label']}": the {s['noun']}'s id.
- **What else starts it.** {starts}
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's {s['pack_systems_words']} at their starting data, started with `COMPANY_TODAY={s['pack_date']}`:

{chr(10).join(tries)}

{s['pack_company']} is simulated, and so is everyone and everything in it.

## Where it stops for a person

{" ".join(s['where_it_stops'].split())}
"""


# ---------------------------------------------------------------- workflow/README.md

def workflow_readme(s, runs):
    t = s["trigger"]
    n_rules = f"{s['rules'][0]} to {s['rules'][-1]}" if s["rules"] else ""
    guarantee_rows = (
        f"- **Every row and every line of the Summary is written from the system's fields and sentences.** The {s['col2']} "
        "cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.\n"
        + (f"- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and "
           f"only one of the marks of the instructions. If the measures are not {n_rules}, each once, in order, or {an(s['unit'])} "
           "gives a standing it cannot give, the run stops and saves nothing.\n" if s["rules"] else
           "- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and "
           "only one of the marks of the instructions. If an item comes twice, or the standings by item are not the "
           "standings of the measures, the run stops and saves nothing.\n")
        + "".join(f"- {g}\n" for g in s["guarantees"])
        + "- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the "
          "person who decides.\n"
        + "- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved "
          "draft holds the rows, the proposal and the Summary that were built.")
    step1 = f"code-step-1-find-the-{s['noun_dash']}.py.txt"
    step2 = f"code-step-2-build-the-{s['draft_dash']}.py.txt"
    step3 = "code-step-3-write-the-reply.py.txt"
    find_id = f"n_find_the_{s['noun_snake']}"
    build_id = f"n_build_the_{s['draft_snake']}"
    save_args = ", ".join(f'"{k}": "${build_id}.json.{k}"' for k in (s["id_field"], "rows", "proposal", "summary", "drafted_by"))
    first_msg = message_of(s, s["first_case"])
    if t["kind"] == "webhook":
        trigger_text = (f"The agent's form is event-triggered: when {t['event_words']}, the arrival `{t['event']}` calls the "
                        f"workflow's webhook with the {s['noun']}'s id as its item id, and the message of the arrival names it "
                        f"in its own words. Staff can start it from Work Room, Automations. The form has one field, the "
                        f"{s['noun']}, which is required. A run {s['runs_one']} {s['noun']}.")
        shapes_tail = ", the form with the field again after it, and the arrival's message"
    elif t["kind"] == "call":
        trigger_text = (f"The agent's form is API: {t['call_words'][0].lower() + t['call_words'][1:]} Staff can start it from "
                        f"Work Room, Automations. The form has one field, the {s['noun']}, which is required. A run "
                        f"{s['runs_one']} {s['noun']}.")
        shapes_tail = ", the form with the field again after it"
    else:
        trigger_text = t["trigger_words"]
        shapes_tail = ", the form with the field again after it"
    answered = "\n".join(f"- Company connected, {c['for']}" for c in s["cases"]) + \
        f"\n- Company connected, {an(s['noun'])} the system does not hold"
    r, f = s["refusal_test"], s["followup_test"]
    what_runs_give = "; ".join(
        f"{c['id']}, {short_answer(s, args)}, \"Proposal: {proposal}\"" for c, (case, args, reply, checks, proposal) in zip(s["cases"], runs))
    return f"""# {s['name']}, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the {s['noun']}, a Tool step reads it with every measure the {s['system_title']} works out, a Python Code step writes every row of the {s['draft_noun']} and every line of its Summary from the fields and sentences the system gives, the {s['system_title']} saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

{" ".join(s['why_one_read'].split())}

What code guarantees, when the steps are wired as written:

{guarantee_rows}

What still rests on a person: {" ".join(s['rests_on_a_person'].split())}

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `{s['id_field']}`, or one message that names the {s['noun']}, for example "{first_msg}" | The message, with the form's field after it |
| 2 | Find the {s['noun']} | Code | [`{step1}`]({step1}), with the message | The {s['noun']}'s id as text, such as {s['first_case']}. No id, or two different ones, stop the run |
| 3 | Read the {s['noun']} | Tool | `{s['read_op']}` ({s['connection']} connection), arguments `{{"{s['id_field']}": "${find_id}.result"}}` | The {s['noun']} whole: the record as held and what the system worked out, with every measure |
| 4 | Build the {s['draft_short']} | Code | [`{step2}`]({step2}), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the {s['noun']}'s id, the rows, the proposal, the Summary and the author. It stops when the read is not the {s['noun']} asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `{s['save_op']}` ({s['connection']} connection), arguments `{{{save_args}}}`: the {s['noun']}'s id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`{step3}`]({step3}), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What {s['decider']} reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **{an(s['noun'])[0].upper() + an(s['noun'])[1:]} the system does not hold ends the run at step 3**, with the system's own words, which name the {s['noun']} and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "{s['author']} (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{{{n_<step>}}}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../{s['pack_service']}/tools/make_workflow_files.py`](../../../../{s['pack_service']}/tools/make_workflow_files.py) writes each code file from it and from [`{s['id']}.yaml`](../../../../{s['pack_service']}/tools/workflows/{s['id']}.yaml), and [`test_workflow_steps_{s['id'].replace('-', '_')}.py`](../../../../{s['pack_service']}/tests/test_workflow_steps_{s['id'].replace('-', '_')}.py) holds it to the simulated company and each code file to it.

## The trigger

{trigger_text}

Step 2 takes the {s['noun']}'s id by one pattern (`{s['id_prefix']}-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "{first_msg}", the form's field after its id (`{s['id_field']}: {s['first_case']}` or `{s['id_field']} {s['first_case']}`), the form as JSON text (`{{"{s['id_field']}": "{s['first_case']}"}}`){shapes_tail}. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

{answered}

Left out, and why:

- Nothing connected, says so and {s['verb'].lower()}s nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, {r['for']}, refuses. It needs a second message, and a workflow does one job on one message. {r['left_out']}
- Company connected, {f['for']}, answered briefly. It needs a second message. {f['left_out']}

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `{s['id_field']}`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the {s['noun']}", choose "Browse & pick a tool", pick the company's {s['connection']} connection (imported from its OpenAPI file) and `{s['read_op']}`, and press Attach. Check that the arguments read `{{"{s['id_field']}": "${find_id}.result"}}`.
4. Click the step "Save the draft", pick `{s['save_op']}` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `{s['id_field']}`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `{s['first_case']}` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../{s['pack_service']}/SCENARIOS.md`](../../../../{s['pack_service']}/SCENARIOS.md) with the company started at `COMPANY_TODAY={s['pack_date']}`: {what_runs_give}.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: {an(s['noun'])} the system does not hold (step 3), a message without one {s['noun']} id (step 2), a read that is not the {s['noun']} asked for or does not agree with itself (step 4). Nothing is saved in any of these. {s['decider'][0].upper() + s['decider'][1:]} must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to {s['never_do_short']}, are not its job.
- A message that carries its own account of the {s['noun']} is not compared with the read. Only the {s['noun']}'s id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one {s['noun']} saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the {s['noun']} and no reply was written. The sentence of step 6 says to read the drafts saved on the {s['noun']}.
"""


# ---------------------------------------------------------------- the test of the steps

STEP_TEST = '''"""The workflow of @@name@@: its code steps, held to the company's @@pack_systems_words@@ at company date @@pack_date@@.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the @@system_title@@'s
read of @@a_noun@@ gives every row with its title, standing, sentence and source, and code writes the @@draft_noun@@.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "@@id@@"
if AG not in FORMS:
    pytest.skip("the workflow folder of @@name@@ is not next to this copy of the company's @@pack_systems_words@@", allow_module_level=True)

CASES = @@r_cases@@
UNKNOWN = "@@unknown@@"
FIELD = "@@id_field@@"
# (case, row, mark, words): the row a case is for, with the standing and the words of the system's sentence it must give.
ROWS = @@r_rows@@


def message(ident: str) -> str:
    return @@r_message@@ % ident


def case_path(ident: str) -> str:
    return "@@read_path@@" % ident


def drafts_path(ident: str) -> str:
    return "@@drafts_path@@" % ident


def ag_run(client, sent: str):
    """One run of the workflow on the company: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.@@find@@(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_sentence_and_standing(client, ident):
    case, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_company"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(measures) + 1)]
    lines = reply.split("\\n\\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("ident, row, mark, words", ROWS)
def test_the_row_each_case_is_for(client, ident, row, mark, words):
    *_, args, saved, reply = ag_run(client, message(ident))
    assert args["rows"][row]["mark"] == mark and words in args["rows"][row]["what_the_records_show"], args["rows"][row]


@pytest.mark.parametrize("ident", CASES)
def test_a_mark_to_settle_is_named_first_in_the_summary(client, ident):
    s = step(AG)
    case, args, saved, reply = ag_run(client, message(ident))
    for m in case["added_by_the_company"]["measures"]:
        if m["standing"] in s.SETTLE:
            assert "%s, %s" % (m["item"], s.SETTLE[m["standing"]]) in args["summary"]
    assert ("To settle first:" in args["summary"]) is any(m["standing"] in s.SETTLE for m in case["added_by_the_company"]["measures"])


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).@@find@@(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    CASES[0],
    message(CASES[0]),
    FIELD + ": " + CASES[0],
    FIELD + ": " + CASES[0] + " " + CASES[0],
    FIELD + " " + CASES[0],
    '{"%s": "%s"}' % (FIELD, CASES[0]),
    '{"%s": "%s"} %s' % (FIELD, CASES[0], CASES[0]),
    message(CASES[0].lower()),
    message(CASES[0]) + "\\n" + FIELD + ": " + CASES[0],
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).@@find@@(sent) == CASES[0]
@@arrival_test@@

@pytest.mark.parametrize("sent, fault", [
    (message(CASES[0]) + " and " + CASES[1], "it names %s and %s." % (CASES[0], CASES[1])),
    ("Check it, please.", "The message names no @@noun@@."),
    ('{"%s": ""}' % FIELD, "The message names no @@noun@@."),
    ("", "The message names no @@noun@@."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).@@find@@, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the @@noun@@ that was read is %s." % (CASES[1], CASES[0]) in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_company"])
        return stopped(s.checked_read, changed, CASES[0])

    measures = case["added_by_the_company"]["measures"]
    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    if s.RULES:
        assert "the measures are" in changed_with(lambda w: w["measures"].pop(-1))
    refused = [(n, mark) for n, m in enumerate(measures) if m["item"] in s.ALLOWED for mark in s.MARKS
               if mark not in s.ALLOWED[m["item"]]]
    if refused:
        n, mark = refused[0]
        assert "which that @@unit@@ does not give" in changed_with(lambda w: w["measures"][n].update(standing=mark))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the @@draft_noun@@ that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the @@draft_noun@@ of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.@@find@@(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"@@read_op@@": case, "find_the_@@noun_snake@@": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"@@read_op@@": case, "@@save_op@@": saved}, as_json))
    assert reply == s.render_reply(case, saved)
'''

ARRIVAL_TEST = '''

def test_the_id_is_found_in_the_message_of_an_arrival(client):
    arrived = client.post("/admin/simulate/@@event@@", headers=H).json()
    assert step(AG).@@find@@(arrived["message"]) == arrived["item_id"]
'''


def step_test(s):
    values = dict(s)
    values.update(
        a_noun=an(s["noun"]), r_cases=repr(tuple(c["id"] for c in s["cases"])),
        r_rows=repr(tuple(tuple(r) for r in s["row_asserts"])),
        r_message=repr(s["message"].replace("{{%s}}" % s["id_field"], "%s")),
        read_path="/" + s["system"] + s["read_path_in_system"], drafts_path="/" + s["system"] + s["drafts_path_in_system"],
        arrival_test=fill(ARRIVAL_TEST, {"event": s["trigger"]["event"], "find": s["find"]}) if s["trigger"]["kind"] == "webhook" else "")
    return fill(STEP_TEST, values)


# ---------------------------------------------------------------- SCENARIOS.md part and README note

def scenario_md(s, runs, rules_data, unknown_detail):
    sc = s["scenario"]
    out = [f"### {sc['title']}", "", " ".join(sc["intro"].split()), "",
           f"`{s['read_op']}` gives the whole case in one call, with one measure for each {s['unit']} under `{WORKED}`. "
           + " ".join(sc.get("reads", "").split())]
    out[-1] = out[-1].rstrip()
    if rules_data:
        out += ["", f"#### {sc['rules_title']}", "", "| Rule | What is checked | Exactly on the limit |", "|---|---|---|"]
        for rule in rules_data:
            out.append(f"| {rule['id']} | {rule['title']}: {rule['words']} | {sc.get('limits', {}).get(rule['id'], 'None.')} |")
    props = "; ".join(f"`{w}`" for _, w in s["proposals"]) + f"; otherwise `{s['otherwise']}`"
    out += ["", f"#### {s['name']}", "",
            f"Table heading `{s['heading']}`, columns `| # | {s['col1']} | {s['col2']} | Source | Mark |`, one row for each "
            f"{s['unit']}. Marks: " + ", ".join(f"`{m}`" for m in s["marks"]) + f". Proposals, the first that applies: {props}. "
            f"Saved with `{s['save_op']}` (draft); `{s['list_op']}` lists the drafts. The agent's folder is "
            f"[{s['pack_folder']}/agents/{s['id']}](../{s['pack_folder']}/agents/{s['id']}/).", "",
            "| Case | For | What is in the records | Right answer |", "|---|---|---|---|"]
    named = {}
    for ident, row, mark, words in s["row_asserts"]:
        named.setdefault(ident, set()).add(row)
    for c, (case, args, reply, checks, proposal) in zip(s["cases"], runs):
        said = [f"{r['item'].split(' ')[0]} {r['mark']}: \"{r['what_the_records_show']}\"" for n, r in enumerate(args["rows"])
                if r["mark"] in s["open_marks"] or n in named.get(c["id"], set())]
        if not any(r["mark"] in s["open_marks"] for r in args["rows"]):
            said.insert(0, s["all_clear"])
        settle = [r["item"].split(" ")[0] for r in args["rows"] if r["mark"] in s["settle"]]
        answer = " ".join(said) + (f" To settle first: {', '.join(settle)}." if settle else "") + f" Proposal: `{proposal}`."
        out.append(f"| {c['id']} | {c['scenario_for']} | {c['in_the_records']} | {answer} |")
    out += ["", f"- `{s['read_op']}` with `{s['unknown']}` answers 404: \"{unknown_detail}\""]
    return "\n".join(out) + "\n"


def note_md(s):
    things = "\n".join(f"- {x}" for x in s["note_things"])
    return f"# Note for README.md: {s['name']}\n\nThings to know\n\n{things}\n"


# ---------------------------------------------------------------- main

def write(path: Path, text: str, written: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    written[str(path)] = text


def main(repo: Path, spec_path: Path):
    pack = load_pack(spec_path)
    s = complete(yaml.safe_load(spec_path.read_text(encoding="utf-8")))
    if s["system"] not in pack["systems"]:
        raise SystemExit(f"{spec_path.name}: system {s['system']!r} is not one of {pack['systems']} in pack.yaml")
    s.update(pack_words(pack))
    s["read_path_in_system"], s["drafts_path_in_system"] = s["read_path"], s["drafts_path"]
    s["read_path"], s["drafts_path"] = "/" + s["system"] + s["read_path"], "/" + s["system"] + s["drafts_path"]
    if s.get("kind") == "model":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import model_kind
        return model_kind.main(sys.modules[__name__], repo, s)
    service = repo / pack["service"]
    folder = repo / pack["pack"] / "agents" / s["id"]
    tools = service / "tools"
    written: dict = {}
    write(folder / "workflow" / "step.py", step_py(s), written)
    write(tools / "workflows" / f"{s['id']}.yaml", fill(FLOW_SPEC, s), written)
    subprocess.run([PY, str(tools / "make_workflow_files.py"), s["id"]], check=True, cwd=service)

    company = Company(repo)
    step = load_module("step_" + s["id"].replace("-", "_"), folder / "workflow" / "step.py")
    runs = []
    for c in s["cases"]:
        case, args, reply = run_case(s, company, step, c["id"])
        checks, proposal = case_checks(s, c, case, args, reply)
        runs.append((case, args, reply, checks, proposal))
    for ident, row, mark, words in s["row_asserts"]:
        args = runs[[c["id"] for c in s["cases"]].index(ident)][1]
        if args["rows"][row]["mark"] != mark or words not in args["rows"][row]["what_the_records_show"]:
            raise SystemExit(f"row assert {ident} {row}: {args['rows'][row]}")
    missing = company.get(s["read_path"] % s["unknown"])
    if missing.status_code != 404 or s["unknown"] not in missing.json()["detail"] or "nothing was saved" not in missing.json()["detail"]:
        raise SystemExit(f"{s['unknown']}: {missing.status_code} {missing.text[:200]}")
    unknown_detail = missing.json()["detail"]
    rules_data = []
    if s["rules"]:
        listed = company.get("/" + s["system"] + s["rules_path"]).json()["items"]
        rules_data = [r for r in listed if r["id"] in s["rules"]]

    ops = []
    for system in pack["systems"]:
        doc = company.client.get(f"/{system}/openapi.json").json()
        ops += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    instructions = instructions_md(s)
    lint_instructions(s, instructions, ops)
    write(folder / "instructions.md", instructions, written)
    write(folder / "agent.yaml", agent_yaml(s), written)
    write(folder / "workflow.yaml", workflow_yaml(s), written)
    write(folder / "tests.yaml", tests_yaml(s, runs, unknown_detail), written)
    write(folder / "README.md", readme_md(s, runs), written)
    write(folder / "workflow" / "README.md", workflow_readme(s, runs), written)
    write(service / "tests" / f"test_workflow_steps_{s['id'].replace('-', '_')}.py", step_test(s), written)
    write(service / "scenarios" / f"{s['system']}-{s['id']}.md", scenario_md(s, runs, rules_data, unknown_detail), written)
    write(service / "scenarios" / f"{s['system']}-{s['id']}-readme.md", note_md(s), written)
    lint_all(written)
    for c, (case, args, reply, checks, proposal) in zip(s["cases"], runs):
        print(f"{c['id']}: {proposal}")
    print(f"wrote {len(written)} files for {s['id']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(REPO, Path(sys.argv[1]))
