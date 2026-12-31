"""Write the pages that count and list the agents, from the agent folders themselves.

    python tools/catalog_index/write_index.py            write the pages
    python tools/catalog_index/write_index.py --check    change nothing; fail when a page is not what the script writes

Two things are written:

  docs/all-agents.md   every agent in the repository: its name, its area, one sentence and its type and form
  README.md            the part of the front page between the two catalog-index markers: the opening, the table
                       "Find an agent", "Start here" and the questions, with every figure counted from the folders

The words of the front page are in front-page.template.md beside this script. The packs, their order, the simulated
company each is built against and the agents the front page names for each are in packs.yaml.

The check also reads the first heading and the first sentence of every pack's README.md, which state how many agents
the pack holds, and fails when they state another number than the folders hold. A pack written in another language
(language in packs.yaml) states the count in its own language in the heading and in its first sentence, after an
English summary that states it in English.

A pack is of one of three groups: an industry, a department, or a language (agents written natively in one language
for the companies of one country, across departments).

The script needs PyYAML and nothing else.
"""
import difflib
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
START = "<!-- catalog-index:start (written by tools/catalog_index/write_index.py; edit tools/catalog_index/front-page.template.md, not this part) -->"
END = "<!-- catalog-index:end -->"
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
         "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
TYPES = {"workflow": "Workflow", "conversational": "Conversational", "autonomous": "Autonomous", "multi-agent": "Multi-agent"}
FORMS = {"api": "API", "by hand": "started by hand", "autonomous": ""}


def number(n: int) -> str:
    if n < len(WORDS):
        return WORDS[n]
    if n < 100:
        return TENS[n // 10] + ("-" + WORDS[n % 10] if n % 10 else "")
    return str(n)


def thousands(n: int) -> str:
    return f"{n:,}"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def load(path: Path):
    return yaml.load(read(path), Loader=LOADER) or {}


CJK = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def first_sentence(summary: str) -> str:
    text = " ".join((summary or "").split())
    if CJK.search(text):  # a summary written in Chinese ends its sentences with 。！？ and puts no space after them
        one = re.split(r"(?<=[。！？])", text)[0]
        return one.replace("|", "/")
    parts = re.split(r"(?<=[.!?])\s+", text)
    one = parts[0] if parts else text
    if len(one) < 60 and len(parts) > 1:  # a lead-in such as "For a member of staff on a call." needs the sentence after it
        one = one + " " + parts[1]
    if len(one) > 240:  # a long sentence that lists its findings after a colon is cut at the colon
        colon = one.find(":", 60)
        if colon != -1:
            one = one[:colon] + "."
    return one.replace("|", "/")


def type_and_form(agent: dict) -> str:
    kind = TYPES.get(agent.get("type"), str(agent.get("type")))
    form = FORMS.get(str(agent.get("form")).lower(), str(agent.get("form")))
    return kind if not form else f"{kind}, {form}"


def lower_label(label: str) -> str:
    return label if label.isupper() else label[0].lower() + label[1:]


def listed(items: list) -> str:
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]


def anchor(label: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", label.lower()).replace(" ", "-")


def kinds_of_packs(packs: list) -> str:
    """The packs by group, as the pages say them: 17 industries and 11 departments, and one more part for languages."""
    counts = Counter(p["group"] for p in packs)
    parts = [f"{counts['industry']} industries", f"{counts['department']} departments"]
    if counts["language"]:
        parts.append(f"{counts['language']} language pack" + ("s" if counts["language"] > 1 else ""))
    return listed(parts)


def language_answer(languages: list, by: dict) -> str:
    """The answer of the front page to the question on agents in another language than English."""
    if not languages:
        return "Not yet. Every agent here is written in English."
    named = listed([f"[{p['name']}]({p['folder']}/README.md) ({len(by[p['folder']])})" for p in languages])
    return ("Yes. A language pack holds agents written natively in one language, for the companies of one country, each "
            f"built against a simulated company of its own: {named}. Everything a user or the model reads is in that "
            "language, and each page opens with a summary in English.")


def gather(packs: list) -> tuple:
    """Every agent folder, read once. Returns the agents of each pack and the figures the pages quote."""
    known = {p["folder"] for p in packs}
    found = sorted({p.parents[2].name for p in REPO.glob("*/agents/*/agent.yaml")})
    unknown = [f for f in found if f not in known]
    if unknown:
        raise SystemExit(f"packs with agent folders that tools/catalog_index/packs.yaml does not list: {unknown}. "
                         "Add each with its name, its simulated company and the agents the front page names for it.")
    by, problems = {}, []
    figures = Counter()
    tests_per_agent = []
    for pack in packs:
        rows = []
        for path in sorted((REPO / pack["folder"] / "agents").glob("*/agent.yaml")):
            folder = path.parent
            agent = load(path)
            where = f"{pack['folder']}/agents/{folder.name}"
            for key in ("name", "area", "summary", "type", "form"):
                if not agent.get(key):
                    problems.append(f"{where}/agent.yaml has no {key}")
            tests_text = read(folder / "tests.yaml") if (folder / "tests.yaml").exists() else ""
            tests = (yaml.load(tests_text, Loader=LOADER) or {}).get("tests") or []
            if not tests:
                problems.append(f"{where} has no tests")
            if "five runs in a row" not in tests_text:
                problems.append(f"{where}/tests.yaml does not say five runs in a row")
            if not agent.get("stops_for_a_person"):
                problems.append(f"{where}/agent.yaml lists no place where it stops for a person")
            guide = read(folder / "README.md") if (folder / "README.md").exists() else ""
            changes = agent.get("changes") or []
            waiting = [c for c in changes if c.get("waits_for_approval")]
            figures["tests"] += len(tests)
            figures["nothing_connected_first"] += bool(tests) and any(
                words in str(tests[0].get("name", "")) for words in ("othing connected", "未连接任何系统", "未連線任何系統", "システム未接続", "النظام غير متصل"))
            figures["type:" + str(agent.get("type"))] += 1
            figures["writing_tools"] += len(changes)
            figures["waiting_tools"] += len(waiting)
            figures["no_model_step"] += "has no model step" in " ".join(guide.split())
            tests_per_agent.append(len(tests))
            rows.append({"slug": folder.name, "name": agent.get("name"), "area": agent.get("area"),
                         "sentence": first_sentence(agent.get("summary")), "kind": type_and_form(agent), "tests": len(tests)})
        by[pack["folder"]] = rows
    other = [k for k in figures if k.startswith("type:") and k[5:] not in TYPES]
    if other:
        problems.append(f"agent types the front page has no words for: {other}")
    if problems:
        raise SystemExit("\n".join(problems[:40]))
    figures["fewest_tests"], figures["most_tests"] = min(tests_per_agent), max(tests_per_agent)
    return by, figures


def all_agents_page(packs: list, by: dict) -> str:
    groups = [[p for p in packs if p["group"] == g] for g in ("industry", "department")]
    languages = [p for p in packs if p["group"] == "language"]
    total = sum(len(v) for v in by.values())
    lines = ["# All agents in the catalog", "",
             f"{total} agents in {len(packs)} packs: {kinds_of_packs(packs)}. "
             "Each name opens the agent's folder, with its build guide, its instructions and its tests.", "",
             "This page is written by `tools/catalog_index/write_index.py` from every `agent.yaml`. Do not edit it by hand.", "",
             "| Industry packs | Agents | Department packs | Agents |", "|---|---|---|---|"]
    for i in range(max(len(g) for g in groups)):
        cells = []
        for group in groups:
            pack = group[i] if i < len(group) else None
            cells.append(f"[{pack['name']}](#{anchor(pack['name'])}) | {len(by[pack['folder']])}" if pack else " | ")
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    if languages:
        lines += ["| Language packs | Agents |", "|---|---|"]
        lines += [f"| [{p['name']}](#{anchor(p['name'])}) | {len(by[p['folder']])} |" for p in languages] + [""]
    for group in groups + [languages]:
        for pack in group:
            rows = sorted(by[pack["folder"]], key=lambda r: (str(r["area"]), str(r["name"])))
            lines += [f"## {pack['name']}", "",
                      f"{len(rows)} agent{'s' if len(rows) != 1 else ''} and {thousands(sum(r['tests'] for r in rows))} tests, built against {pack['company']}, "
                      f"{pack['company_is']}. [The pack](../{pack['folder']}/README.md).", "",
                      "| Agent | Area | What it does | Type and form |", "|---|---|---|---|"]
            for r in rows:
                lines.append(f"| [{r['name']}](../{pack['folder']}/agents/{r['slug']}/README.md) | {r['area']} | {r['sentence']} | {r['kind']} |")
            lines.append("")
    return "\n".join(lines)


def find_table(packs: list, by: dict) -> str:
    lines = ["| Pack | Agents | For example | Built against |", "|---|---|---|---|"]
    for group, title in (("industry", "Industries"), ("department", "Departments"), ("language", "Languages")):
        if not any(p["group"] == group for p in packs):
            continue
        lines.append(f"| **{title}** | | | |")
        for pack in (p for p in packs if p["group"] == group):
            names = {r["name"]: r["slug"] for r in by[pack["folder"]]}
            missing = [n for n in pack["examples"] if n not in names]
            if missing:
                raise SystemExit(f"tools/catalog_index/packs.yaml names agents the {pack['folder']} pack does not hold: {missing}")
            examples = ", ".join(f"[{n}]({pack['folder']}/agents/{names[n]}/README.md)" for n in pack["examples"])
            lines.append(f"| [{pack['name']}]({pack['folder']}/README.md) | {len(by[pack['folder']])} | {examples} | {pack['company']} |")
    return "\n".join(lines)


def front_block(packs: list, by: dict, figures: Counter) -> str:
    industries = [p for p in packs if p["group"] == "industry"]
    departments = [p for p in packs if p["group"] == "department"]
    languages = [p for p in packs if p["group"] == "language"]

    def with_counts(group):
        return listed([f"{lower_label(p['name'])} ({len(by[p['folder']])})" for p in group])

    agents = sum(len(v) for v in by.values())
    values = {
        "agents": agents, "packs": len(packs),
        "Industries_in_words": number(len(industries)).capitalize(), "Departments_in_words": number(len(departments)).capitalize(),
        "industry_agents": sum(len(by[p["folder"]]) for p in industries),
        "department_agents": sum(len(by[p["folder"]]) for p in departments),
        "industry_list": with_counts(industries), "department_list": with_counts(departments),
        "kinds_of_packs": kinds_of_packs(packs),
        "language_answer": language_answer(languages, by),
        "find_table": find_table(packs, by),
        "tests": thousands(figures["tests"]), "fewest_tests": figures["fewest_tests"], "most_tests": figures["most_tests"],
        "nothing_connected_first": figures["nothing_connected_first"],
        "workflows": figures["type:workflow"], "conversational": figures["type:conversational"],
        "autonomous": figures["type:autonomous"], "multi_agent": figures["type:multi-agent"],
        "writing_tools": figures["writing_tools"], "waiting_tools": figures["waiting_tools"],
        "draft_tools": figures["writing_tools"] - figures["waiting_tools"], "no_model_step": figures["no_model_step"],
    }
    text = read(HERE / "front-page.template.md").strip("\n")
    for key, value in values.items():
        if "@@%s@@" % key not in text:
            raise SystemExit(f"tools/catalog_index/front-page.template.md holds no @@{key}@@")
        text = text.replace("@@%s@@" % key, str(value))
    left = re.findall(r"@@[A-Za-z_]+@@", text)
    if left:
        raise SystemExit(f"tools/catalog_index/front-page.template.md holds names the script does not fill: {sorted(set(left))}")
    return text


def front_page(block: str) -> str:
    page = read(REPO / "README.md")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("README.md must hold the two catalog-index markers once each")
    head, rest = page.split(START)
    return head + START + "\n\n" + block + "\n\n" + END + rest.split(END)[1]


# How a pack page in Chinese states its count: after the heading, and at the start of its first sentence in Chinese.
OPENINGS = {
    "zh-CN": ("个带测试的示例", "个 AI 智能体示例"),  # Simplified Chinese, as written in mainland China
    "zh-TW": ("個附測試的範例", "個 AI 代理範例"),  # Traditional Chinese, as written in Taiwan
    "ja": ("件のテスト付きサンプル", "件の AI エージェントのサンプル"),  # Japanese
    "ar": ("أمثلة مع اختباراتها", "أمثلة لوكلاء الذكاء الاصطناعي"),  # Arabic, as written in Saudi Arabia
}
COLON = {"ar": ":"}  # the mark between a pack heading and its count; the full-width colon where none is given


def pack_openings(packs: list, by: dict) -> list:
    """What is wrong with the first heading and first sentence of each pack's page; empty when nothing is."""
    wrong = []
    for pack in packs:
        n = len(by[pack["folder"]])
        lines = [l for l in read(REPO / pack["folder"] / "README.md").splitlines() if l.strip()]
        if pack.get("language") in OPENINGS:  # the heading in Chinese, then the English summary, then the Chinese opening
            with_tests, examples = OPENINGS[pack["language"]]
            colon = COLON.get(pack["language"], "：")
            heading = f"# {pack['heading']}{colon}{' ' if colon == ':' else ''}{n} {with_tests}"
            english = f"**In English.** {number(n).capitalize()} AI agent example{'s' if n != 1 else ''} for "
            chinese = f"{n} {examples}"
            if lines[0].strip() != heading:
                wrong.append(f"{pack['folder']}/README.md: the first heading should be \"{heading}\" ({pack['written_in']})")
            if not lines[1].startswith(english):
                wrong.append(f"{pack['folder']}/README.md: the English summary should begin \"{english}\" ({pack['written_in']})")
            if not lines[2].startswith(chinese):
                wrong.append(f"{pack['folder']}/README.md: the first sentence should begin \"{chinese}\" ({pack['written_in']})")
            continue
        heading = f"# {pack['heading']}: {n} examples with tests"
        opening = f"{number(n).capitalize()} AI agent examples for "
        if lines[0].strip() != heading:
            wrong.append(f"{pack['folder']}/README.md: the first heading should be \"{heading}\" ({pack['written_in']})")
        if not lines[1].startswith(opening):
            wrong.append(f"{pack['folder']}/README.md: the first sentence should begin \"{opening}\" ({pack['written_in']})")
    return wrong


def main(check: bool) -> int:
    packs = load(HERE / "packs.yaml")["packs"]
    for pack in packs:
        pack.setdefault("company_is", "a simulated company")
        pack.setdefault("written_in", f"edit {pack['folder']}/README.md")
    by, figures = gather(packs)
    pages = {REPO / "docs" / "all-agents.md": all_agents_page(packs, by) + "\n",
             REPO / "README.md": front_page(front_block(packs, by, figures))}
    stale = []
    for path, text in pages.items():
        on_file = read(path) if path.exists() else ""
        if on_file == text:
            continue
        stale.append(path.relative_to(REPO).as_posix())
        if check:
            diff = difflib.unified_diff(on_file.splitlines(), text.splitlines(), "on file", "what the script writes", lineterm="", n=0)
            print("\n".join(list(diff)[:40]))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    wrong = pack_openings(packs, by)
    agents = sum(len(v) for v in by.values())
    if check:
        if stale:
            print(f"\nThese pages are not what the script writes: {stale}. They are never edited by hand: run "
                  "python tools/catalog_index/write_index.py and commit what it writes.")
        if wrong:
            print("\n" + "\n".join(wrong))
        if not stale and not wrong:
            print(f"the pages agree with the folders: {agents} agents in {len(packs)} packs, {thousands(figures['tests'])} tests")
        return 1 if stale or wrong else 0
    print(f"{agents} agents in {len(packs)} packs, {thousands(figures['tests'])} tests. Written: {stale or 'nothing, the pages were up to date'}")
    if wrong:
        print("\n" + "\n".join(wrong))
    return 1 if wrong else 0


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(__doc__)
    sys.exit(main(check=sys.argv[1:] == ["--check"]))
