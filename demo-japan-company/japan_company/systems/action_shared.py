"""What every change made by a named member of staff needs, whichever system it is in: the name with a blank refused,
the person looked up in the registry, the check of who may do it, the saved version it rests on, the note an open point
asks for, a refusal in the company's wording, and the record of who acted and on which date.

A refusal gives the reason and ends by saying that nothing was done. The word for what was not done (変更, 記録, 決定,
送信, 記帳, 手配, 登録, 保存) is the `done` of each function here: 変更 gives 何も変更していません。

`d` is the data of the store. Nothing here writes to it.
"""

from __future__ import annotations

import unicodedata
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, Field

from ..common import conflict, not_found
from ..seed_registry import department_of, employee_of, named
from .text_shared import joined

OPEN_MARKS = ("要確認", "文中の指示")  # the marks of a finding a person has to settle
OPEN_WORDING = "文面に要確認の指摘があります"  # how a proposal says that such a finding is there
_UNSEEN = "\u115f\u1160\u2800\u3164\uffa0"  # characters that show nothing and that Unicode does not count as spaces


def unseen(ch: str) -> bool:
    """Whether a character shows nothing: a space of any width, a zero-width one, a line break, a control character."""
    return ch.isspace() or ch in _UNSEEN or unicodedata.category(ch) in ("Cc", "Cf")


def tidy(text) -> str:
    """The text without what shows nothing at either end: spaces of any width, tabs, line breaks, a non-breaking or a
    zero-width space, control characters. A text of nothing else gives an empty one."""
    text = str(text if text is not None else "")
    start, end = 0, len(text)
    while start < end and unseen(text[start]):
        start += 1
    while end > start and unseen(text[end - 1]):
        end -= 1
    return text[start:end]


def _written(value: str) -> str:
    """The text, tidied. Half of a surrogate pair is no character: it could be saved but never sent in an answer."""
    if any("\ud800" <= ch <= "\udfff" for ch in value):
        raise ValueError("文字として読めない符号が含まれています")
    return tidy(value)


def _staff(value: str) -> str:
    text = _written(value).upper()
    if not text:
        raise ValueError("社員番号が空欄です。社員番号（MNE-）を書いてください")
    return text


def _filled(value: str) -> str:
    text = _written(value)
    if not text:
        raise ValueError("空欄です。内容を書いてください")
    return text


# The types of the fields of a body: every text a caller writes is one of the first three. A blank StaffId or Words
# is refused with 422; a blank Note is an empty text.
StaffId = Annotated[str, AfterValidator(_staff)]
Words = Annotated[str, AfterValidator(_filled)]
Note = Annotated[str, AfterValidator(_written)]
VersionNumber = Annotated[int, Field(strict=True, ge=1, le=9999)]


def nothing(done: str) -> str:
    """The last sentence of a refusal: 変更 -> 何も変更していません。"""
    return f"何も{done}していません。"


def refuse(reason: str, done: str) -> HTTPException:
    """The 409 of a change a rule or the state of the record forbids: the reason, then that nothing was done."""
    return conflict(reason.rstrip("。") + "。" + nothing(done))


def who(person: dict) -> str:
    """A member of staff as a refusal names them: 大西正樹（MNE-1601）."""
    return f"{person['name']}（{person['id']}）"


def staff_or_404(d: dict, ident: str, done: str) -> dict:
    """The employee of the registry with this number. A name typed in place of a number is not held either."""
    person = employee_of(d, tidy(ident))
    if person is None:
        raise not_found("社員", tidy(ident) or "空欄", "社員の番号は MNE- で始まります。" + nothing(done))
    return person


def head_of(d: dict, department_id: str) -> dict:
    """The head of a department (部署長), from the registry."""
    return employee_of(d, department_of(d, department_id)["head_id"])


def only_person(person: dict, allowed: dict, what: str, rule: str, done: str) -> None:
    """Refuses anyone but the one person a rule names for this record. what is the act: SSN-5101 の承認."""
    if person["id"] != allowed["id"]:
        raise refuse(f"{rule} により、{what}は{who(allowed)}が行います。{who(person)}は行えません", done)


def only_department(d: dict, person: dict, department_id: str, what: str, rule: str, done: str) -> None:
    """Refuses anyone who is not in the department a rule names."""
    if person["department_id"] != department_id:
        name = department_of(d, department_id)["name"]
        raise refuse(f"{rule} により、{what}は{name}の者が行います。{who(person)}は{name}の者ではありません", done)


def saved_version(record: dict, field: str, version: int, kind: str, done: str) -> dict:
    """The saved draft a change names. field is the list of drafts on the record, kind what the company calls one:
    チェック結果. The version says what a person read; it proves nothing, so the system still measures again."""
    held = record.get(field) or []
    found = next((v for v in held if v["version"] == version), None)
    if found is None:
        there = f"保存されているのは{len(held)}版です" if held else "まだ1件も保存されていません"
        raise refuse(f"{record['id']} に第{version}版の{kind}はありません。{there}", done)
    return found


def open_points(version: dict) -> int:
    """How many findings of a saved version a person has to settle. A proposal that says there is one counts as one."""
    marked = sum(1 for f in version.get("findings") or [] if f.get("mark") in OPEN_MARKS)
    return marked or int(OPEN_WORDING in str(version.get("proposal") or ""))


def note_for_open_points(record: dict, field: str, version: dict, note: str, kind: str, done: str,
                         how: str = "note に書いてください") -> None:
    """Refuses a change when no note says how the findings to settle were settled: those of the version it names and of
    every version saved after it. A finding belongs to the record, so naming an older version does not hide it. how
    ends the refusal: where the note is written."""
    counts = {v["version"]: open_points(v) for v in record.get(field) or [] if v["version"] >= version["version"]}
    found = [n for n, count in counts.items() if count]
    if found and not tidy(note):
        later = "" if version["version"] in found else f"示した第{version['version']}版より後の"
        raise refuse(f"{later}{joined([f'第{n}版' for n in found])}の{kind}には、文面の確認が必要な指摘が{sum(counts.values())}件あります。"
                     f"どのように確認したかを {how}", done)


def acted(st, person: dict) -> dict:
    """Who acted and on which day, to keep in the record of a change. The day is the company date: the company has a
    date and no clock."""
    return {"by": person["id"], "by_name": named(st.data, person["id"]), "on": st.settings.company_today.isoformat()}


def applied(message: str, **fields) -> dict:
    """The answer of a change that was made."""
    return {"applied": True, "kind": "change", **fields, "message": message}
