"""Write the finance policy as documents in ../finance/library/policy: one Markdown file for each section FP-1 to FP-40,
and a README.

The text comes from the company's own data, so a section read as a document says exactly what the ledger returns. That
holds for what the data keeps on purpose as well: FP-10 gives 60 calendar days to submit an expense claim and FP-22 gives
30 days, neither corrected; FP-12 covers phone and internet at home and nothing about furniture or equipment; and no section
speaks of signing a lease or any contract. Sections held by their title only say so.
Run from the demo-company folder:  python tools/make_policy_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_ledger_policy import policy_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "finance" / "library" / "policy"
NOTICE = ("Tarnwell Group is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law or a real country.")
SECTIONS = policy_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"fp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Tarnwell Group (simulated). A section of the finance policy.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The finance policy is the forty sections FP-1 to FP-40 and nothing else. A matter that no section speaks of is one "
        "the policy does not say.", ""])


README = """# The finance policy (simulated)

The finance policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on approval limits, purchase orders, paying vendors, travel and expenses, corporate cards, manual journals, lock dates, the month-end close, customer terms, credit limits, collections, write-offs, budgets and delegation. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each section as a numbered record through its ledger (`search_finance_policy`, `get_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Finance Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. FP-10 says each expense line is submitted within 60 calendar days of the expense, and FP-22 says expense claims are submitted within 30 days; neither is corrected, so an answer states both. FP-12 covers phone and internet at home and nothing about furniture or equipment, and no section speaks of signing a lease or any contract, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (FP-16 restates the ledger rules GL-1 to GL-3 and GL-5 to GL-7, FP-25 the credit rules CR-1 to CR-7, FP-26 the collections rules DN-2, DN-5 and DN-6, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_policy_documents.py`](../../../demo-company/tools/make_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
"""


def readme() -> str:
    rows = "\n".join(f"| {sid} {title} | [{FILES[sid]}.md]({FILES[sid]}.md) |" for sid, title, _ in SECTIONS)
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for section in SECTIONS:
        (OUT / f"{FILES[section[0]]}.md").write_text(markdown(section), encoding="utf-8", newline="\n")
    print(f"wrote {len(SECTIONS)} sections as Markdown and a README in {OUT}")


if __name__ == "__main__":
    main()
