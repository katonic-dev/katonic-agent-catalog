"""Write SCENARIOS.md from the sections in scenarios/.

    python tools/join_scenarios.py            write SCENARIOS.md
    python tools/join_scenarios.py --check    write nothing; exit 1 if SCENARIOS.md is not what this writes

Each system has a base section, scenarios/<system>.md, and each agent that reads it a section of its own,
scenarios/<system>-<agent>.md. The page holds the head below, then each system in the order of the systems' ORDER, its
base section first and then its agents' sections in the order of their file names. A new agent adds its own file and
changes no other.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from china_company.systems import discovered  # noqa: E402

ORDER = [m.KEY for m in discovered()]
HEAD = """# 场景：澜川集团（模拟）的记录与每个智能体的正确答案

**In English.** The scenarios of Lanchuan Group, a simulated manufacturing and trading group: what each system holds, and
for each agent of the china pack the cases it is tried on and the right answer of each, at the company date
`CHINA_TODAY=2026-11-30`. This page is written by `tools/join_scenarios.py` from the files in `scenarios/`: change those
and run the script.

澜川集团是模拟的公司，下面的每一名员工、每一家往来单位、每一份合同、每一宗争议和每一条记录都是模拟的。以
`CHINA_TODAY=2026-11-30` 启动公司，下面的日期、金额和天数就是系统返回的。本页由 `tools/join_scenarios.py` 根据
`scenarios/` 中的文件写出，请修改那些文件，再运行脚本。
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
