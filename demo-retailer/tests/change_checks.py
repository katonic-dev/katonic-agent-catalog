"""What the tests of the changes share: a refusal that leaves every record as it was, a change that goes through, another
company date, and the checks that hold for every change whatever it does."""
import copy
import json
import re
from datetime import date, timedelta

from conftest import H

FIRST_DAY, LAST_DAY = date(2026, 12, 25), date(2028, 12, 31)
EVERY_DAY = [FIRST_DAY + timedelta(days=n) for n in range((LAST_DAY - FIRST_DAY).days + 1)]
# the days a case is most likely to break on: month ends and starts, the turn of a year, a leap day
SOME_DAYS = [d for d in EVERY_DAY if d.day in (1, 28, 29, 30, 31) and d.month in (1, 2, 3, 7, 12)]
HALF = "Ann \ud800"  # half of a character: it can be sent, and no answer can carry it


def set_day(store, day: date) -> None:
    """Move the company to another date, with its data built afresh. One service serves every date of a loop."""
    store.settings.retailer_today = day
    store.reset()


def state(store) -> str:
    """Every record and every running number, to compare before and after."""
    return json.dumps([store.data, store.counters], sort_keys=True, default=str)


def send(client, path: str, body):
    return client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})


def refused(client, store, path: str, body, *says: str, status: int = 409) -> str:
    """Send a call that must be refused: the status, applied false, each of the words given, "Nothing was changed." in a
    refusal of the system's own, and not one record or number changed. Returns the reason."""
    before = state(store)
    r = send(client, path, body)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    answer = r.json()
    assert answer["applied"] is False, r.text[:400]
    for words in says:
        assert words in answer["detail"], f"{words!r} is not in {answer['detail']!r}"
    if status == 409 or (status == 422 and not answer["detail"].startswith("The request is not valid.")):
        assert "Nothing was changed." in answer["detail"], answer["detail"]
    assert state(store) == before, "a refusal changed the data"
    return answer["detail"]


def accepted(client, path: str, body) -> dict:
    """Send a change that must go through, and return its answer."""
    r = send(client, path, body)
    assert r.status_code == 200, (path, r.status_code, r.text[:400])
    answer = r.json()
    assert answer["applied"] is True and answer["kind"] == "change" and answer["status"], r.text[:400]
    return answer


def check_change(client, store, path: str, body: dict, people: set) -> None:
    """What holds for every change: odd input is refused and changes nothing, the call goes through, and it goes through
    once. people is the fields that name a person."""
    assert people & set(body), (path, "a change names the person who makes it")
    for odd in ([], "text", 7, None, {}):
        refused(client, store, path, odd, status=422)
    for ident in dict.fromkeys(re.findall(r"[A-Z]+-[\w-]+", path)):
        refused(client, store, path.replace(ident, "ZZ-0"), body, "ZZ-0", status=404)
    for field, value in body.items():
        refused(client, store, path, {**body, field: {"a": 1}}, field, status=422)
        if isinstance(value, str):
            refused(client, store, path, {**body, field: HALF}, field, status=422)
    refused(client, store, path, {**body, "note": HALF}, "note", status=422)
    if "draft_version" in body:
        for odd in (0, -1, True, 1.5, "one", None, 10 ** 400):
            refused(client, store, path, {**body, "draft_version": odd}, "draft_version", status=422)
        refused(client, store, path, {**body, "draft_version": body["draft_version"] + 1}, "is not the latest")
    held = copy.deepcopy(body)
    accepted(client, path, body)
    assert body == held
    refused(client, store, path, body)
