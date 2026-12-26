"""What the tests of every change share: a refusal is worded as the company words one and leaves the store as it was, a
change answers as a change does, a blank name is refused, odd input never gives a 500, and a case can be looked at on
another company date. A test file imports what it needs: from change_checks import refused."""
import copy
import json
import re
from datetime import date, timedelta

from conftest import H
from japanese_text import not_japanese
from test_api import real_names_in, time_words_in

FIRST_DAY, LAST_DAY = date(2026, 12, 25), date(2028, 12, 31)  # every planted case holds on each day between the two
# Days on which dates go wrong first: the ends of months and years, the turn of the fiscal year, a leap day.
SOME_DAYS = [date.fromisoformat(x) for x in (
    "2026-11-30", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-31", "2027-04-01", "2027-04-03",
    "2027-08-31", "2027-12-31", "2028-02-29", "2028-03-01", "2028-03-31", "2028-04-02", "2028-08-30", "2028-12-31")]
BLANKS = ("", " ", "   ", "\t", "\n", "\u00a0", "\u3000", "\u200b", "\ufeff", " \u00a0\t")
ODD = (None, True, [], {}, "", " ", -1, 0, 1.5, 10 ** 30, "9" * 400, "2026-02-30", "2026-11-30T09:00:00+09:00", "25:61", "MNE-9999")
NOT_OBJECTS = ("[]", "null", "1", '"MNE-1601"', "", "{", '{"a": NaN}')


def store_of(client):
    return client.app.state.ctx.store


def held(client) -> tuple:
    """A copy of everything a refusal must leave as it was."""
    st = store_of(client)
    return copy.deepcopy((st.data, st.counters, st.simulated))


def put_back(client, was: tuple) -> None:
    st = store_of(client)
    st.data, st.counters, st.simulated = copy.deepcopy(was)


def on_day(client, day) -> None:
    """Gives the running company another date and builds its data for it: far quicker than a new app for each date."""
    st = store_of(client)
    st.settings.company_today = day if isinstance(day, date) else date.fromisoformat(day)
    st.reset()


def every_day() -> list:
    return [FIRST_DAY + timedelta(days=n) for n in range((LAST_DAY - FIRST_DAY).days + 1)]


def well_worded(text: str) -> None:
    found = not_japanese(text) + real_names_in(text) + time_words_in(text)
    assert not found, (found, text)


def refused(client, path: str, body, status: int = 409, says=()) -> str:
    """Sends a change that must be refused: the status, the wording, each piece of says, and nothing changed.
    Returns the reason given."""
    was = held(client)
    r = client.post(path, json=body, headers=H)
    detail = r.json().get("detail")
    assert r.status_code == status, (r.status_code, r.text)
    assert r.json()["applied"] is False
    if status == 422:
        assert "何も保存していません。" in detail, detail
    else:
        assert re.search(r"何も[^。]{1,8}していません。$", detail), detail
        well_worded(detail)
    for piece in [says] if isinstance(says, str) else says:
        assert piece in detail, (piece, detail)
    assert held(client) == was, "a refusal changed the data"
    return detail


def made(client, path: str, body, kind: str = "change") -> dict:
    """Sends a change (or a draft) that must be made, and returns the answer."""
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, (r.status_code, r.text)
    answer = r.json()
    assert answer["applied"] is True and answer["kind"] == kind and answer["message"].endswith("。")
    well_worded(answer["message"])
    return answer


def blank_name_refused(client, path: str, body: dict, field: str) -> None:
    """Every kind of blank in the field that names a member of staff is refused, and so is a number nobody has."""
    for blank in BLANKS:
        refused(client, path, {**body, field: blank}, 422, "空欄です")
    refused(client, path, {**body, field: "MNE-9999"}, 404, "MNE-9999 という番号の社員はありません。")


def odd_input_survived(client, path: str, body: dict) -> None:
    """Sends the body with each field left out or given an odd value, and texts that are not an object. None may give a
    500, and none that is refused may change anything. One that is accepted, such as a note that reads as a date, is put
    back."""
    was = held(client)
    sent = [{k: v for k, v in body.items() if k != field} for field in body]
    sent += [{**body, field: odd} for field in body for odd in ODD] + [{**body, "no_such_field": 1}]
    for one in sent:
        r = client.post(path, json=one, headers=H)
        assert r.status_code < 500, (r.status_code, one)
        if r.status_code == 200:
            put_back(client, was)
        else:
            assert held(client) == was, one
    broken = [json.dumps({**body, field: "\ud800"}) for field, value in body.items() if isinstance(value, str)]
    for raw in list(NOT_OBJECTS) + broken:
        r = client.post(path, content=raw, headers={**H, "Content-Type": "application/json"})
        assert 400 <= r.status_code < 500, (r.status_code, raw)
        assert held(client) == was, raw


def reads_change_nothing(client, *paths: str) -> None:
    was = held(client)
    for path in paths:
        assert client.get(path, headers=H).status_code == 200, path
    assert held(client) == was
