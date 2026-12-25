"""What the tests of every change made by a named person share: a client on any company date, a check saved as the rules give
it, and a refusal that is proved to have changed nothing."""
import copy
from contextlib import contextmanager

from fastapi.testclient import TestClient

from conftest import H, make_env
from energy_demo.app import create_app

# The date the pages are written for, and dates on which every planted case must stand as well.
DATES = ("2026-11-30", "2026-12-25", "2027-02-28", "2028-02-29", "2028-12-31")
BLANKS = ("", " ", "\t", "\n", chr(0xA0), chr(0x200B), chr(0x3164), "-")


@contextmanager
def company(day: str):
    """A client on a company of its own with this company date."""
    with TestClient(create_app(make_env(ENERGY_TODAY=day))) as client:
        yield client


def data_of(client) -> dict:
    return client.app.state.ctx.store.data


def save_as_the_rules_give(client, path: str) -> int:
    """Save the draft of a check, whose case read is at path, with the rows and the proposal the rules give. Its version."""
    w = client.get(path, headers=H).json()["added_by_the_company"]
    rows = [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "source": m["source"],
             "mark": m["standing"]} for m in w["rule_measures"]]
    r = client.post(path + "/drafts", headers=H, json={"rows": rows, "proposal": w["proposal_the_rules_give"]})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def refused(client, path: str, body, *said: str, status: int = 409) -> str:
    """Send a change that must be refused. The answer has the status and says each of the words, a refusal by a rule ends by
    saying that nothing was done, and no record differs from before. Gives the sentence."""
    before = copy.deepcopy(data_of(client))
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    detail = r.json()["detail"]
    assert r.json()["applied"] is False
    for words in said:
        assert words in detail, f"{words!r} is not in {detail!r}"
    if status == 409:
        assert detail.rstrip(".").rsplit(". ", 1)[-1].startswith("Nothing was "), detail
    assert data_of(client) == before, "a refusal changed the data"
    return detail


def changed_sets(client) -> set:
    """The record sets that differ from the starting data."""
    return set(client.get("/admin/changes", headers=H).json()["record_sets"])
