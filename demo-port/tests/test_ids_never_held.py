"""The ids the pages give as not held stay not held, however many items arrive."""
import re
from pathlib import Path

from port_demo.events import KINDS
from port_demo.seed_common import NEVER_HELD

from conftest import H

PAGE = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
ROUNDS = 45  # the first arrival of a kind takes number 70 or 80 of its hundred: 45 go past 99 and well into the next


def held_ids(store) -> set[str]:
    return {key for records in store.data.values() if isinstance(records, dict) for key in records}


def test_no_arrival_takes_an_id_the_pages_give_as_not_held(client, store):
    given = set(re.findall(r"\b[A-Z]{2,3}-\d+99\b", PAGE))
    assert NEVER_HELD <= given
    assert not given & held_ids(store)
    for kind in KINDS:
        items = [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(ROUNDS)]
        assert len(set(items)) == ROUNDS and not set(items) & given, kind
        prefix, number = items[-1].split("-")
        assert int(number) % 100 < 70, f"{kind}: {items[-1]} has not gone past 99"
    assert not given & held_ids(store)


def test_an_id_never_held_answers_404_after_the_arrivals(client):
    for _ in range(ROUNDS):
        client.post("/admin/simulate/dd-dispute", headers=H)
    r = client.get("/terminal/dispute-cases/DND-5399", headers=H)
    assert r.status_code == 404 and "DND-5399" in r.json()["detail"]
