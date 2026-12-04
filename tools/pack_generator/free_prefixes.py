"""Which record-id prefixes no service of Tarnwell Group uses yet.

    python tools/pack_generator/free_prefixes.py                  every prefix in use, with the services that use it
    python tools/pack_generator/free_prefixes.py MKC MKL MK       for each prefix given: FREE, or who has taken it

A record id is a prefix of two to four capital letters, a hyphen and the rest: SDT-4501 has the prefix SDT, and the
rule IT-IB-1 has the prefix IT. The services of one company share no id and no prefix outside the register, and
tests/test_one_company.py of each service fails when two do. This script reads the same thing before you choose: the
starting data of demo-company and of every demo-company-* service beside it, built at the company date.
"""
import importlib
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DAY = date(2026, 11, 30)
ID = re.compile(r"[A-Z]{2,4}-[0-9A-Z-]+")
REGISTER = ("rg_entities", "rg_departments", "rg_cost_centres", "rg_grades", "rg_employees")


def built(folder: Path, package: str) -> dict:
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(package + ".seed").build_all(DAY)
    finally:
        sys.path.remove(str(folder))


def in_use() -> dict:
    """prefix -> the record sets that use it, each as service:set."""
    used: dict = {}
    for folder in [REPO / "demo-company"] + sorted(REPO.glob("demo-company-*")):
        packages = [p.parent.name for p in folder.glob("*/seed.py") if (p.parent / "app.py").is_file()]
        if len(packages) != 1:
            continue
        for name, records in built(folder, packages[0]).items():
            if name in REGISTER:
                continue
            keys = records.keys() if isinstance(records, dict) else [r.get("id") for r in records if isinstance(r, dict)]
            for key in keys:
                if key and ID.fullmatch(str(key)):
                    used.setdefault(str(key).split("-")[0], set()).add(f"{folder.name}:{name}")
    return used


if __name__ == "__main__":
    used = in_use()
    for want in sys.argv[1:]:
        print(want, "FREE" if want not in used else "taken by " + ", ".join(sorted(used[want]))[:200])
    if len(sys.argv) == 1:
        for prefix in sorted(used):
            print(prefix, ", ".join(sorted(used[prefix]))[:200])
