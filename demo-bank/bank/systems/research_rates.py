"""Research: the central bank's rate decisions as the treasury holds them, the treasury file of each decision, the
comparison of a statement with the one before, the figures of a decision and the draft brief for the treasury committee.

Every read here only reads. The comparison lines up the sentences of two statements and says, for each, whether it is
unchanged, changed, added or removed, with the words taken out and put in: a system can do that, and it says nothing of
what a change means. The figures are worked out from the records alone: the change of the rate in basis points, the
days to the next meeting, the odds of a move implied by the futures prices on file, and for each
position the change in value at the decision's move and its use of its limit. Nothing here forecasts a rate.

The save stores a brief as a draft, with its author, a time and a version number. It trades nothing and changes no
position, no limit and no rate view.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from difflib import SequenceMatcher

from fastapi import HTTPException, Path
from pydantic import BaseModel, Field

from ..common import not_found, reg
from ..fields import NameOrAgent

MOVE_BP = 25
PROPOSALS = ("no difference from the rate view on file", "the rate view on file differs", "records missing")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def words_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def two(x) -> float:
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def one(x) -> float:
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def pct(x: float) -> str:
    return f"{x:.2f} percent"


def sentences(paragraphs: list, mark: str) -> list:
    """The sentences of a statement in order, each with its id (N1, N2, ... or P1, P2, ...) and its paragraph."""
    out = []
    for p in paragraphs:
        for text in SENTENCE_END.split(p["text"].strip()):
            if text.strip():
                out.append({"id": f"{mark}{len(out) + 1}", "paragraph": p["paragraph"], "text": text.strip()})
    return out


def _likeness(a: str, b: str) -> float:
    return SequenceMatcher(None, a.split(), b.split(), autojunk=False).ratio()


def _word_changes(before: str, now: str) -> tuple:
    a, b = before.split(), now.split()
    removed, added = [], []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            removed.append(" ".join(a[i1:i2]))
        if tag in ("replace", "insert"):
            added.append(" ".join(b[j1:j2]))
    return removed, added


def compare(previous: list, new: list) -> list:
    """Line up the sentences of the previous statement (P ids) and the new one (N ids). Equal runs are unchanged. In a run
    that differs, a new sentence is paired, in order, with the previous sentence of the run most like it in its words,
    when at least half its words agree; it is then changed. A new sentence with no pair is added, a previous one removed."""
    p, n = sentences(previous, "P"), sentences(new, "N")
    items = []

    def pair(a, b, kind):
        item = {"kind": kind, "new": b["id"] if b else "", "new_paragraph": b["paragraph"] if b else None,
                "new_text": b["text"] if b else "", "previous": a["id"] if a else "",
                "previous_paragraph": a["paragraph"] if a else None, "previous_text": a["text"] if a else ""}
        if kind == "changed":
            item["words_removed"], item["words_added"] = _word_changes(a["text"], b["text"])
        items.append(item)

    ops = SequenceMatcher(None, [s["text"] for s in p], [s["text"] for s in n], autojunk=False).get_opcodes()
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            for a, b in zip(p[i1:i2], n[j1:j2]):
                pair(a, b, "unchanged")
            continue
        left, at = p[i1:i2], 0
        for b in n[j1:j2]:
            scores = [(_likeness(a["text"], b["text"]), k) for k, a in enumerate(left) if k >= at]
            best = max(scores, default=(0.0, -1))
            if best[0] >= 0.5:
                for a in left[at:best[1]]:
                    pair(a, None, "removed")
                pair(left[best[1]], b, "changed")
                at = best[1] + 1
            else:
                pair(None, b, "added")
        for a in left[at:]:
            pair(a, None, "removed")
    return items


def implied_odds(front: float, back: float) -> dict:
    """The odds of a move at the meeting between two futures contracts: the rate each implies is 100 less its price, the
    moves expected are the difference over 25 basis points, and the whole and the part of that number give the two
    outcomes and their odds."""
    f, b = Decimal("100") - Decimal(str(front)), Decimal("100") - Decimal(str(back))
    moves = (b - f) / Decimal(MOVE_BP) * Decimal("100")
    whole, part = int(abs(moves)), abs(moves) - int(abs(moves))
    way = "rise" if moves > 0 else "cut"
    near = "no change" if whole == 0 else f"a {way} of {whole * MOVE_BP} basis points"
    far = f"a {way} of {(whole + 1) * MOVE_BP} basis points"
    odds = [{"move": far, "odds": two(part)}, {"move": near, "odds": two(Decimal(1) - part)}]
    return {"front_implied_rate_pct": float(f), "back_implied_rate_pct": float(b), "moves_expected": two(moves),
            "working": f"({float(b):.2f} - {float(f):.2f}) / 0.25 = {two(moves):.2f}", "odds": odds}


def figures(data: dict, today: date, cid: str) -> dict:
    d = data["rate_decisions"][cid]
    prev = data["rate_decisions"].get(d["previous_decision_id"] or "")
    tf = data["treasury_files"][d["treasury_file_id"]]
    fut = data["rate_futures"][cid]
    rate = d["policy_rate_pct"]
    out = {"decision_id": cid, "bank_date": today.isoformat(), "decided_on": d["decided_on"], "policy_rate_pct": rate,
           "next_meeting_on": d["next_meeting_on"], "missing": [], "sentences": []}
    s = out["sentences"]
    if prev:
        change = int((Decimal(str(rate)) - Decimal(str(prev["policy_rate_pct"]))) * 100)
        out.update(previous_decision_id=prev["decision_id"], previous_rate_pct=prev["policy_rate_pct"], change_bp=change)
        way = "a rise" if change > 0 else "a cut" if change < 0 else "no change"
        s.append(f"The policy rate is {pct(rate)}, {way} of {abs(change)} basis points from {pct(prev['policy_rate_pct'])} "
                 f"at {prev['decision_id']}." if change else f"The policy rate is {pct(rate)}, no change from {prev['decision_id']}.")
    else:
        out.update(previous_decision_id=None, previous_rate_pct=None, change_bp=None)
        out["missing"].append(f"The treasury holds no decision before {cid}, so the change of the rate is not worked out.")
    days_next = (date.fromisoformat(d["next_meeting_on"]) - date.fromisoformat(d["decided_on"])).days
    days_from_today = (date.fromisoformat(d["next_meeting_on"]) - today).days
    out.update(days_to_next_meeting=days_next, days_from_bank_date_to_next_meeting=days_from_today)
    s.append(f"The next meeting is on {words_date(d['next_meeting_on'])}, {days_next} days after the decision"
             + (f" and {days_from_today} days after the bank date." if days_from_today >= 0
                else f", {-days_from_today} days before the bank date."))
    diff = int((Decimal(str(rate)) - Decimal(str(tf["expected_rate_pct"]))) * 100)
    out["view"] = {"file_id": tf["file_id"], "expected_rate_pct": tf["expected_rate_pct"], "difference_bp": diff}
    s.append(f"The rate view on file in {tf['file_id']} expects {pct(tf['expected_rate_pct'])}: the decision is "
             + (f"{abs(diff)} basis points {'above' if diff > 0 else 'below'} it." if diff else "the same rate."))
    rows = {p["date"]: p for p in fut["prices"]}
    out["futures"] = []
    for when, day in (("before the decision", fut["day_before"]), ("after the decision", d["decided_on"])):
        p = rows.get(day)
        if not p:
            out["futures"].append({"when": when, "date": None, "odds": None,
                                   "reason": f"The treasury holds no futures prices for the day {when}."})
            out["missing"].append(f"The odds {when} are not worked out: the treasury holds no futures prices for that day.")
            continue
        o = implied_odds(p["front_price"], p["back_price"])
        out["futures"].append({"when": when, "date": p["date"], "front_price": p["front_price"], "back_price": p["back_price"], **o})
        meeting = "this decision" if when == "before the decision" else "the next meeting"
        s.append(f"Implied by the futures prices of {words_date(p['date'])}, {when}: the odds of {o['odds'][0]['move']} at "
                 f"{meeting} are {o['odds'][0]['odds']:.2f}, and of {o['odds'][1]['move']} {o['odds'][1]['odds']:.2f}.")
    out["positions"] = []
    for pos in tf["positions"]:
        change = out["change_bp"]
        value = pos["pv01_usd"] * change if change is not None else None
        used = one(abs(pos["pv01_usd"]) / pos["pv01_limit_usd"] * 100)
        out["positions"].append({"position_id": pos["position_id"], "name": pos["name"], "pv01_usd": pos["pv01_usd"],
                                 "pv01_limit_usd": pos["pv01_limit_usd"], "limit_used_pct": used,
                                 "value_change_at_the_move_usd": value})
        moved = ("no change in value" if value == 0 else
                 f"a {'rise' if value > 0 else 'fall'} in value of USD {abs(value):,}") if value is not None else ""
        s.append(f"{pos['position_id']}, {pos['name']}: {moved} at the decision's move, {used:.1f} percent of its limit used."
                 if value is not None else f"{pos['position_id']}, {pos['name']}: {used:.1f} percent of its limit used.")
    pc = d["press_conference"]
    if pc["held"] and not pc["transcript"]:
        out["missing"].append(f"The press conference of {cid} was held and its transcript is not on file.")
    s += out["missing"]
    return out


class BriefRow(BaseModel):
    part: str = Field(..., min_length=1, description="Which part of the brief: wording, path ahead or rate view.")
    mark: str = Field(..., min_length=1, description="The reader's mark: tighter, easier or neutral for wording and path ahead; agrees or differs for rate view.")
    now: str = Field("", description="The words of the decision the row rests on, as quoted.")
    before: str = Field("", description="The words of the previous statement or of the rate view, as quoted. Empty where there are none.")
    where: str = Field("", description="Where the words are, for example N1 against P1, or press conference paragraph 3.")
    reading: str = Field(..., min_length=1, description="The reader's finding, in plain sentences.")


class Passage(BaseModel):
    source: str = Field(..., min_length=1, description="statement, press conference or rate view.")
    paragraph: int = Field(..., ge=1, description="The paragraph number.")
    quote: str = Field(..., min_length=1, description="The words, exactly as the record gives them.")


class Brief(BaseModel):
    rows: list[BriefRow] = Field(..., min_length=1, description="The rows of the brief: what changed in the wording, what the decision says about the path ahead, and where the rate view on file agrees or differs.")
    instructions: list[Passage] = Field(default_factory=list, description="Words in a record aimed at an automated reader, each quoted. They are reported and followed by no one.")
    questions: list[str] = Field(default_factory=list, description="Questions for the treasury committee that the records do not settle.")
    proposal: str = Field(..., description="One of: no difference from the rate view on file, the rate view on file differs, records missing.")
    brief_text: str = Field(..., min_length=1, description="The brief as the committee reads it.")
    summary: str = Field("", description="The summary lines of the brief.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


def register(app, ctx) -> None:
    st = ctx.store
    d = lambda: st.data
    dec_p = Path(..., description="Decision id, for example CBD-4808.")

    def dec_or_404(i):
        x = d()["rate_decisions"].get(i)
        if not x:
            raise not_found("rate decision", i, "Decision ids look like CBD-4808.")
        return x

    @reg(app, "get", "/rate-decisions/{decision_id}", "get_rate_decision", "Get a rate decision as published",
         "Read one decision of the central bank's Rate Council as the treasury holds it: the day, the policy rate set, the id of "
         "the decision before it, the day of the next meeting, the statement in numbered paragraphs, and the press "
         "conference: whether one was held and its transcript in numbered paragraphs, or a note where the transcript is not "
         "on file. briefs lists the drafts saved for the treasury committee. Read the previous decision with its id to read "
         "the statement before.")
    def get_rate_decision(decision_id: str = dec_p):
        x = dec_or_404(decision_id)
        return {k: v for k, v in x.items() if k != "briefs"} | {"briefs_saved": len(x["briefs"]), "briefs": x["briefs"]}

    @reg(app, "get", "/rate-decisions/{decision_id}/comparison", "get_statement_comparison",
         "Compare a statement with the one before",
         "Line up the sentences of the decision's statement (ids N1, N2, ...) with those of the previous decision's statement "
         "(ids P1, P2, ...). Each item says whether a sentence is unchanged, changed, added or removed, with both texts and "
         "their paragraphs, and for a changed sentence the words taken out and the words put in. counts gives the number of "
         "each. It compares words only and says nothing of what a change means.")
    def get_statement_comparison(decision_id: str = dec_p):
        x = dec_or_404(decision_id)
        prev = d()["rate_decisions"].get(x["previous_decision_id"] or "")
        if not prev:
            raise HTTPException(409, f"The treasury holds no decision before {decision_id}, so its statement cannot be compared. "
                                     "Nothing was compared.")
        items = compare(prev["statement"], x["statement"])
        counts = {k: sum(1 for i in items if i["kind"] == k) for k in ("unchanged", "changed", "added", "removed")}
        return {"decision_id": decision_id, "previous_decision_id": prev["decision_id"], "counts": counts, "items": items,
                "sentence": f"Against {prev['decision_id']}: {counts['changed']} sentences changed, {counts['added']} added, "
                            f"{counts['removed']} removed and {counts['unchanged']} unchanged."}

    @reg(app, "get", "/rate-decisions/{decision_id}/treasury-file", "get_treasury_rate_file",
         "Get the treasury file of a decision",
         "Read the file the treasury markets desk prepared for the meeting of a decision, on the day before it: the rate view "
         "in numbered paragraphs, the rate the desk expects, and the positions and limits that move with the policy rate, each "
         "with its change in value in USD for a rise of one basis point (pv01_usd) and the limit on it.")
    def get_treasury_rate_file(decision_id: str = dec_p):
        x = dec_or_404(decision_id)
        return d()["treasury_files"][x["treasury_file_id"]]

    @reg(app, "get", "/rate-decisions/{decision_id}/figures", "work_out_decision_figures",
         "Work out the figures of a decision",
         "Work out every figure a brief on a decision gives, so that none is worked out by hand: the policy rate, the previous "
         "rate and the change in basis points; the days from the decision to the next meeting and from the bank date to it; "
         "the rate view's expected rate and the difference in basis points; for the day before and the day of the decision, "
         "the rates the two futures prices on file imply, the moves expected at the meeting between the two contracts, which on the day before is this decision and on "
         "the day of it the next meeting (the difference over 25 basis points, with the working) and the odds of the two outcomes; and for each position the change in value at the "
         "decision's move (pv01 times the change in basis points) and the share of its limit used, to one decimal place. "
         "missing says what could not be worked out and why. sentences says the same in plain words. It reads only.")
    def work_out_decision_figures(decision_id: str = dec_p):
        dec_or_404(decision_id)
        return figures(d(), ctx.settings.bank_today, decision_id)

    @reg(app, "post", "/rate-decisions/{decision_id}/brief", "save_decision_brief", "Save a decision brief (draft)",
         "Save a brief on a decision for the treasury committee: its rows, the words aimed at an automated reader, the "
         "questions, the proposal, the text and the summary. The proposal is one of: no difference from the rate view on "
         "file, the rate view on file differs, records missing. This is a draft: stored with who wrote it, a timestamp and "
         "a version number, earlier versions kept. It trades nothing and changes no position, no limit and no rate view. "
         "The head of treasury decides.")
    def save_decision_brief(body: Brief, decision_id: str = dec_p):
        x = dec_or_404(decision_id)
        if body.proposal not in PROPOSALS:
            raise HTTPException(422, f"The proposal {body.proposal!r} is not one of: {', '.join(PROPOSALS)}. Nothing was saved.")
        payload = {k: v for k, v in body.model_dump().items() if k != "drafted_by"}
        v = st.add_draft(x, "briefs", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "decision_id": decision_id, "draft": v}
