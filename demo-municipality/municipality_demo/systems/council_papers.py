"""Council, the working papers of an agenda item: what a reader needs to draft the council paper, and the figures the
council system works out for it. Registered on the council app by council.build.

The raw reads serve what a reader needs: one agenda item as the report author keeps it with the list of its working
papers (and, asked for, their texts, the report template and the minutes of the item's committee); the text of one
working paper; the report template as text; and a search of the committees' earlier decisions as minuted. None of them
judges, measures or marks anything.

One operation works out the figures. Given the costs by year a reader found (each with its working paper) and the
version of the report each comment says it was given on, it adds the costs up, sets the total against the sum left on
the item's budget line and against the key decision limit, counts the days the item has been on the forward plan, works
out the day by which the paper must be published and the working days left to it, and says for each comment whether it
was given on the current version of the report. Sums and dates only: it reads no paper and marks no rule.

A saved paper is checked here as well: a source it names must be one the system holds for the item, and a quote must
be in the text of the source it names.
"""

from __future__ import annotations

import re

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date, usd, working_days_after
from .given_text import Figure, says_something
from .licensing_shared import flat, received_only, words

KEY_DECISION_USD = 500000.0
FORWARD_PLAN_DAYS = 28
SOURCE_ID = re.compile(r"\bPPS-\d{4}-\d{1,2}\b")
MINUTE_ID = re.compile(r"\bCMD-\d{4}\b")
TEMPLATE_ID = re.compile(r"\bCRT-\d{2}\b")
ITEM_ID = re.compile(r"\bAGI-\d{4}\b")
QUOTE_ENDS = " .,;:!?\"'"
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
DRAFTS = {"paper_drafts": "council_papers"}


def _plain(text) -> str:
    return " ".join(str(text if text is not None else "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(text: str, quote: str) -> bool:
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def _strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif node is not None and not isinstance(node, bool):
        yield str(node)


def texts_of_item(data: dict, item: dict) -> dict:
    """The text of every record a paper on the item may rest on, by id: the item as the author keeps it, each of its
    working papers, the report template and every minuted decision of its committee."""
    out = {item["id"]: " ".join(_strings(received_only(item, DRAFTS)))}
    for s in sources_of(data, item["id"]):
        out[s["id"]] = s["text"]
    template = data.get("cn_report_template") or {}
    if template:
        out[template["id"]] = template["text"]
    for m in data.get("cn_minuted_decisions", {}).values():
        if m["committee"] == item["committee"]:
            out[m["id"]] = m["text"]
    return out


def sources_of(data: dict, item_id: str) -> list[dict]:
    """The working papers of one item, in the order they were filed."""
    return [s for s in data.get("cn_paper_sources", {}).values() if s["item_id"] == item_id]


def paper_save_faults(data: dict, item: dict, sections: list) -> list[str]:
    """The faults of a paper sent to be saved: a source the system does not hold for the item, a quote not in the text
    of the source it names. A section with no quotes and a source of the item alone is as it always was."""
    held = texts_of_item(data, item)
    faults = []
    for n, s in enumerate(sections, start=1):
        cited = (SOURCE_ID.findall(s.source.upper()) + MINUTE_ID.findall(s.source.upper())
                 + TEMPLATE_ID.findall(s.source.upper()) + ITEM_ID.findall(s.source.upper()))
        faults += [f"section {n} names {i}, which is not a record of {item['id']}" for i in cited if i not in held]
        for q in s.quotes:
            sid = q.source.strip().upper()
            if sid not in held:
                faults.append(f"a quote of section {n} names {sid or 'no source'}, which is not a record of {item['id']}")
            elif not quote_is_in(held[sid], q.words):
                faults.append(f"a quote of section {n} is not in {sid}")
    return faults


def version_read(text) -> int | None:
    """The version number in words as a paper writes them: version 2, v2, 2, version two."""
    t = _plain(text).lower()
    found = re.search(r"\d+", t)
    if found:
        return int(found.group(0))
    for word, n in SMALL.items():
        if re.search(rf"\b{word}\b", t):
            return n
    return None


def amount_on(text: str, amount: float) -> bool:
    """Whether a sum stands in a text as a figure: 160,000.00, 160,000 or 160000."""
    t = _plain(text)
    whole = f"{amount:,.0f}" if float(amount).is_integer() else None
    forms = {f"{amount:,.2f}", f"{amount:.2f}"} | ({whole, whole.replace(",", "")} if whole else set())
    return any(re.search(r"(?<![\d.,])%s(?![\d]|[.,]\d)" % re.escape(f), t) for f in forms if f)


class CostFound(ForgivingModel):
    source_id: str = Field(..., description="The working paper that gives the cost, by id, for example PPS-4101-1.")
    year: str = Field("", description="The year or period the cost falls in, as the paper writes it, for example 2027.")
    amount_usd: Figure = Field(..., ge=0, description="The cost in USD as a number, as the paper gives it, for example "
                                                     "160000.0.")


class CommentFound(ForgivingModel):
    source_id: str = Field(..., description="The finance or legal comment, by id, for example PPS-4101-3.")
    version_as_written: str = Field(..., description="The version of the report the comment says it was given on, as "
                                                     "the comment writes it, for example version 2.")


class PaperFiguresQuestion(ForgivingModel):
    costs: list[CostFound] = Field(default_factory=list, description=(
        "The costs by year a reader found in the working papers, each with its paper. Leave empty when no paper gives "
        "a cost."))
    comments: list[CommentFound] = Field(default_factory=list, description=(
        "For each finance or legal comment, the version of the report it says it was given on. May be empty."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    item_p = Path(..., description="The agenda item's id, for example AGI-4101.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def item_or_404(item_id: str) -> dict:
        r = d().get("cn_items", {}).get(item_id.strip().upper())
        if r is None:
            raise not_found("agenda item", item_id, "The council system holds no agenda item with that id. Nothing else "
                                                    "was looked up and nothing was saved.")
        return r

    def listed(s: dict, with_text: bool) -> dict:
        out = {k: s[k] for k in ("id", "kind", "title", "author", "dated")}
        out["dated_written_out"] = long_date(s["dated"])
        return {**out, "text": s["text"]} if with_text else out

    def minute(m: dict, with_text: bool = True) -> dict:
        out = {k: m[k] for k in ("id", "committee", "meeting_date", "minute")}
        out["meeting_written_out"] = long_date(m["meeting_date"])
        return {**out, "text": m["text"]} if with_text else out

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/agenda-items/{item_id}/sources", "get_paper_item_file",
         "Get one agenda item with the list of its working papers",
         "Read one agenda item as the report author keeps it (title, committee, meeting date, report author, lead "
         "member, purpose, background, the decisions asked for, the cost and the budget line, the sign-offs, the "
         "equality assessment, the forward plan date, any exempt part, the consultation and the background papers), "
         "then the list of its working papers in the order they were filed: id, kind (briefing note, consultation "
         "result, finance comment, legal comment, equality screening, equality impact assessment), title, author and "
         "date. With with_text true, each paper's text as well, the report template with its text, and every earlier "
         "decision of the item's committee as minuted. Nothing is worked out, measured or marked here. An id the "
         "system does not hold answers 404 with the id written out. It reads only.")
    def get_paper_item_file(item_id: str = item_p,
                            with_text: bool = Query(False, description="True to have the text of every working paper, "
                                                                       "the report template and the committee's minutes. "
                                                                       "Leave false for the list only.")):
        r = item_or_404(item_id)
        sources = sources_of(d(), r["id"])
        out = {**received_only(r, DRAFTS), "sources": [listed(s, with_text) for s in sources],
               "sentence": (f"{r['id']}: {r['title']}, for the {r['committee']}, {len(sources)} working "
                            f"paper{'' if len(sources) == 1 else 's'}.")}
        if with_text:
            template = d().get("cn_report_template") or {}
            out["template"] = dict(template)
            out["committee_minutes"] = [minute(m) for m in d().get("cn_minuted_decisions", {}).values()
                                        if m["committee"] == r["committee"]]
        return out

    @reg(app, "get", "/paper-sources/{source_id}", "get_paper_source", "Get the text of one working paper",
         "Read one working paper of an agenda item as it was filed: its id, the item's id, its kind, title, author, date "
         "and text, in the words of whoever wrote it. A quote is taken from the text. Nothing is worked out or marked "
         "here. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_paper_source(source_id: str = Path(..., description="The working paper's id, for example PPS-4101-1.")):
        ident = source_id.strip().upper()
        s = d().get("cn_paper_sources", {}).get(ident)
        if s is not None:
            return {**listed(s, True), "item_id": s["item_id"]}
        raise not_found("working paper", source_id, "The council system holds no working paper with that id. Nothing "
                                                     "else was looked up.")

    @reg(app, "get", "/report-template", "get_report_template", "Get the council's report template",
         "Read the council's report template as text, with its id: the twelve sections a council paper holds in their "
         "order and what each must contain, the kinds of decision each committee may take and those reserved to Full "
         "Council, the key decision limit and the forward plan, the grounds in paragraphs 1 to 7 on which a part may go "
         "in an exempt appendix, and the time for publication. It judges no item. It reads only.")
    def get_report_template():
        return dict(d().get("cn_report_template") or {})

    @reg(app, "get", "/committee-minutes", "search_committee_minutes", "Search the committees' earlier decisions as minuted",
         "Search the minutes of the committees' earlier meetings: each minuted decision with its id, committee, meeting "
         "date written out, minute number and text as minuted. Filters, both optional: committee, and words, matching "
         "any word over the minute's text. With no filter every minute is listed. A search that finds nothing answers "
         "200 with an empty list and a sentence. It says nothing on whether a minute bears on an item. It reads only.")
    def search_committee_minutes(
            committee: str | None = Query(None, description="Only the minutes of this committee, for example Community "
                                                            "Services Committee."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list all.")):
        want = set(words(q or "")) - {"the", "a", "of", "and", "to", "for", "on", "in"}
        items = [minute(m) for m in d().get("cn_minuted_decisions", {}).values()
                 if (not committee or flat(m["committee"]) == flat(committee))
                 and (not want or want & set(words(m["text"])))]
        return listing(items, sentence=(f"Found {len(items)}." if items else
                                        "The council system holds no minute that matches."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/agenda-items/{item_id}/paper-figures", "work_out_paper_figures",
         "Work out the sums and dates of a council paper (reads only)",
         "Given the costs by year a reader found in the working papers of one agenda item (each with its paper) and the "
         "version of the report each finance or legal comment says it was given on, work out the figures. For each "
         "cost: the amount written out, whether it stands on its paper, a sentence. The total, set against the sum left "
         "on the item's budget line (within it or over it) and against the key decision limit of USD 500,000.00 (a key "
         "decision or not). The meeting date written out, or no date set; the day the item went on the forward plan and "
         "the days from it to the meeting; the day by which the paper must be published (5 clear working days before "
         "the meeting, neither day counted, holidays of Meridia passed over), the working days left to it after the day "
         "of the figures and whether it has passed. For each comment: its kind, the version read, the current version "
         "of the report and whether the comment was given on it. Every id given that the system does not hold, or that "
         "is not a paper of the item. Each part has its sentence. It reads no paper, marks no rule and saves nothing. An "
         "item the system does not hold answers 404 with the id written out.")
    def work_out_paper_figures(body: PaperFiguresQuestion, item_id: str = item_p):
        from .council import publish_by
        r = item_or_404(item_id)
        sources = {s["id"]: s for s in sources_of(d(), r["id"])}
        not_held: list[str] = []
        costs = []
        for c in body.costs:
            sid = c.source_id.strip().upper()
            s = sources.get(sid)
            if s is None:
                not_held.append(sid)
            on = bool(s) and amount_on(s["text"], c.amount_usd)
            said = f"{usd(c.amount_usd)}{' in ' + _plain(c.year) if _plain(c.year) else ''} on {sid}."
            if s and not on:
                said += f" The figure is not on {sid}."
            costs.append({"source_id": sid, "year": _plain(c.year), "amount_usd": c.amount_usd,
                          "amount_written_out": usd(c.amount_usd), "on_the_source": on, "sentence": said})
        total = round(sum(c.amount_usd for c in body.costs), 2)
        left = d().get("cn_paper_held", {}).get("budget_left", {}).get(r["id"])
        line = r.get("budget_line")
        if not body.costs:
            budget = {"within_budget": None, "sentence": "No cost was given, so nothing is set against a budget line."}
        elif left is None:
            budget = {"within_budget": None, "sentence": (f"The costs given add up to {usd(total)}. The council system "
                                                          "holds no sum left on a budget line for the item.")}
        else:
            within = total <= left
            budget = {"within_budget": within, "sentence": (
                f"The costs given add up to {usd(total)} against {usd(left)} left on {line}: "
                f"{'within the budget line' if within else 'over the budget line'}.")}
        key = total >= KEY_DECISION_USD
        meeting = r.get("meeting_date")
        entered = r.get("forward_plan_entered_on")
        days_on = None
        if not key:
            forward = (f"Not a key decision: the costs given add up to {usd(total)}, under {usd(KEY_DECISION_USD)}."
                       if body.costs else "No cost was given, so it is not a key decision.")
        elif not meeting:
            forward = (f"A key decision: the costs given add up to {usd(total)}. The item has no meeting date, so the "
                       "days on the forward plan cannot be counted.")
        elif not entered:
            forward = f"A key decision: the costs given add up to {usd(total)}. The item is not on the forward plan."
        else:
            from ..seed_common import days_between
            days_on = days_between(entered, meeting)
            forward = (f"A key decision: the costs given add up to {usd(total)}. On the forward plan since "
                       f"{long_date(entered)}, {days_on} days before the meeting on {long_date(meeting)}.")
        if meeting:
            by = publish_by(meeting)
            passed = by < today()
            to_go = 0 if passed else working_days_after(today(), by)
            publication = (f"The meeting is on {long_date(meeting)}; the paper must be published by {long_date(by)}, "
                           + ("a day that has passed." if passed else
                              f"{to_go} working day{'' if to_go == 1 else 's'} after the day of the figures."))
        else:
            by, passed, to_go = None, None, None
            publication = ("The item has no meeting date, so the day by which the paper must be published cannot be "
                           "worked out.")
        current = d().get("cn_paper_held", {}).get("current_version", {}).get(r["id"])
        comments = []
        for c in body.comments:
            sid = c.source_id.strip().upper()
            s = sources.get(sid)
            if s is None:
                not_held.append(sid)
            v = version_read(c.version_as_written)
            on_current = v is not None and current is not None and v == current
            said = (f"{sid} is on version {v} of the report; the current version is {current}: "
                    f"{'the current version' if on_current else 'not the current version'}." if v is not None else
                    f"{_plain(c.version_as_written)} on {sid} is not a version the system can read.")
            comments.append({"source_id": sid, "kind": (s or {}).get("kind"), "version_as_written": c.version_as_written,
                             "version_read": v, "current_version": current, "on_current_version": on_current,
                             "sentence": said})
        not_held = list(dict.fromkeys(not_held))
        return {"item_id": r["id"], "day_of_the_figures": long_date(today()),
                "meeting_date": meeting, "meeting_written_out": long_date(meeting) if meeting else "no date set",
                "publish_by": by, "publish_by_written_out": long_date(by) if by else None,
                "working_days_to_publish_by": to_go, "publish_by_passed": passed, "publication_sentence": publication,
                "costs": costs, "total_usd": total, "total_written_out": usd(total), "budget_line": line,
                "budget_left_usd": left, "budget_left_written_out": usd(left) if left is not None else None,
                "within_budget": budget["within_budget"], "budget_sentence": budget["sentence"],
                "key_decision": key, "forward_plan_entered_on": entered,
                "forward_plan_written_out": long_date(entered) if entered else None, "days_on_forward_plan": days_on,
                "at_least_28_days": (days_on >= FORWARD_PLAN_DAYS) if days_on is not None else None,
                "forward_plan_sentence": forward, "current_version": current, "comments": comments,
                "ids_not_held": not_held,
                "sentence": (f"{r['id']}: costs {usd(total)}, " + (f"publish by {long_date(by)}." if by else
                                                                    "no meeting date.")
                             + (f" Not held: {', '.join(not_held)}." if not_held else " Every id given is held."))}
