"""Regulatory returns: what is owed to the regulator and when, each line set beside the records it is built from."""

from __future__ import annotations

from datetime import date

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..seed_returns import by_the_records

KEY = "returns"
TITLE = "Regulatory returns"
LINE = ("The returns the insurer owes its regulator, with their due dates, and each prepared line set beside the figure the "
        "policy and claims records give.")

RETURN = Path(..., description="Return id, for example RET-8801.")


class Review(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What the check found, with the line codes and the record ids behind the difference.")
    recommendation: str = Field("", description="What a person should do before the return is filed.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class Correction(ForgivingModel):
    line: str = Field(..., min_length=1, description="The line code, for example P2.")
    value: float = Field(..., description="The corrected figure for the line.")
    reason: str = Field(..., min_length=1, description="Why the figure is changed, with the record ids.")
    corrected_by: str = Field(..., min_length=1, description="The person who corrects the line.")


class Filing(ForgivingModel):
    filed_by: str = Field(..., min_length=1, description="The person who files the return.")
    reference: str = Field("", description="The regulator's reference for the filing, when there is one.")


def check(data: dict, ret: dict) -> dict:
    figures = by_the_records(data, ret)
    rows = [{"line": l["line"], "label": l["label"], "prepared": l["prepared"], "by_the_records": figures[l["line"]]["value"],
             "difference": round(l["prepared"] - figures[l["line"]]["value"], 2), "agrees": l["prepared"] == figures[l["line"]]["value"],
             "records": figures[l["line"]]["records"]} for l in ret["lines"]]
    return {"return_id": ret["return_id"], "period_start": ret["period_start"], "period_end": ret["period_end"], "lines": rows,
            "lines_that_differ": [r["line"] for r in rows if not r["agrees"]], "agrees_with_the_records": all(r["agrees"] for r in rows)}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="Simulated. The returns Thornmere Mutual Insurance owes the Meridia Insurance Authority, a "
                                  "regulator that does not exist: a premium return and a claims return, each a list of lines "
                                  "prepared from the policy and claims records. The system counts the days to the due date and "
                                  "works every line out again from the records. A review is a draft; correcting a line and "
                                  "recording a filing are changes for a named person. Nothing is sent anywhere.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today

    def one(return_id: str) -> dict:
        r = d()["rt_returns"].get(return_id)
        if not r:
            raise not_found("return", return_id, "Use list_returns to find ids.")
        return r

    def timing(r: dict) -> dict:
        days = (date.fromisoformat(r["due_on"]) - today()).days
        filed = r["status"] == "filed"
        return {"days_to_the_due_date": None if filed else days, "overdue": not filed and days < 0,
                "filed_late": filed and r["filed_on"] > r["due_on"]}

    @reg(app, "get", "/returns", "list_returns", "List the regulatory returns",
         "List the returns: the id, the name, the regulator, the period, the due date, the status (prepared or filed), the days "
         "to the due date counted from the insurer date, and whether the return is overdue or was filed late.")
    def list_returns():
        return listing([{k: v for k, v in r.items() if k not in ("lines", "corrections", "review_drafts")} | timing(r) for r in d()["rt_returns"].values()])

    @reg(app, "get", "/returns/{return_id}", "get_return", "Get one regulatory return",
         "Read one return: the period, the due date with the days counted, the status, every line with its code, its label and "
         "the figure prepared, and each correction made to a line with who made it and why.")
    def get_return(return_id: str = RETURN):
        r = one(return_id)
        return {k: v for k, v in r.items() if k != "review_drafts"} | timing(r)

    @reg(app, "get", "/returns/{return_id}/check", "check_return_against_records", "Check a return against the records",
         "Work every line of one return out again from the policy and claims records as they stand now, for the period of the "
         "return, and set it beside the figure prepared: the difference, whether the two agree, and the ids of the records "
         "behind the figure. It names the lines that differ. Use these figures and add up nothing yourself. It saves nothing "
         "and changes nothing.")
    def check_return_against_records(return_id: str = RETURN):
        return {**check(d(), one(return_id)), "as_at": today().isoformat(), "saved": False}

    @reg(app, "get", "/returns/{return_id}/reviews", "list_return_review_drafts", "List the reviews saved on a return",
         "Read every review saved on one return, each with its version number, who wrote it and when. A review is somebody's "
         "draft and changes no line of the return.")
    def list_return_review_drafts(return_id: str = RETURN):
        return listing(one(return_id)["review_drafts"])

    @reg(app, "post", "/returns/{return_id}/reviews", "save_return_review", "Save a review of a return (draft)",
         "Save a review of one return: the finding and what a person should do before it is filed. This is a draft: stored with "
         "who wrote it, a time and a version number, earlier versions kept. It corrects no line and files nothing.")
    def save_return_review(body: Review, return_id: str = RETURN):
        r = one(return_id)
        with st.lock:
            v = st.add_draft(r, "review_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/returns/{return_id}/lines", "correct_return_line", "Correct one line of a return (change)",
         "Change the prepared figure of one line. This is a change and needs the name of the person who makes it and the reason. "
         "The figure before is kept with the correction. Refused with 409 when the return is filed or has no such line. A total "
         "line is not worked out again: correct it as well, and read check_return_against_records afterwards.")
    def correct_return_line(body: Correction, return_id: str = RETURN):
        r = one(return_id)
        if r["status"] == "filed":
            raise conflict(f"Return {return_id} is filed. Nothing was changed.")
        line = next((l for l in r["lines"] if l["line"] == body.line), None)
        if not line:
            raise conflict(f"Return {return_id} has no line {body.line}. Its lines are: {', '.join(l['line'] for l in r['lines'])}. Nothing was changed.")
        with st.lock:
            r["corrections"].append({"line": body.line, "from": line["prepared"], "to": body.value, "reason": body.reason,
                                     "by": {"name": body.corrected_by}, "on": today().isoformat()})
            line["prepared"] = body.value
            st.save()
        return {"applied": True, "kind": "change", "return_id": return_id, "line": line}

    @reg(app, "post", "/returns/{return_id}/filing", "record_return_filed", "Record that a return was filed (change)",
         "Record that a person has filed the return with the regulator. This is a change and needs that person's name. The "
         "simulator sends nothing anywhere. Refused with 409 when the return is already filed, and when a line still differs "
         "from the records: the answer names the lines. The return is filed on the insurer date, and the answer says whether "
         "that is after the due date.")
    def record_return_filed(body: Filing, return_id: str = RETURN):
        r = one(return_id)
        if r["status"] == "filed":
            raise conflict(f"Return {return_id} is already filed. Nothing was changed.")
        differ = check(d(), r)["lines_that_differ"]
        if differ:
            raise conflict(f"Return {return_id} differs from the records on lines {', '.join(differ)}. It cannot be filed. Nothing was changed.")
        with st.lock:
            r.update(status="filed", filed_on=today().isoformat(), filed_by={"name": body.filed_by, "reference": body.reference})
            st.save()
        return {"applied": True, "kind": "change", "return_id": return_id, "status": "filed", **timing(r)}

    return app
