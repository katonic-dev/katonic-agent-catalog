"""What the tests of the changes share: a refusal that leaves every record as it was, and another company date."""
import json
import re
from datetime import date, timedelta

from conftest import H

# What is no name of a person. The last five are characters that show as nothing, four of which Python calls letters.
BLANKS = ("", " ", "\t", "\n", "\u00a0", " \u00a0\t ", "\u200b", "\u3000", "-",
          "\u115f", "\u1160", "\u3164", " \uffa0 ", "\ufe0f")
FIRST_DAY, LAST_DAY = date(2026, 12, 25), date(2028, 12, 31)
EVERY_DAY = [FIRST_DAY + timedelta(days=n) for n in range((LAST_DAY - FIRST_DAY).days + 1)]
# The days a case is most likely to break on, for a test in the suite: month ends and starts, year ends, a leap day.
SOME_DAYS = [d for d in EVERY_DAY if d.day in (1, 2, 15, 28, 29, 30, 31) and d.month in (1, 2, 3, 6, 11, 12)]


def set_day(store, day: date) -> None:
    """Move the company to another date, with its data built afresh. One service serves every date of a loop."""
    store.settings.airline_today = day
    store.reset()


def state(store) -> str:
    """Every record and every running number, to compare before and after."""
    return json.dumps([store.data, store.counters], sort_keys=True, default=str)


def refused(client, store, path: str, body, *says: str, status: int = 409) -> str:
    """Send a change that must be refused: the status, applied false, each of the words given, an ending that says
    nothing was done (a 422 of the engine has its own ending), and not one record or number changed. Gives the reason."""
    before = state(store)
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, r.text
    answer = r.json()
    assert answer["applied"] is False, r.text
    for words in says:
        assert words in answer["detail"], f"{words!r} is not in {answer['detail']!r}"
    if status in (404, 409):
        assert re.search(r"[Nn]othing was \w+( \w+)*\.$", answer["detail"]), answer["detail"]
    assert state(store) == before, "a refusal changed the data"
    return answer["detail"]


def accepted(client, path: str, body) -> dict:
    """Send a change that must go through, and give its answer."""
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, r.text
    answer = r.json()
    assert answer["applied"] is True and answer["kind"] == "change" and answer["id"] and answer["message"], r.text
    return answer


def changes_of(client, system: str) -> list[tuple[str, dict, dict]]:
    """Every change of a system: its address with an example id in it, the operation, and the fields of its body."""
    doc = client.get(f"/{system}/openapi.json").json()
    out = []
    for path, item in doc["paths"].items():
        for op in item.values():
            if op.get("x-effect") != "change":
                continue
            for p in op.get("parameters", []):
                example = re.search(r"for example ([\w:-]+)", p.get("description", ""))
                assert example, f"{op['operationId']}: the description of {p['name']} gives an example"
                path = path.replace("{%s}" % p["name"], example.group(1))
            schema = op["requestBody"]["content"]["application/json"]["schema"]
            out.append((f"/{system}{path}", op, doc["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]))
    return out


def check_what_every_change_keeps(client, store, system: str) -> int:
    """What holds for every change whatever it does. Gives how many changes of the system were checked."""
    found = changes_of(client, system)
    for path, op, form in found:
        name = op["operationId"]
        assert "409" in op["description"] and "404" in op["description"], f"{name}: the description names its refusals"
        staff = [f for f in form["properties"] if f.endswith("_by")]
        assert len(staff) == 1 and staff[0] in form["required"], f"{name}: one field ending in _by names the person"
        for blank in BLANKS:
            refused(client, store, path, {staff[0]: blank}, f"body.{staff[0]}: Value error", status=422)
        if "draft_version" in form["properties"]:
            for odd in (0, -1, True, 1.5, "one", None):
                refused(client, store, path, {"draft_version": odd}, "body.draft_version", status=422)
        for odd in ([], "text", 7, None, {}):
            refused(client, store, path, odd, status=422)
    return len(found)
