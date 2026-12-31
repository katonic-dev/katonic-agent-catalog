"""Write SCENARIOS.md from the sections in scenarios/.

    python tools/join_scenarios.py            write SCENARIOS.md
    python tools/join_scenarios.py --check    write nothing; exit 1 if SCENARIOS.md is not what this writes

Each system has a base section, scenarios/<system>.md, and each agent that reads it a section of its own,
scenarios/<system>-<agent>.md. The page holds the head below, then each system in the order of the systems' ORDER, its
base section first and then its agents' sections in the order of their file names. A new system adds its base section
and a new agent its own section, and neither changes another file; SCENARIOS.md itself is written again once all are
in.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from saudi_company.systems import discovered  # noqa: E402

ORDER = [m.KEY for m in discovered()]
HEAD = """# السجلات والإجابات الصحيحة: مجموعة غيمران (محاكاة)

**In English.** The scenarios of Ghaymaran Group, a simulated family-owned cooling and air-conditioning group in Saudi
Arabia: what each system holds, and for each agent of the saudi pack the cases it is tried on and the right answer of
each, at the company date `SAUDI_TODAY=2026-11-30`. This page is written by `tools/join_scenarios.py` from the files in
`scenarios/`: change those and run the script.

مجموعة غيمران مجموعة شركات افتراضية، وكل ما يرد أدناه من موظفين وجهات متعاملة وسجلات بيانات محاكاة. إذا شُغلت الخدمة بالإعداد `SAUDI_TODAY=2026-11-30` طابقت التواريخ والمبالغ والمدد الواردة هنا ما يعيده النظام. يكتب هذه الصفحة `tools/join_scenarios.py` من ملفات المجلد `scenarios/`. لتغيير المحتوى عدّل تلك الملفات ثم شغّل الأداة.
"""


def joined() -> str:
    parts = [HEAD]
    folder = ROOT / "scenarios"
    for key in ORDER:
        base = folder / f"{key}.md"
        if base.is_file():
            parts.append(base.read_text(encoding="utf-8").strip("\n") + "\n")
        for section in sorted(folder.glob(f"{key}-*.md")):
            parts.append(section.read_text(encoding="utf-8").strip("\n") + "\n")
    return "\n".join(parts)


def main(check: bool) -> int:
    page = ROOT / "SCENARIOS.md"
    text = joined()
    if check:
        same = page.is_file() and page.read_text(encoding="utf-8") == text
        print("SCENARIOS.md is what the script writes" if same else "SCENARIOS.md differs: run python tools/join_scenarios.py")
        return 0 if same else 1
    page.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
