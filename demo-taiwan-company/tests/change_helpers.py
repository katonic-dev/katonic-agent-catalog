"""What the tests of the changes share: a company on any date, a call that must be refused and leave every record as it
was, the check of the words of a message, and a release for the seal put straight into the records."""
import json
import re
from contextlib import contextmanager

from fastapi.testclient import TestClient

from conftest import H, make_env
from taiwan_company.app import create_app
from taiwan_company.seal_records import APPROVALS, seal_approval
from test_api import LAW_CITED, REAL_NAMES, TIME_WORDS_ZH, WEEKDAY_ZH

NOTHING_DONE = ("未變更任何內容。", "未儲存任何內容。")
BLANKS = ("", "  ", "\t", "\n", "\u00a0", "\u3000", "\u200b", "\ufeff", " \u00a0\t\u200b")


@contextmanager
def company_on(day: str):
    """A client and the store of a company whose date is this day."""
    app = create_app(make_env(TAIWAN_TODAY=day))
    with TestClient(app) as client:
        yield client, app.state.ctx.store


def held(store) -> str:
    """Everything the store holds: the records and the counters."""
    return json.dumps([store.data, store.counters], ensure_ascii=False, sort_keys=True)


def word_problems(text: str) -> list:
    """The words no text of the company may hold, and the characters that are not of the traditional form."""
    found = [w for w in TIME_WORDS_ZH + REAL_NAMES if w in text]
    found += [m.group(0) for m in (re.search(WEEKDAY_ZH, text), re.search(LAW_CITED, text)) if m]
    for ch in sorted(set(re.findall(r"[\u4e00-\u9fff]", text))):
        try:
            ch.encode("cp950")
        except UnicodeEncodeError:
            found.append(ch)
    return found


def made(client, path: str, body: dict) -> dict:
    """A POST that must be carried out. Returns the answer."""
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, r.text
    answer = r.json()
    assert answer["applied"] is True and answer["kind"] in ("change", "draft") and not word_problems(answer["message"])
    return answer


def refused(client, store, path: str, body, status: int, *says: str) -> str:
    """A POST that must be refused with this status and these words, and leave every record as it was. Returns the
    detail."""
    before = held(store)
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, r.text
    detail = r.json()["detail"]
    assert r.json()["applied"] is False and held(store) == before
    for words in says:
        assert words in detail, detail
    if status != 422:
        assert detail.endswith(NOTHING_DONE), detail
        assert not word_problems(detail), (word_problems(detail), detail)
    return detail


def release_for_seal(store, contract_id: str, approved_by: str = "RNE-1001", reply_version: int = 1) -> None:
    """A contract released by the legal system, as its record, for a test of the office system alone."""
    store.data[APPROVALS][contract_id] = seal_approval(
        contract_id, approved_by, store.settings.company_today.isoformat(), reply_version)
