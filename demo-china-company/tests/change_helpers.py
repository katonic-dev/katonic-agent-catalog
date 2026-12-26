"""What the tests of the changes share: a company on any date, a call that must be carried out, a call that must be
refused and leave every record as it was, and the check of the words of a message."""
import json
import re
from contextlib import contextmanager
from datetime import date, timedelta

from fastapi.testclient import TestClient

from china_company.app import create_app
from conftest import H, make_env
from test_api import LAW_CITED, REAL_NAMES, TIME_WORDS_ZH, WEEKDAY_ZH

NOTHING_DONE = ("未变更任何内容。", "未保存任何内容。", "未发出任何内容。")
BLANKS = ("", "  ", "\t", "\n", "\u00a0", "\u3000", "\u200b", "\ufeff", " \u00a0\t\u200b")
FIRST_DAY, LAST_DAY = date(2026, 12, 25), date(2028, 12, 31)


@contextmanager
def company_on(day: str, **env):
    """A client and the store of a company whose date is this day."""
    app = create_app(make_env(CHINA_TODAY=day, **env))
    with TestClient(app) as client:
        yield client, app.state.ctx.store


def every_day(store, step: int = 1):
    """The company of this store on each day from 2026-12-25 to 2028-12-31, with its starting data: one app and one
    client serve them all. Gives the day; with a step, every step-th day."""
    first = store.settings.company_today
    try:
        for n in range(0, (LAST_DAY - FIRST_DAY).days + 1, step):
            store.settings.company_today = FIRST_DAY + timedelta(days=n)
            store.reset()
            yield store.settings.company_today
    finally:
        store.settings.company_today = first
        store.reset()


def held(store) -> str:
    """Everything the store holds: the records and the counters."""
    return json.dumps([store.data, store.counters], ensure_ascii=False, sort_keys=True)


def word_problems(text: str) -> list:
    """The words no text of the company may hold, and the characters that are not of the simplified form."""
    found = [w for w in TIME_WORDS_ZH + REAL_NAMES if w in text]
    found += [m.group(0) for m in (re.search(WEEKDAY_ZH, text), re.search(LAW_CITED, text)) if m]
    for ch in sorted(set(re.findall(r"[\u4e00-\u9fff]", text))):
        try:
            ch.encode("gb2312")
        except UnicodeEncodeError:
            found.append(ch)
    return found


def space_problems(text: str) -> list:
    """The ids that stand against a Chinese character with no space between them. A refusal on a duplicate invoice
    repeats the sentence of the review read, which writes the other claim without the space."""
    text = text.replace("同一号码也在BXD-", "同一号码也在 BXD-")
    return re.findall(r"[\u4e00-\u9fff][A-Z]{2,4}-\d+|[A-Z]{2,4}-\d+[\u4e00-\u9fff]", text)


def made(client, path: str, body: dict) -> dict:
    """A POST that must be carried out. Returns the answer."""
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, r.text
    answer = r.json()
    assert answer["applied"] is True and answer["kind"] in ("change", "draft") and not word_problems(answer["message"])
    assert not space_problems(answer["message"]), answer["message"]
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
        assert not space_problems(detail), (space_problems(detail), detail)
    return detail
