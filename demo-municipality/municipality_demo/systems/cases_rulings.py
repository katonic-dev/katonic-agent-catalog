"""Cases, the policy and rulings part: the legislation of Meridia and the by-laws of the city (LEG-, BYL-), the
authority's policies (POL-) and the past rulings on its cases (RUL-). Registered on the cases app by cases.build.

The raw reads serve what a reader needs to answer a point of law or policy itself: a search of the sources by words, by
kind, by subject and by a day, which gives ids, headings and dates and never the text; the read of one source paragraph
by paragraph; the versions of a section, each with its dates; and the later treatment of a ruling. None of them says
whether a source applies.

One operation checks an answer before it is given: given the passages a reader means to quote and the day the question is
about, it says for each whether the words are in the source letter for letter, whether the source was in force on that
day (a ruling: decided by then and not set aside or overtaken by then), what replaced it if not, and a ruling's later
treatment. It also counts the days, working days and whole months between two dates. It saves nothing and decides
nothing.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_rulings import KINDS, SUBJECTS
from ..seed_common import days_between, long_date, whole_months_between, working_days_after
from .cases_information import read_date
from .given_text import says_something
from .licensing_shared import holidays_between, join, words

QUOTE_ENDS = " .,;:!?\"'"
DOTS = ("...", "…")
# Words a search passes over: they are in almost every source and find nothing by themselves.
COMMON = {"about", "also", "been", "city", "could", "does", "each", "every", "from", "have", "into", "just", "like",
          "made", "make", "more", "most", "must", "only", "other", "said", "says", "some", "such", "than", "that", "their",
          "them", "then", "there", "these", "they", "this", "those", "want", "what", "when", "where", "which", "while",
          "will", "with", "would", "your"}


def plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def fields_of(source: dict) -> list[tuple[str, str]]:
    """The fields a quote may come from, each on its own: the heading, what a ruling was asked, each paragraph and a
    ruling's outcome."""
    out = [("heading", source.get("heading"))]
    if source.get("kind") == "ruling":
        out.append(("question", source.get("question")))
    out += [(f"paragraph {n}", p) for n, p in enumerate(source.get("paragraphs") or [], start=1)]
    if source.get("kind") == "ruling":
        out.append(("outcome", source.get("outcome")))
    return [(name, plain(text)) for name, text in out if text]


def where_words_are(source: dict, quote: str) -> str | None:
    """The field that holds the words letter for letter, end marks stripped. None when no one field holds them."""
    bare = plain(quote).strip(QUOTE_ENDS)
    if not says_something(bare):
        return None
    return next((name for name, text in fields_of(source) if bare in text), None)


def _hits(wanted: set, text: str) -> int:
    """How many of the words looked for a text holds. A word matches another that starts with it, or that it starts
    with, when the shorter has four letters or more: objection finds objections."""
    have = set(words(text))
    return sum(1 for w in wanted
               if w in have or any(len(min(w, h, key=len)) >= 4 and (h.startswith(w) or w.startswith(h)) for h in have))


def title_of(source: dict) -> str:
    if source["kind"] == "ruling":
        return f"{source['body']}, {source['heading']}"
    return f"{source['instrument']}, {source['number']}, {source['heading']}"


def dates_of(source: dict) -> dict:
    if source["kind"] == "ruling":
        return {"decided_on": source["decided_on"], "decided_written_out": long_date(source["decided_on"])}
    end = source.get("in_force_to")
    return {"in_force_from": source["in_force_from"], "in_force_from_written_out": long_date(source["in_force_from"]),
            "in_force_to": end, "in_force_to_written_out": long_date(end) if end else None}


def dates_sentence(source: dict) -> str:
    if source["kind"] == "ruling":
        return f"decided {long_date(source['decided_on'])}"
    end = source.get("in_force_to")
    return (f"in force from {long_date(source['in_force_from'])}"
            + (f" to {long_date(end)}" if end else ", with no end date recorded"))


class PassageToCheck(ForgivingModel):
    source_id: str = Field(..., min_length=1, description="The source the words come from, by id, for example LEG-2104, "
                                                          "BYL-2207, POL-2305 or RUL-2404.")
    words: str = Field(..., min_length=1, description=(
        "The words to be quoted, copied exactly from one field of the source: its heading, one paragraph, or for a "
        "ruling what was asked or the outcome. One unbroken run of words, never joined from two paragraphs, with no "
        "three dots."))


class PeriodToCount(ForgivingModel):
    from_day: str = Field(..., description="The first date of the period, as YYYY-MM-DD or as written, for example "
                                           "4 Nov 2026.")
    to_day: str = Field(..., description="The last date of the period, as YYYY-MM-DD or as written, for example "
                                         "21 Nov 2026.")


class AnswerCheck(ForgivingModel):
    day: str | None = Field(None, description=(
        "The day the question is about, as YYYY-MM-DD or as written, for example 15 Sep 2023. Leave empty for the "
        "authority's own date, the day of the check."))
    passages: list[PassageToCheck] = Field(default_factory=list, description=(
        "Each passage meant to be quoted in the answer, with its source id and its words. May be empty when only a period "
        "is to be counted."))
    periods: list[PeriodToCount] = Field(default_factory=list, description=(
        "Each period between two dates that a rule of the answer turns on. The system counts the calendar days, the "
        "working days and the whole months. May be empty."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    src_p = Path(..., description="The source's id, for example LEG-2104, BYL-2207, POL-2305 or RUL-2404.")

    def held() -> dict:
        return st.data.get("cs_legal_sources", {})

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def source_or_404(source_id: str) -> dict:
        s = held().get(source_id.strip().upper())
        if s is None:
            raise not_found("source", source_id, "The case system holds no legislation, by-law, policy or ruling with that "
                                                 "id. Nothing else was looked up.")
        return s

    def as_listed(s: dict) -> dict:
        base = {"id": s["id"], "kind": s["kind"], "subject": s["subject"], "heading": s["heading"], "title": title_of(s)}
        if s["kind"] == "ruling":
            return {**base, "body": s["body"], **dates_of(s)}
        return {**base, "instrument": s["instrument"], "number": s["number"], "version": s["version"], **dates_of(s)}

    def day_or_422(name: str, value) -> str:
        found = read_date(value)
        if found is None:
            raise HTTPException(422, f"{name} must be a day as YYYY-MM-DD or written as 15 Sep 2023, not {plain(value)!r}. "
                                     "Nothing was looked up.")
        return found

    def in_force(s: dict, day: str) -> bool:
        return s["in_force_from"] <= day and (s.get("in_force_to") is None or day <= s["in_force_to"])

    def chain(s: dict) -> list[dict]:
        """Every version of the section, oldest first: back by replaces, then on by replaced by."""
        first, seen = s, {s["id"]}
        while first.get("replaces") and first["replaces"] in held() and first["replaces"] not in seen:
            first = held()[first["replaces"]]
            seen.add(first["id"])
        out, at, seen = [first], first, {first["id"]}
        while at.get("replaced_by") and at["replaced_by"] in held() and at["replaced_by"] not in seen:
            at = held()[at["replaced_by"]]
            seen.add(at["id"])
            out.append(at)
        return out

    def standing_of_ruling(s: dict, day: str) -> tuple[str, dict | None]:
        if s["decided_on"] > day:
            return "not yet decided on the day", None
        ending = [t for t in s.get("later_treatment", []) if t["treatment"] != "followed" and t["on"] <= day]
        if ending:
            return ending[0]["treatment"], ending[0]
        return "stands", None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/legal-sources", "search_legal_sources", "Search the legislation, by-laws, policies and rulings",
         "Search the sources the authority works from: the legislation of Meridia (LEG-), the by-laws of the city (BYL-), "
         "the authority's policies (POL-) and the past rulings of the ombudsman, the appeal tribunal and the court on its "
         "cases (RUL-). Gives for each its id, kind, subject, heading and title (the instrument and section number, or the "
         "body), and its dates: for a section its version and the dates it was in force (an end date where it was "
         "replaced), for a ruling the date it was decided. It never gives the text: read a source to know what it says. "
         "Filters, each optional and used together: words, matching any word of four letters or more in the title, the "
         "heading or the text (a word matches a longer one it starts, so objection finds objections; words common to "
         "every source are passed over); a kind (legislation, by-law, policy, ruling); a subject (hardship assistance, "
         "licences, building permits and objections, penalty charges, housing, information requests, complaints); and a "
         "day, YYYY-MM-DD, which keeps the sections in force on that day and the rulings decided on or before it. The "
         "sources that match the most words come first, then by id. A version that was replaced is listed beside the one "
         "that replaced it, and may come first. A search that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only and says nothing of whether a source applies.")
    def search_legal_sources(
            q: str | None = Query(None, description="Words to look for in the title, the heading and the text. Any word "
                                                    "matches."),
            kind: str | None = Query(None, description="Only sources of this kind: legislation, by-law, policy or ruling."),
            subject: str | None = Query(None, description="Only sources on this subject, for example hardship assistance "
                                                          "or penalty charges. Any word of the subject matches."),
            in_force_on: str | None = Query(None, description="Only the sections in force on this day, and the rulings "
                                                              "decided on or before it, YYYY-MM-DD.")):
        if kind and kind.strip().lower() not in KINDS:
            raise HTTPException(422, f"kind must be one of {', '.join(KINDS)}. Nothing was looked up.")
        day = day_or_422("in_force_on", in_force_on) if in_force_on else None
        want = {w for w in words(q or "") if len(w) >= 4 and w not in COMMON}
        topic = set(words(subject or ""))
        found = []
        for s in held().values():
            if kind and s["kind"] != kind.strip().lower():
                continue
            if topic and not topic & set(words(s["subject"])):
                continue
            if day and (s["decided_on"] > day if s["kind"] == "ruling" else not in_force(s, day)):
                continue
            hits = _hits(want, " ".join([title_of(s), s.get("question") or ""] + list(s.get("paragraphs") or [])
                                        + [s.get("outcome") or ""])) if want else 0
            if want and not hits:
                continue
            found.append((hits, s))
        found.sort(key=lambda x: x[1]["id"])
        found.sort(key=lambda x: x[0], reverse=True)
        items = [as_listed(s) for _, s in found]
        looked = "; ".join(x for x in (f"any of the words {', '.join(sorted(want))}" if want else "",
                                        f"kind {kind.strip().lower()}" if kind else "",
                                        f"subject {subject}" if topic else "",
                                        f"in force on {long_date(day)}" if day else "") if x) or "every source"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no source that matches."))

    @reg(app, "get", "/legal-sources/{source_id}", "get_legal_source", "Read one section or one ruling, paragraph by "
                                                                       "paragraph",
         "Read one source as written. A section of legislation, of a by-law or of a policy: its instrument, number, "
         "heading, subject, version, the dates it was in force (an end date where it was replaced), the id of the version "
         "it replaced and of the one that replaced it, where there is one, and its paragraphs, numbered. A ruling: the "
         "body, the date it was decided, what was asked, the points decided as numbered paragraphs and the outcome; its "
         "later treatment is a read of its own. A quote is taken from the heading, one paragraph, or for a ruling what was "
         "asked or the outcome. Nothing is worked out here, and nothing says whether the source applies on a day. An id "
         "the system does not hold answers 404 with the id written out. It reads only.")
    def get_legal_source(source_id: str = src_p):
        s = source_or_404(source_id)
        paragraphs = [{"number": n, "text": p} for n, p in enumerate(s.get("paragraphs") or [], start=1)]
        out = {**as_listed(s), "paragraphs": paragraphs}
        if s["kind"] == "ruling":
            out.update({"question": s["question"], "outcome": s["outcome"],
                        "later_treatment_on_file": len(s.get("later_treatment", []))})
        else:
            out.update({"replaces": s.get("replaces"), "replaced_by": s.get("replaced_by")})
        n = len(paragraphs)
        out["sentence"] = f"{s['id']}, {title_of(s)}, {dates_sentence(s)}: {n} paragraph{'' if n == 1 else 's'}."
        return out

    @reg(app, "get", "/legal-sources/{source_id}/versions", "list_source_versions",
         "List the versions of a section: what replaced it and what it replaced",
         "List every version of one section of legislation, a by-law or a policy, oldest first: each with its id, its "
         "version, the dates it was in force (an end date where it was replaced) and the id of the version that replaced "
         "it. A section never amended lists itself alone. Give the id of any version. No text is given: read a version to "
         "know what it says. A ruling has no versions and answers 422 with a sentence: read its later treatment instead. "
         "An id the system does not hold answers 404 with the id written out. It reads only.")
    def list_source_versions(source_id: str = src_p):
        s = source_or_404(source_id)
        if s["kind"] == "ruling":
            raise HTTPException(422, f"{s['id']} is a ruling, and a ruling has no versions. Read its later treatment. "
                                     "Nothing else was looked up.")
        versions = chain(s)
        items = [{**as_listed(v), "replaced_by": v.get("replaced_by")} for v in versions]
        said = [f"{v['id']} ({v['version']}) is {dates_sentence(v)}." for v in versions]
        said += [f"{v['id']} was replaced by {v['replaced_by']} from {long_date(held()[v['replaced_by']]['in_force_from'])}."
                 for v in versions if v.get("replaced_by") in held()]
        return listing(items, source_id=s["id"], sentence=(
            f"{s['instrument']}, {s['number']}: {len(items)} version{'' if len(items) == 1 else 's'}. " + " ".join(said)))

    @reg(app, "get", "/legal-sources/{source_id}/later-treatment", "list_ruling_treatment",
         "List a ruling's later treatment",
         "List what happened to one ruling after it was decided, oldest first: each entry with the treatment (followed, set "
         "aside on appeal, or overtaken by a change of legislation), the date, the source that did it (a later ruling or "
         "an amended section, by id) and a sentence. A ruling with none listed has had no later treatment recorded. A "
         "section of legislation, a by-law or a policy answers 422 with a sentence: list its versions instead. An id the "
         "system does not hold answers 404 with the id written out. It reads only.")
    def list_ruling_treatment(source_id: str = src_p):
        s = source_or_404(source_id)
        if s["kind"] != "ruling":
            raise HTTPException(422, f"{s['id']} is a section of {s['instrument']}, not a ruling. List its versions. "
                                     "Nothing else was looked up.")
        items = [{**t, "on_written_out": long_date(t["on"])} for t in s.get("later_treatment", [])]
        return listing(items, source_id=s["id"], sentence=(
            " ".join(f"{t['treatment'].capitalize()} on {t['on_written_out']} by {t['by']}." for t in items)
            if items else f"No later treatment of {s['id']} is recorded."))

    def check_one(p: PassageToCheck, day: str) -> dict:
        sid = p.source_id.strip().upper()
        s = held().get(sid)
        if s is None:
            return {"source_id": sid, "held": False, "words": p.words, "words_found": False, "may_be_quoted": False,
                    "faults": [f"the case system holds no source {sid}"],
                    "sentence": f"{sid}: the case system holds no source with that id. Nothing may be quoted from it."}
        faults = []
        dotted = any(d in p.words for d in DOTS)
        field = None if dotted else where_words_are(s, p.words)
        if dotted:
            faults.append("the words hold three dots, so they are not one unbroken run of the source")
        elif field is None:
            faults.append(f"the words are not in {sid} letter for letter, in its heading or in any one paragraph")
        out = {"source_id": sid, "held": True, "kind": s["kind"], "title": title_of(s), "words": p.words,
               "words_found": field is not None, "found_in": field, **dates_of(s)}
        if s["kind"] == "ruling":
            standing, ending = standing_of_ruling(s, day)
            treatment = [{**t, "on_written_out": long_date(t["on"])} for t in s.get("later_treatment", [])]
            out.update({"standing_on_the_day": standing, "later_treatment": treatment})
            if standing == "not yet decided on the day":
                faults.append(f"{sid} was decided on {long_date(s['decided_on'])}, after the day the question is about")
            elif ending:
                faults.append(f"{sid} was {ending['treatment']} on {long_date(ending['on'])} by {ending['by']}")
            status = f"decided {long_date(s['decided_on'])}, " + "; ".join(
                [f"{t['treatment']} by {t['by']} on {t['on_written_out']}" for t in treatment]
                + (["stands on the day"] if standing == "stands" else [] if ending else [standing]))
        else:
            versions = chain(s)
            then = next((v for v in versions if in_force(v, day)), None)
            out.update({"version": s["version"], "in_force_on_the_day": in_force(s, day),
                        "version_in_force_on_the_day": then["id"] if then else None,
                        "replaced_by": s.get("replaced_by")})
            if s["in_force_from"] > day:
                faults.append(f"{sid} was not yet in force on the day: it is in force from {long_date(s['in_force_from'])}")
            elif not in_force(s, day):
                faults.append(f"{sid} was no longer in force on the day: it was replaced by {s.get('replaced_by')} from "
                              f"{long_date(held()[s['replaced_by']]['in_force_from'])}" if s.get("replaced_by") in held()
                              else f"{sid} was no longer in force on the day")
            status = ("in force on the day" if in_force(s, day) else "not in force on the day") + \
                f", {dates_sentence(s)}"
            if then and then["id"] != sid:
                status += f"; the version in force on the day is {then['id']}"
        out.update({"status": status, "may_be_quoted": not faults, "faults": faults,
                    "sentence": (f"{sid} ({status}): the words may be quoted." if not faults else
                                 f"{sid} ({status}): not to be quoted, because " + "; ".join(faults) + ".")})
        return out

    def count_one(p: PeriodToCount) -> dict:
        first, last = day_or_422("from_day", p.from_day), day_or_422("to_day", p.to_day)
        if last < first:
            first, last = last, first
        days, working, months = days_between(first, last), working_days_after(first, last), whole_months_between(first, last)
        skipped = holidays_between(first, last)
        return {"from_day": first, "from_written_out": long_date(first), "to_day": last, "to_written_out": long_date(last),
                "calendar_days": days, "working_days": working, "whole_months": months, "holidays_passed_over": skipped,
                "sentence": (f"From {long_date(first)} to {long_date(last)}: {days} calendar day{'' if days == 1 else 's'}; "
                             f"{working} working day{'' if working == 1 else 's'} after {long_date(first)} up to and "
                             f"including {long_date(last)}, weekend days and the holidays of Meridia passed over"
                             + (f" ({join(skipped)} not counted)" if skipped else "")
                             + f"; {months} whole month{'' if months == 1 else 's'}.")}

    @reg(app, "post", "/legal-sources/check", "check_answer_passages",
         "Check the passages of an answer against the sources, and count a period (reads only)",
         "Given the passages an answer means to quote, each with its source id and its words, and the day the question is "
         "about (empty for the authority's own date), say for each: whether the source is held; whether the words are in "
         "it letter for letter, in its heading, in one paragraph, or for a ruling in what was asked or the outcome (end "
         "marks are stripped; words joined from two paragraphs, or holding three dots, are not found); for a section, "
         "whether it was in force on that day, the version that was in force on that day and what replaced it; for a "
         "ruling, whether it stood on that day (decided by then, and not set aside on appeal or overtaken by a change of "
         "legislation by then) and its whole later treatment; and whether the passage may be quoted, with each fault in a "
         "sentence. A passage may be quoted only when its words are found and its source was in force, or stood, on the "
         "day. For each period between two dates, it counts the calendar days, the working days after the first date up "
         "to and including the last (weekend days and the holidays of Meridia passed over, each holiday named) and "
         "the whole months. A day that cannot be read answers 422. It saves nothing, decides nothing and says nothing of "
         "how a case should be decided.")
    def check_answer_passages(body: AnswerCheck):
        day = day_or_422("day", body.day) if body.day and plain(body.day) else today()
        checked = [check_one(p, day) for p in body.passages]
        periods = [count_one(p) for p in body.periods]
        refused = [c["source_id"] for c in checked if not c["may_be_quoted"]]
        return {"day": day, "day_written_out": long_date(day), "day_is_the_authority_date": day == today(),
                "passages": checked, "periods": periods,
                "all_may_be_quoted": not refused,
                "sentence": (f"Checked for {long_date(day)}: {len(checked) - len(refused)} of {len(checked)} passage"
                             f"{'' if len(checked) == 1 else 's'} may be quoted."
                             + (f" Not to be quoted: {join(refused)}." if refused else "")
                             + (f" {len(periods)} period{'' if len(periods) == 1 else 's'} counted." if periods else ""))}
