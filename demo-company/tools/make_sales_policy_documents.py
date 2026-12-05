"""Write the sales policy as documents in ../sales/library/policy: one Markdown file for each section SLP-1 to SLP-40, and
a README.

The text comes from the company's own data, so a section read as a document says exactly what the sales system returns.
That holds for what the data keeps on purpose as well: SLP-12 gives a quote at most 30 days and SLP-18 holds the prices on a
quote for 45 days, neither corrected; and no section speaks of commission. Sections held by their title only say so.
Run from the demo-company folder:  python tools/make_sales_policy_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_sales_pipeline import policy_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "sales" / "library" / "policy"
NOTICE = ("Tarnwell Group is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law or a real country.")
SECTIONS = policy_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"slp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Tarnwell Group (simulated). A section of the sales policy.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The sales policy is the forty sections SLP-1 to SLP-40 and nothing else. A matter that no section speaks of is one "
        "the policy does not say.", ""])


README = """# The sales policy (simulated)

The sales policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, leads and the fit score, routing, duplicate records, opportunity records, discounts and who approves them, margin, quote validity, payment terms, deal approval, order forms, price book changes, partners and registered deals, activities, stalled deals, forecasts, quotas, renewals and the product range. Nothing here describes a real company, a real product, a real rule or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each section as a numbered record through its sales system (`search_sales_policy`, `get_sales_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Product and Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. SLP-12 says a quote is valid for at most 30 days from its date, and SLP-18 says the prices on a quote are held for 45 days; neither is corrected, so an answer states both. No section speaks of commission or of sharing a deal's credit between two people, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (SLP-10 restates the quote rule QC-4, SLP-16 the order form rules OFC-3, OFC-4 and OFC-7, SLP-28 the renewal rules RW-1 and RW-4, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_sales_policy_documents.py`](../../../demo-company/tools/make_sales_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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
