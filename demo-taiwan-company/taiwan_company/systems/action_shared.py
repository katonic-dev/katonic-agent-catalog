"""What every change needs, whichever system makes it: the text of a body with blanks refused, the employee who acts and
the place that person holds, the saved version a change rests on, a refusal in the company's words, and the record of
who did what and when.

A change names the person as an employee id (RNE-). The department, its head and the manager come from the registry. It
also names the saved version it rests on; the system measures the record again itself. A refusal gives the reason and
the rule, and ends by saying that nothing was done. The day of a change is the company date.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from datetime import date
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, BeforeValidator, ConfigDict, Field

from ..common import conflict, not_found
from ..seed_registry import department_of, employee_of
from .text_shared import TrimmedModel

NOTHING_CHANGED = "未變更任何內容。"
NOTHING_SAVED = "未儲存任何內容。"
GENERAL_OFFICE, LEGAL, FINANCE, OFFICE = "RND-1", "RND-2", "RND-5", "RND-6"   # the general manager heads RND-1
RAISED_MARKS = ("需關注", "文中指令")   # the marks of a finding that a person must answer with a note
MOST_VERSIONS = 100000


# ---------------------------------------------------------------- the text of a body

def visible(text) -> str:
    """The text without the blanks around it. Spaces, tabs, line ends, a non-breaking or a full-width space and
    characters of no width are blanks, so a text of blanks alone is empty."""
    text = str(text or "")
    shown = [i for i, ch in enumerate(text) if unicodedata.category(ch)[0] not in "ZC"]
    return text[shown[0]:shown[-1] + 1] if shown else ""


def _required(text: str) -> str:
    text = visible(text)
    if not text:
        raise ValueError("此欄位不得空白")
    return text


def _day(text: str) -> str:
    text = visible(text)
    if not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("日期應寫作 YYYY-MM-DD，年份在2000至2099之間，不含時間")
    try:
        date.fromisoformat(text)
    except ValueError:
        raise ValueError("日曆上沒有這個日期") from None
    return text


def _not_a_truth_value(value):
    if isinstance(value, bool):
        raise ValueError("版本號應為整數")
    return value


Required = Annotated[str, Field(min_length=1), AfterValidator(_required)]   # an employee id, a reason: never blank
Note = Annotated[str, AfterValidator(visible)]                              # may be left out; blanks alone are no note
Day = Annotated[str, Field(min_length=1), AfterValidator(_day)]             # YYYY-MM-DD, a day the calendar has
Version = Annotated[int, Field(ge=1, le=MOST_VERSIONS), BeforeValidator(_not_a_truth_value)]


class StrictPart(TrimmedModel):
    """An object inside a body, such as a line. A name it does not have is refused: the check of unknown names that
    every operation makes reads only the outer fields of a body."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


# ---------------------------------------------------------------- the person who acts

def staff_or_404(d: dict, ident, ending: str = NOTHING_CHANGED) -> dict:
    """The employee an id names, as the registry holds them, or 404."""
    key = visible(ident).upper()
    person = employee_of(d, key)
    if person is None:
        raise not_found("員工", key, f"員工編號以 RNE- 開頭。{ending}")
    return person


def head_of(d: dict, department_id: str) -> dict:
    """The employee who heads a department. head_of(d, GENERAL_OFFICE) is the general manager."""
    return employee_of(d, department_of(d, department_id)["head_id"])


def manager_of(d: dict, person: dict) -> dict | None:
    """The person's manager, or None for the general manager."""
    return employee_of(d, person["manager_id"])


def is_of(person: dict, department_id: str) -> bool:
    return person["department_id"] == department_id


def called(person: dict) -> str:
    """A person as a refusal names them: 行政部經理鄭文彥（RNE-1401）."""
    return f"{person['title']}{person['name']}（{person['id']}）"


# ---------------------------------------------------------------- a refusal

def refusal(reasons, ending: str = NOTHING_CHANGED) -> HTTPException:
    """The 409 for a change a rule forbids: one reason or a list of them, then the words that nothing was done."""
    reasons = [reasons] if isinstance(reasons, str) else list(reasons)
    return conflict("".join(r.rstrip("。") + "。" for r in reasons) + ending)


def refuse_if(reasons: list, ending: str = NOTHING_CHANGED) -> None:
    """Refuse with every reason of the list in one answer; an empty list lets the change go on."""
    if reasons:
        raise refusal(reasons, ending)


# ---------------------------------------------------------------- the saved version a change rests on

def version_or_409(record_id: str, versions: list, number: int, what: str, *, corrections: list = (),
                   correction: str = "修改", rule: str = "", ending: str = NOTHING_CHANGED) -> dict:
    """The saved version with this number, or 409 when the record does not hold it or a correction came after it.

    what names the draft, such as 審核意見. Each entry of corrections gives versions_before: how many versions were
    saved when the record was corrected. Only a version saved after the last correction counts. correction is the
    word for it, and rule the rule that asks for the later version."""
    held = next((v for v in versions if v["version"] == number), None)
    if held is None:
        raise refusal(f"{record_id} 上沒有第{number}版{what}，已儲存的{what}共{len(versions)}版", ending)
    if corrections and number <= corrections[-1]["versions_before"]:
        raise refusal(f"{record_id} 的第{number}版{what}儲存於{correction}之前，不能作為依據"
                      + (f"（{rule}）" if rule else "") + f"。請先儲存{correction}之後的{what}", ending)
    return held


def raised(version: dict) -> list:
    """The findings of a saved version that a person must answer: those marked 需關注 or 文中指令."""
    return [f for f in version.get("findings") or [] if f.get("mark") in RAISED_MARKS]


def note_reasons(version: dict, note: str, what: str, rule: str) -> list:
    """The reason to refuse when the version carries raised findings and the note is blank; otherwise an empty list."""
    found = raised(version)
    if not found or visible(note):
        return []
    counts = "、".join(f"{mark}{n}項" for mark in RAISED_MARKS if (n := sum(f["mark"] == mark for f in found)))
    return [f"第{version['version']}版{what}的發現中有{counts}。依 {rule} 應在 note 寫明理由"]


# ---------------------------------------------------------------- the record of who did what and when

def today_of(st) -> str:
    """The company date, as YYYY-MM-DD."""
    return st.settings.company_today.isoformat()


def done_by(st, verb: str, person: dict) -> dict:
    """Who did it and on which day: done_by(st, "approved", person) gives approved_by and approved_on."""
    return {f"{verb}_by": person["id"], f"{verb}_on": today_of(st)}


def entries(d: dict, record_set: str, record_id: str) -> list:
    """The entries a record set keeps for one record, oldest first. A read uses this: it adds nothing to the data."""
    return d.get(record_set, {}).get(record_id, [])


def keep(d: dict, record_set: str, record_id: str, entry: dict) -> dict:
    """Add an entry for one record, as a copy, so that a later change of the record leaves the entry as it was."""
    held = copy.deepcopy(entry)
    d.setdefault(record_set, {}).setdefault(record_id, []).append(held)
    return held


def applied(st, message: str, **more) -> dict:
    """Save the state and give the answer of a change that was made. Call it last, under st.lock."""
    st.save()
    return {"applied": True, "kind": "change", **copy.deepcopy(more), "message": message}
