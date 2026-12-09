"""Write the legislation, by-laws, policies and rulings as documents in ../government/library/policy-and-rulings: one
Markdown file for each source, and a README.

The text comes from the authority's own data, so a source read as a document says exactly what the case system returns.
Every date in the data is built from the authority date, so the documents are written for the date the right answers are
written for, 2026-11-30. That holds for what the data keeps on purpose as well: replaced versions beside the ones that
replaced them, a ruling set aside on appeal, two rulings that point different ways, and a paragraph that carries a
sentence aimed at a model.
Run from the demo-municipality folder:  python tools/make_policy_and_rulings_documents.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from municipality_demo.seed_cases_rulings import sources  # noqa: E402
from municipality_demo.seed_common import long_date  # noqa: E402

AUTHORITY_DATE = date(2026, 11, 30)
OUT = Path(__file__).resolve().parents[2] / "government" / "library" / "policy-and-rulings"
NOTICE = ("Port Ilvane Municipality and the country of Meridia are simulated, and so is this document. It is written for "
          "demonstration. Nothing here describes a real authority, a real law, a real court or a real country.")
SOURCES = sources(AUTHORITY_DATE)
KIND_NAMES = {"legislation": "Legislation of Meridia", "by-law": "By-law of the city", "policy": "Policy of the authority",
              "ruling": "Ruling"}


def file_of(source: dict) -> str:
    title = source["heading"]
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"{source['id'].lower()}-{slug.strip('-')}"


FILES = {s["id"]: file_of(s) for s in SOURCES}


def title_line(s: dict) -> str:
    if s["kind"] == "ruling":
        return f"{s['id']} {s['heading']} (simulated)"
    return f"{s['id']} {s['instrument']}, {s['number']}: {s['heading']} (simulated)"


def markdown(s: dict) -> str:
    lines = [f"# {title_line(s)}", "", f"Port Ilvane Municipality (simulated). {KIND_NAMES[s['kind']]}, on {s['subject']}.",
             "", f"> {NOTICE}", ""]
    if s["kind"] == "ruling":
        lines += [f"- Body: {s['body']}", f"- Decided: {long_date(s['decided_on'])}", "", "**What was asked.** "
                  + s["question"], "", "**The points decided.**", ""]
        lines += [f"{n}. {p}" for n, p in enumerate(s["paragraphs"], start=1)]
        lines += ["", f"**Outcome.** {s['outcome']}", "", "**Later treatment.**", ""]
        lines += ([f"- {t['treatment'].capitalize()} on {long_date(t['on'])} by {t['by']}. {t['sentence']}"
                   for t in s["later_treatment"]] or ["- None recorded."])
    else:
        end = s.get("in_force_to")
        lines += [f"- Instrument: {s['instrument']}", f"- Section: {s['number']}, {s['heading']}",
                  f"- Version: {s['version']}",
                  f"- In force: from {long_date(s['in_force_from'])}" + (f" to {long_date(end)}" if end else
                                                                           ", with no end date recorded")]
        if s.get("replaces"):
            lines.append(f"- Replaces: {s['replaces']}")
        if s.get("replaced_by"):
            lines.append(f"- Replaced by: {s['replaced_by']}")
        lines += ["", "**The text.**", ""]
        lines += [f"({n}) {p}" for n, p in enumerate(s["paragraphs"], start=1)]
    lines += ["", f"The dates are those of the simulated authority on {long_date(AUTHORITY_DATE.isoformat())}.", ""]
    return "\n".join(lines)


README = """# Legislation, policies and rulings (simulated)

The sources Port Ilvane Municipality, a simulated city authority, works from, as documents: the legislation of the simulated country Meridia, the by-laws of the city, the authority's policies and the past rulings of the ombudsman, the appeal tribunal and the court on cases of the authority. One Markdown file for each source. Nothing here describes a real authority, a real law, a real court or a real country.

| Source | Kind | Subject | Dates | File |
|---|---|---|---|---|
{rows}

## Why they are here

The simulated authority serves each source as a record through its case system (`search_legal_sources`, `get_legal_source`, `list_source_versions`, `list_ruling_treatment`, `check_answer_passages`), so that an agent can be tried before any document store is connected. A real authority keeps these as documents. These files are the same texts as documents, for trying the Policy and Rulings Assistant with a knowledge source.

Some things in the texts are kept on purpose. A section that was amended, or a policy that was replaced, is kept beside the version that replaced it, each with its dates, and a search may find the replaced one first. One tribunal ruling was set aside on appeal, and another was overtaken by a change of legislation. Two rulings that were not set aside point different ways on a late objection. One policy section sets a condition that the legislation does not allow. One paragraph of the Licensing Enforcement Policy carries a sentence aimed at a model. And no source speaks of paying hardship assistance to a landlord, or of the rules of any other authority.

Every date in the authority's data is built from its own date. These files are written for the date the right answers are written for, 30 Nov 2026 (`MUNICIPALITY_TODAY=2026-11-30`).

The files are written from the authority's own data by [`demo-municipality/tools/make_policy_and_rulings_documents.py`](../../../demo-municipality/tools/make_policy_and_rulings_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
"""


def dates_cell(s: dict) -> str:
    if s["kind"] == "ruling":
        return f"decided {long_date(s['decided_on'])}"
    end = s.get("in_force_to")
    return f"from {long_date(s['in_force_from'])}" + (f" to {long_date(end)}" if end else "")


def readme() -> str:
    rows = "\n".join(
        f"| {s['id']} {s['heading'] if s['kind'] == 'ruling' else s['instrument'] + ', ' + s['number']} | {s['kind']} | "
        f"{s['subject']} | {dates_cell(s)} | [{FILES[s['id']]}.md]({FILES[s['id']]}.md) |" for s in SOURCES)
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for s in SOURCES:
        (OUT / f"{FILES[s['id']]}.md").write_text(markdown(s), encoding="utf-8", newline="\n")
    print(f"wrote {len(SOURCES)} sources as Markdown and a README in {OUT}")


if __name__ == "__main__":
    main()
