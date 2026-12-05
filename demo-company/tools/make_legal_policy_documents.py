"""Write the legal policy as documents in ../legal/library/policy: one Markdown file for each section LGP-1 to LGP-40, and a
README.

The text comes from the company's own data, so a section read as a document says exactly what the legal system returns.
That holds for what the data keeps on purpose as well: LGP-9 says only a lawyer of the legal team signs an NDA, and LGP-10
(SA-1) lets the managing director of the entity sign one, neither corrected; and no section speaks of paying a law firm
ahead of its work. Sections held by their title only say so.
Run from the demo-company folder:  python tools/make_legal_policy_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_legal_front import policy_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "legal" / "library" / "policy"
NOTICE = ("Tarnwell Group is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law, a real court or a real country.")
SECTIONS = policy_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(ch if ch.isalnum() else "-" for ch in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"lgp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Tarnwell Group (simulated). A section of the legal policy.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The legal policy is the forty sections LGP-1 to LGP-40 and nothing else. A matter that no section speaks of is one "
        "the policy does not say.", ""])


README = """# The legal policy (simulated)

The legal policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, asking legal for help, response targets, NDAs, signing authority, the company's customer terms and markups, signature packets, contract obligations, disputes and deadlines, legal holds, privilege, outside counsel and their invoices, matter budgets, requests for personal data, the IP register and renewals, and regulatory questions. Nothing here describes a real company, a real rule, a real law or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each section as a numbered record through its legal system (`search_legal_policy`, `get_legal_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Legal Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. LGP-9 says only a lawyer of the legal team signs an NDA for the company, and LGP-10 restates SA-1, which lets the managing director of the entity it binds sign one too; neither is corrected, so an answer states both. LGP-25 covers law firm invoices and their approval, and no section speaks of paying a firm ahead of its work, so a question the policy does not answer has a real case. Several sections restate the rules of the company's legal system word for word after their own lead sentence (LGP-6 restates the triage rule TG-3, LGP-8 the NDA rules NR-3 to NR-6, LGP-10 the signing authority SA-1 to SA-5, LGP-25 the billing guidelines BG-1 to BG-4 and BG-9, LGP-27 the personal data rules DS-2 and DS-3, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_legal_policy_documents.py`](../../../demo-company/tools/make_legal_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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
