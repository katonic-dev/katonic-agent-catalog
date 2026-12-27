"""What every change needs, whichever system makes it: the text of a body with blanks refused, the employee who acts and
the department that person belongs to, the saved version a change rests on, a refusal in the company's words, and the
record of who did what and when.

A change names the person as an employee id (LCE-). The department and its head come from the registry. It also names
the saved version it rests on, which must be the latest one; the system measures the record again itself. A refusal
gives the reason and the rule, and ends by saying that nothing was done. The day of a change is the company date.
"""

from __future__ import annotations

import copy
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, BeforeValidator, ConfigDict, Field

from ..common import conflict, not_found
from ..seed_registry import department_of, employee_of
from .text_shared import TrimmedModel, blank_character, is_blank

NOTHING_CHANGED = "未变更任何内容。"
NOTHING_SAVED = "未保存任何内容。"
NOTHING_SENT = "未发出任何内容。"
GENERAL_OFFICE = "LCD-1"                # the general manager heads it
RAISED_MARKS = ("需关注", "文中指令")   # the marks of a finding that a person must answer with a note
MOST_VERSIONS = 100000
MOST_ID = 40                            # the characters of an employee id

# What makes any body of these operations answer 422, in the words of a description. A description writes the causes of
# its own fields after them.
BODY_CAUSES = "缺少必填字段、发送了其他字段、字段类型不符或含有无法识别的字符"
PERSON_CAUSES = f"员工编号为空白或超过{MOST_ID}个字"
VERSION_CAUSES = f"版本号不是正整数或大于{MOST_VERSIONS}"


# ---------------------------------------------------------------- the text of a body

def visible(text) -> str:
    """The text without the blanks around it. Spaces, tabs, line ends, a non-breaking or a full-width space and
    characters of no width are blanks, so a text of blanks alone is empty."""
    text = str(text or "")
    if is_blank(text):
        return ""
    shown = [i for i, ch in enumerate(text) if not blank_character(ch)]
    return text[shown[0]:shown[-1] + 1]


def _required(text: str) -> str:
    text = visible(text)
    if not text:
        raise ValueError("此字段不得为空白")
    return text


def _not_a_truth_value(value):
    if isinstance(value, bool):
        raise ValueError("版本号应为整数")
    return value


StaffId = Annotated[str, Field(min_length=1, max_length=MOST_ID), AfterValidator(_required)]   # LCE-, never blank
Required = Annotated[str, Field(min_length=1), AfterValidator(_required)]                 # a text that is never blank
Note = Annotated[str, AfterValidator(visible)]                 # may be left out; blanks alone are no note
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
        raise not_found("员工", key, f"员工编号以 LCE- 开头。{ending}")
    return person


def head_of(d: dict, department_id: str) -> dict:
    """The employee who heads a department. head_of(d, GENERAL_OFFICE) is the general manager."""
    return employee_of(d, department_of(d, department_id)["head_id"])


def is_of(person: dict, department_id: str) -> bool:
    return person["department_id"] == department_id


def called(person: dict) -> str:
    """A person as a refusal names them: 综合办公室主任罗文博（LCE-1401）."""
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

def latest_or_409(record_id: str, versions: list, number: int, what: str, *, needs_findings: bool = True,
                  rule: str = "", ending: str = NOTHING_CHANGED) -> dict:
    """The saved version with this number, or 409 when it is not the latest one the record holds.

    what names the draft, such as 审核意见, and rule the rule that asks for it. With needs_findings, a version saved
    without findings is refused too: it does not show that anybody read the words. An empty list of findings does."""
    by = f"依 {rule}，" if rule else ""
    if not versions:
        raise refusal(f"{record_id} 上还没有保存{what}", ending)
    last = versions[-1]
    if number > last["version"]:
        raise refusal(f"{record_id} 上没有第{number}版{what}，最新一版为第{last['version']}版", ending)
    if number != last["version"]:
        raise refusal(f"{record_id} 的{what}最新一版为第{last['version']}版，{by}不能以第{number}版作为依据", ending)
    if needs_findings and last.get("findings") is None:
        raise refusal(f"{record_id} 的{what}第{number}版没有附文字阅读者的发现，{by}不能作为依据。"
                      f"请先保存附有发现的{what}", ending)
    return last


def raised(version: dict) -> list:
    """The findings of a saved version that a person must answer: those marked 需关注 or 文中指令."""
    return [f for f in version.get("findings") or [] if f.get("mark") in RAISED_MARKS]


def note_reasons(record_id: str, version: dict, note: str, what: str, rule: str = "") -> list:
    """The reason to refuse when the version carries raised findings and the note is blank; otherwise an empty list."""
    found = raised(version)
    if not found or visible(note):
        return []
    counts = "、".join(f"{mark}{n}项" for mark in RAISED_MARKS if (n := sum(f["mark"] == mark for f in found)))
    by = f"依 {rule}，" if rule else ""
    return [f"{record_id} 的{what}第{version['version']}版的发现中有{counts}。{by}应在 note 中写明对这些发现的处理理由"]


# ---------------------------------------------------------------- the record of who did what and when

def today_of(st) -> str:
    """The company date, as YYYY-MM-DD."""
    return st.settings.company_today.isoformat()


def done_by(st, verb: str, person: dict) -> dict:
    """Who did it and on which day: done_by(st, "decided", person) gives decided_by and decided_on."""
    return {f"{verb}_by": person["id"], f"{verb}_on": today_of(st)}


def entries(d: dict, record_set: str, record_id: str) -> list:
    """The entries a record set keeps for one record, oldest first. A read uses this: it adds nothing to the data.

    The system's seed module gives the record set, empty at the start: a reset of one system puts back only the record
    sets the starting data holds."""
    return d[record_set].get(record_id, [])


def keep(d: dict, record_set: str, record_id: str, entry: dict) -> dict:
    """Add an entry for one record, as a copy, so that a later change of the record leaves the entry as it was."""
    held = copy.deepcopy(entry)
    d[record_set].setdefault(record_id, []).append(held)
    return held


def applied(st, message: str, **more) -> dict:
    """Save the state and give the answer of a change that was made. Call it last, under st.lock."""
    st.save()
    return {"applied": True, "kind": "change", **copy.deepcopy(more), "message": message}
