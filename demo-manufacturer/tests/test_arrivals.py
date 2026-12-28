"""Many arrivals of one kind: each takes an id of its own, none replaces a record, and none takes an id that the page
gives as not held."""
import copy
import re
from pathlib import Path

import pytest

from manufacturer_demo.events import simulate
from manufacturer_demo.seed import event_makers

PAGE = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
NOT_HELD = set(re.findall(r"\b([A-Z]{2,3}-\d+) is not held", PAGE))
CHANGES_A_HELD_RECORD = {"supplier-response-received": "qms_scars"}  # an answer is written on the request it is for


def test_the_page_names_the_ids_that_are_not_held():
    assert {"ECN-6199", "ALT-8199", "WCL-9199", "GCR-7499", "ILT-7699", "PAP-7999", "FAI-8099", "MWO-5199", "MNR-5499",
            "MJD-8799", "BR-4199", "LOT-7599", "SIR-2199", "NCR-8199", "NCR-7899", "PRO-7199", "PRO-7299"} <= NOT_HELD


@pytest.mark.parametrize("kind", sorted(event_makers()))
def test_forty_arrivals_take_forty_free_ids(store, kind):
    before = copy.deepcopy(store.data)
    made = [simulate(store, kind)["item_id"] for _ in range(40)]
    assert not set(made) & NOT_HELD
    held = {ident for records in store.data.values() if isinstance(records, dict) for ident in records}
    assert not held & NOT_HELD and set(made) <= held
    if kind not in CHANGES_A_HELD_RECORD:
        assert len(set(made)) == 40
    for name, records in before.items():
        if name != CHANGES_A_HELD_RECORD.get(kind):
            after = store.data[name]
            assert (after == records if not isinstance(records, dict) else {k: after[k] for k in records} == records), name


def test_the_arrival_after_the_last_free_id_before_the_one_not_held_takes_the_next(store):
    made = [simulate(store, "safety-incident-reported")["item_id"] for _ in range(31)]
    assert made[0] == "SIR-2170" and made[28:31] == ["SIR-2198", "SIR-2200", "SIR-2201"]
