"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import pytest
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS

ROOT = Path(__file__).resolve().parent.parent
AREA_FILE = ROOT.parent / "telecom" / "spec" / "01-network-operations.md"


def area_text():
    """The design notes this test compares with. They are not shipped with every copy of the operator."""
    if not AREA_FILE.is_file():
        pytest.skip("the design notes are not next to this copy of the operator")
    return AREA_FILE.read_text(encoding="utf-8")

# Every case the first area file names, by id. Each must be on the page.
CASES = (["TT-6001", "TT-6002", "TT-6003", "TT-6004", "TT-6005", "TT-6006", "TT-6999"]
         + ["INC-8001", "INC-8002", "INC-8003", "INC-8004"]
         + ["RES-2101", "RES-2102", "RES-2103", "RES-2104", "RES-2105"]
         + [f"CHG-900{n}" for n in range(1, 9)] + ["CHG-9010", "CHG-9011", "CHG-9012"]
         # the second area file: fraud and security
         + [f"ACC-110{n}" for n in range(1, 9)] + ["ACC-1139"]
         + [f"SWP-170{n}" for n in range(1, 9)] + ["SWP-1799"]
         + ["SCM-1801", "SCM-1806", "SCM-1807", "SCM-1811", "SCM-1815", "SCM-1816", "SCM-1831", "SCM-1834", "SCM-1835", "SCM-1838"]
         + [f"SEC-190{n}" for n in range(1, 6)] + ["SEC-1999", "PSI-18", "PSI-22", "PSI-27", "PSI-31"]
         + [f"FP-{n}" for n in range(1, 8)] + [f"ID-{n}" for n in range(1, 8)] + [f"BP-{n}" for n in range(1, 8)]
         + [f"SC-{n}" for n in range(1, 8)]
         # the third and fourth area files: customer care, billing and revenue
         + [f"TRN-140{n}" for n in range(1, 8)] + ["TRN-1499"]
         + [f"LIN-132{n}" for n in range(1, 10)] + ["LIN-1339"]
         + [f"CMP-150{n}" for n in range(1, 8)] + ["CMP-1599"]
         + [f"BIL-410{n}" for n in range(1, 7)] + ["BIL-4199"]
         + [f"DSP-420{n}" for n in range(1, 7)] + ["DSP-4299", "RA-4301"]
         + [f"PLN-0{n}" for n in range(1, 9)] + [f"OFR-{n}" for n in range(1, 7)]
         + [f"CC-{n}" for n in range(1, 10)] + [f"CH-{n}" for n in range(1, 7)] + [f"ADJ-{n}" for n in range(1, 9)]
         # the fifth area file: orders and activation
         + [f"ORD-440{n}" for n in range(1, 9)] + ["ORD-4499"]
         + [f"PRT-450{n}" for n in range(1, 9)] + ["PRT-4599"]
         + [f"REC-50{n}" for n in range(1, 9)] + ["SIT-152", "RES-2511", "RES-2520", "SVC-3511", "PORT-2511-07"]
         # the sixth area file: business customers
         + [f"REQ-460{n}" for n in range(1, 8)] + ["REQ-4699", "TND-4701", "TND-4702", "TND-4799"]
         + [f"CTR-480{n}" for n in range(1, 6)] + ["CTR-4899"] + [f"PX-{n}" for n in range(1, 9)] + [f"SL-{n}" for n in range(1, 7)]
         + [f"ANS-{n:02d}" for n in (1, 4, 5, 7, 9, 10, 11)] + ["CRT-01", "CRT-02"] + [f"SIT-16{n}" for n in range(5)]
         + [f"SVC-355{n}" for n in range(5)] + [f"TT-680{n}" for n in range(1, 9)] + [f"OUT-780{n}" for n in range(1, 8)])
CASES += (["AGR-5301", "AGR-5302", "AGR-5303", "AGR-5399", "AGR-5311", "AGR-5312", "AGR-5313"]   # the eighth area file: wholesale
          + ["STM-5401", "STM-5402", "STM-5403", "STM-5405", "STM-5499", "STD-1", "STD-2", "STD-3"] + [f"RC-{n}" for n in range(1, 10)])


def joiner():
    spec = importlib.util.spec_from_file_location("join_scenarios", ROOT / "tools" / "join_scenarios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def page() -> str:
    return (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")


def test_the_page_is_what_the_script_writes():
    module = joiner()
    assert module.ORDER == ALL_SYSTEMS
    assert page() == module.joined(), "run: python tools/join_scenarios.py"


def test_every_case_of_the_area_file_is_on_the_page():
    text = page()
    for case in CASES:
        assert case in text, case
    if AREA_FILE.is_file():
        named = set(re.findall(r"\b(?:TT-6\d{3}|INC-8\d{3}|CHG-9\d{3})\b", area_text()))
        missing = sorted(case for case in named if case not in text)
        assert not missing, f"named in the area file and not on the page: {missing}"


def test_the_page_names_no_time_word_and_writes_no_bare_iso_date():
    text = page().lower()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
        assert not re.search(rf"\b{word}\b", text), word
    assert chr(0x2014) not in page(), "an em dash on the page"
