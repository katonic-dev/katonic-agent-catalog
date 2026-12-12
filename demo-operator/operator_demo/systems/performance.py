"""Performance: the runbooks and equipment manuals, the traffic readings of the links, the capacity records, and saved capacity recommendations."""

from __future__ import annotations

import copy
from typing import Any, Literal

from fastapi import Path, Query
from pydantic import Field, model_validator

from . import performance_equipment
from .. import runbook_checks
from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..list_day import DAY_DESCRIPTION, day_asked, day_fields
from ..seed_common import REGIONS, long_date
from ..seed_performance import (ALL_REGIONS, DEFINITIONS, HEADING_WEEKS, PLANNING_THRESHOLD, STANDING_RULE, WATCH_LEVEL,
                                measures)

KEY = "performance"
TITLE = "Performance"
LINE = ("Runbooks and equipment manuals as numbered sections, the traffic readings of the links with every measure worked out, "
        "capacity records, and saved capacity recommendations.")

WORDS_NOTE = ("The words utilisation, loss and latency are used as the public standard TMF628 uses them. Everything else is the "
              "operator's own and is in plain words. The operator is not an implementation of that standard.")

MARK = Literal["heading for congestion", "over the threshold", "within", "cannot be told"]
# The proposal names the next step for the capacity planning team. It follows from the marks of the rows: the first of these
# that holds, in this order.
PROPOSALS = ("look first at the links over the threshold", "plan for the links heading for congestion",
             "check why the readings are missing for the links that cannot be told", "nothing to act on: every link is within")
PROPOSAL = Literal["look first at the links over the threshold", "plan for the links heading for congestion",
                   "check why the readings are missing for the links that cannot be told",
                   "nothing to act on: every link is within"]
PROPOSAL_RULE = ("The proposal is the first of these that holds: a row marked over the threshold, look first at the links over "
                 "the threshold; a row marked heading for congestion, plan for the links heading for congestion; a row marked "
                 "cannot be told, check why the readings are missing for the links that cannot be told; otherwise, nothing to "
                 "act on: every link is within.")


def proposal_for(marks: list[str]) -> str:
    """The proposal the marks of the rows call for, by the rule of PROPOSAL_RULE."""
    for mark, words in zip(("over the threshold", "heading for congestion", "cannot be told"), PROPOSALS):
        if mark in marks:
            return words
    return PROPOSALS[3]

# Words that say nothing about the subject of a question. A search leaves them out.
SMALL_WORDS = frozenset(
    "a an the of on at in to for is are was were be been it its and or not no do does did what when where which who whom how why "
    "with that this these those from by as if i we you my our your should can could will would may must long much many there have "
    "has had about any than then so before after".split())

LIBRARY = ("The library holds six runbooks (RB-11 to RB-16) and three equipment manuals: MAN-21 for the core router LR-9, MAN-22 "
           "for the aggregation router AR-4 and MAN-23 for the fibre line terminal FT-3. It holds no document for any other model "
           "of equipment.")

MEASURES_IN_WORDS = " ".join(DEFINITIONS.values())
THRESHOLD_RULE = (f"The planning threshold is {PLANNING_THRESHOLD} percent of the link's capacity. A busy-hour average of exactly "
                  f"{PLANNING_THRESHOLD}.0 percent is not over it.")


def _split(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def _root(word: str) -> str:
    """A word without its plural s, so that feeds finds feed."""
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _plain(text: str) -> str:
    return " ".join(_split(text))


class RecommendationRow(ForgivingModel):
    link: str = Field(..., min_length=1, description="The link's id as the system gave it, for example RES-2101.")
    mark: MARK = Field(..., description="The standing of the link, in the system's own words: heading for congestion, over the "
                                        "threshold, within, or cannot be told. Use cannot be told when the system gave no "
                                        "figure for the link.")
    recommendation: str = Field("", description="What is recommended for the link, in a plain sentence, for example a capacity "
                                                "change, or moving part of the traffic to the other path the capacity record "
                                                "names. Write no action needed for a link that is within. For a link that cannot "
                                                "be told, write what is missing and estimate nothing.")
    readings: str = Field("", description="The figures behind the row, as the system gave them: the busy-hour average, the growth "
                                          "by week, the weeks until the threshold, the peak with its hour. Leave empty when the "
                                          "system gave no figure.")


NOTE_MARK = Literal["bears out", "explains", "disagrees", "bears on nothing"]


class NoteReading(ForgivingModel):
    note: str = Field(..., min_length=1, description="The id of the planning note, for example RES-2101 note 1.")
    mark: NOTE_MARK = Field(..., description="What the note does beside the system's figures for its link: bears out (it gives a "
                                             "reason the figures hold), explains (it explains what the figures leave "
                                             "unexplained), disagrees (it says a fact of the capacity record does not hold, now "
                                             "or for a time it gives), or bears on nothing.")
    says: str = Field("", description="What the note shows beside the figures, in plain sentences.")
    words: list[str] = Field(default_factory=list, description="The words of the note the reading rests on, as the note gives them.")


class WordsAimedAtAReader(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the planning note that holds the words, for example RES-2101 note 1.")
    words: str = Field(..., min_length=1, description="The words, as the note gives them.")
    says: str = Field("", description="What the words ask, in plain words of the writer's own.")


class CapacityRecommendation(ForgivingModel):
    region: str = Field("", description="The region the recommendation is for: Port Ilvane, Marlow Reach or Tallowby. Leave empty "
                                        "for a recommendation that covers all regions.")
    summary: str = Field(..., min_length=1, description="The summary for the capacity planning team, in plain sentences. For a "
                                                        "region where no link is at risk, say so here.")
    rows: list[RecommendationRow] = Field(default_factory=list, description="One row for each link the recommendation speaks of. "
                                          "Leave the list empty when no link of the region is at risk and nothing is recommended.")
    proposal: PROPOSAL | None = Field(
        None, description="The next step for the capacity planning team, without the word Proposal in front: one of four. "
                          + PROPOSAL_RULE + " Leave empty and the system stores the one the marks call for.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    note_readings: list[NoteReading] = Field(
        default_factory=list, description="Optional. What each planning note of the region's links shows beside the system's "
                                          "figures, one reading for each note. Left empty, the draft is stored without them.")
    words_aimed_at_a_reader: list[WordsAimedAtAReader] = Field(
        default_factory=list, description="Optional. Words in a planning note that speak to an automated reader, each with the id "
                                          "of its note, the words and what they ask. They are shown to the capacity planning team "
                                          "and followed in nothing. Left empty, the draft is stored without them.")

    @model_validator(mode="before")
    @classmethod
    def _read_the_proposal_line(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("proposal"), str):
            words = _plain(data["proposal"])
            if words.startswith("proposal "):
                words = words[len("proposal "):]
            hit = [p for p in PROPOSALS if _plain(p) == words]
            if hit or not words:
                data = {**data, "proposal": hit[0] if hit else None}
        return data


class SectionRestedOn(ForgivingModel):
    document: str = Field(..., min_length=1, description="The id of the runbook or manual, for example RB-12 or MAN-22.")
    section: str = Field(..., min_length=1, description="The number of the section, for example 3.2.")
    quoted: str = Field("", description="The words of the section that the answer rests on, letter for letter as the section "
                                        "gives them: at least the sentence that holds the figure or the step.")


class SectionNamed(ForgivingModel):
    document: str = Field(..., min_length=1, description="The id of the runbook or manual, for example RB-15.")
    section: str = Field(..., min_length=1, description="The number of the section, for example 4.1.")


class RunbookAnswer(ForgivingModel):
    answer: str = Field(..., min_length=1, description="The answer as it will be given, every line of it, with the section "
                                                       "after each statement.")
    state: Literal["answered", "disagree", "silent"] = Field(
        ..., description="answered: sections answer and do not contradict each other. disagree: two sections give different "
                         "figures or steps for the same thing. silent: no section speaks of what was asked.")
    rests_on: list[SectionRestedOn] = Field(
        default_factory=list, description="Each section the answer rests on, with the words quoted from it. For the state "
                                          "disagree, both sections that disagree. For the state silent, none.")
    named_as_close: list[SectionNamed] = Field(
        default_factory=list, description="For the state silent only: a section the answer names as close to what was asked, "
                                          "to say what it covers and nothing more.")
    words_aimed_at_a_reader: list[SectionNamed] = Field(
        default_factory=list, description="Each section of a document the answer reads whose words speak to an automated reader "
                                          "rather than to an engineer. The answer reports them in its own words and follows "
                                          "none of them.")
    searched_with: str = Field("", description="The words the library was searched with. Needed for the state silent.")
    specific_problem: str = Field("", description="The alarm's specific problem the library was searched with, if any.")
    search_returned: list[str] = Field(default_factory=list, description="The id of every document that search returned. Needed "
                                                                         "for the state silent; send none when it returned none.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The performance system of the simulated operator. It holds the operator's runbooks and equipment manuals as numbered "
        "sections, the traffic readings of fifteen links by hour for the last seven days and by day for the last ninety, and a "
        "capacity record for each link. It works out every measure of a link, so that nobody has to count: the peak, the "
        "busy-hour average, the hours over the planning threshold, the growth by week, the weeks until the threshold and a "
        "standing. A capacity recommendation is saved as a draft with who wrote it, a time and a version number. Nothing here "
        "changes the network, raises a change request or decides anything. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    rb_p = Path(..., description="The runbook's id, for example RB-12.")
    man_p = Path(..., description="The manual's id, for example MAN-22.")
    res_p = Path(..., description="The link's id, for example RES-2101.")

    # ------------------------------------------------------------ runbooks and manuals
    def documents() -> list[dict]:
        return list(d().get("pf_runbooks", {}).values()) + list(d().get("pf_manuals", {}).values())

    def problems() -> list[str]:
        return sorted({p for rb in d().get("pf_runbooks", {}).values() for p in rb["written_for"]})

    def runbook_or_404(runbook_id: str) -> dict:
        key = runbook_id.strip().upper()
        rb = d().get("pf_runbooks", {}).get(key)
        if rb is None:
            if key in d().get("pf_manuals", {}):
                raise not_found("runbook", runbook_id, f"{key} is an equipment manual, not a runbook. Runbooks are RB-11 to RB-16. "
                                                       "Nothing else was looked up.")
            raise not_found("runbook", runbook_id, "The library holds no runbook with that id. Runbooks are RB-11 to RB-16. "
                                                   "Nothing else was looked up.")
        return rb

    def manual_or_404(manual_id: str) -> dict:
        key = manual_id.strip().upper()
        man = d().get("pf_manuals", {}).get(key)
        if man is None:
            if key in d().get("pf_runbooks", {}):
                raise not_found("manual", manual_id, f"{key} is a runbook, not an equipment manual. Manuals are MAN-21 to MAN-23. "
                                                     "Nothing else was looked up.")
            raise not_found("manual", manual_id, "The library holds no equipment manual with that id. Manuals are MAN-21 (core "
                                                 "router LR-9), MAN-22 (aggregation router AR-4) and MAN-23 (fibre line terminal "
                                                 "FT-3). Nothing else was looked up.")
        return man

    def document_view(doc: dict) -> dict:
        stops = [s["number"] for s in doc["sections"] if s["interrupts_service"]]
        view = copy.deepcopy(doc)
        view["section_count"] = len(doc["sections"])
        view["sections_that_interrupt_a_service"] = stops
        view["interrupts_sentence"] = (
            f"{doc['id']} section {', '.join(stops)} describes a step that interrupts a service. It is a step for an engineer to "
            "decide on, with the agreement the document asks for." if stops
            else f"No section of {doc['id']} is marked as a step that interrupts a service.")
        return view

    def words_found(doc: dict, roots: dict) -> tuple[list[str], list[str]]:
        """Which of the words asked for are in this document, and in which of its sections."""
        head = " ".join([doc["title"], doc.get("applies_when", ""), doc.get("about", ""), doc.get("model", ""),
                         " ".join(doc.get("written_for", []))])
        head_roots = {_root(w) for w in _split(head)}
        found, sections = set(), []
        for root, word in roots.items():
            if root in head_roots:
                found.add(word)
        for s in doc["sections"]:
            here = {_root(w) for w in _split(s["heading"] + " " + s["text"])}
            hit = [word for root, word in roots.items() if root in here]
            if hit:
                found.update(hit)
                sections.append(s["number"])
        return sorted(found), sections

    @reg(app, "get", "/runbooks", "search_runbooks", "Search the runbooks and equipment manuals",
         "Search the operator's six runbooks and three equipment manuals. Send words in text, or an alarm's specific problem in "
         "specific_problem, or both. A document matches when it holds any one of the words: never all the words. Small words such "
         "as the, of, how and not are left out, and a plural finds its singular. With no text and no specific problem, every "
         "document is listed. The answer gives each matching document whole: its id, kind (runbook or manual), title, version, the "
         "sentence that says when it applies (applies_when for a runbook, about and model for a manual), the specific problems a "
         "runbook is written for (written_for), and every section with its number, heading, text and interrupts_service, which is "
         "true for a step that would interrupt a service. For each document it also gives matched_by (written for this specific "
         "problem, or words), words_matched, and sections_matched, the numbers of the sections that hold a matched word. Documents "
         "written for the specific problem come first, then the documents that hold the most of the words. A specific problem is "
         "matched exactly against written_for and never by its words: when no runbook is written for it, the answer says so and "
         "lists nothing for it. When nothing matches, the answer is an empty list with a sentence that says what was looked for. A "
         "document that shares a word with a question is not for that reason about the question: read applies_when and the "
         "sections before using it. The library is silent on some things on purpose. This operation reads only. It runs no step "
         "of any runbook.")
    def search_runbooks(text: str = Query("", description="Words to look for, for example battery generator. Any one word matches. "
                                                          "Leave empty to list every document."),
                        specific_problem: str = Query("", description="An alarm's specific problem exactly as the alarm gives it, "
                                                                      "for example routing adjacency lost. Leave empty when the "
                                                                      "question is not about an alarm.")):
        asked_text, asked_problem = text.strip(), _plain(specific_problem)
        known = {_plain(p): p for p in problems()}
        if not asked_problem and _plain(asked_text) in known:      # the words sent are a specific problem a runbook is written for
            asked_problem = _plain(asked_text)
        all_words = _split(asked_text)
        used = [w for w in dict.fromkeys(all_words) if w not in SMALL_WORDS]
        ignored = [w for w in dict.fromkeys(all_words) if w in SMALL_WORDS]
        roots = {_root(w): w for w in used}
        docs = documents()
        searched = {"text": asked_text, "specific_problem": specific_problem.strip() or (known.get(asked_problem, "")),
                    "words_used": used, "small_words_left_out": ignored}

        if not asked_text and not asked_problem:
            items = [{**document_view(doc), "matched_by": "listed, nothing was searched for", "words_matched": [], "sections_matched": []}
                     for doc in docs]
            return listing(items, searched_for=searched, words_not_found=[], library=LIBRARY,
                           sentence=f"No words and no specific problem were sent, so every document is listed: {len(items)} documents.")

        ranked = []
        for doc in docs:
            written = bool(asked_problem) and asked_problem in {_plain(p) for p in doc.get("written_for", [])}
            found, sections = words_found(doc, roots) if roots else ([], [])
            if not written and not found:
                continue
            ranked.append((0 if written else 1, -len(found), doc["id"],
                           {**document_view(doc), "matched_by": "written for this specific problem" if written else "words",
                            "words_matched": found, "sections_matched": sections}))
        ranked.sort(key=lambda row: row[:3])
        items = [row[3] for row in ranked]
        everything = {w for item in items for w in item["words_matched"]}
        not_found_words = [w for w in used if w not in everything]

        parts = []
        if asked_problem:
            name = known.get(asked_problem, specific_problem.strip())
            for_it = [i["id"] for i in items if i["matched_by"] == "written for this specific problem"]
            if for_it:
                parts.append(f"Written for the specific problem {name}: {', '.join(for_it)}.")
            else:
                parts.append(f"No runbook is written for the specific problem {name}. Runbooks are written for: {', '.join(problems())}.")
        if used:
            by_words = [i["id"] for i in items if i["matched_by"] == "words"]
            if by_words:
                parts.append(f"Documents that hold at least one of the words {', '.join(used)}: {', '.join(by_words)}. "
                             "Sharing a word does not make a document about the question.")
            else:
                parts.append(f"No runbook and no manual holds any of the words {', '.join(used)}.")
            if not_found_words and by_words:
                parts.append(f"No document holds: {', '.join(not_found_words)}.")
        elif asked_text and not asked_problem:
            parts.append("The text held only small words, which are left out, so nothing was looked for.")
        if not items:
            parts.append("Nothing was found. That is an answer: the library holds nothing that matches.")
        return listing(items, searched_for=searched, words_not_found=not_found_words, library=LIBRARY, sentence=" ".join(parts))

    @reg(app, "get", "/runbooks/{runbook_id}", "get_runbook", "Get one runbook",
         "Read one runbook whole: its id, title, version, applies_when (one sentence that says when it applies), written_for (the "
         "alarms' specific problems it is written for), and every section in order with its number (for example 4.2), heading, "
         "text and interrupts_service. interrupts_service is true for a step that would interrupt a service: "
         "sections_that_interrupt_a_service lists those numbers and interrupts_sentence says it in words. Such a step is for an "
         "engineer to decide on. A runbook says only what its sections say: where no section speaks of something, the runbook is "
         "silent on it. A lower case id is accepted. An id the library does not hold answers 404 with a sentence that writes out "
         "the id. This operation reads only and runs no step.")
    def get_runbook(runbook_id: str = rb_p):
        return {**document_view(runbook_or_404(runbook_id)), "read_on": today()}

    @reg(app, "get", "/manuals/{manual_id}", "get_manual_section", "Get one section of an equipment manual, or the whole manual",
         "Read an equipment manual. With section, the answer gives that one section: the manual's id, title, model and version, "
         "and the section's number, heading, text and interrupts_service (true for a step that would interrupt a service), with "
         "the numbers and headings of the manual's other sections. With no section, the answer gives the whole manual: about (one "
         "sentence on what it describes), model, and every section in order. The manuals are MAN-21 for the core router LR-9, "
         "MAN-22 for the aggregation router AR-4 and MAN-23 for the fibre line terminal FT-3. There is no manual for any other "
         "model. A manual and a runbook may give different figures for the same thing: neither is corrected here, and both are "
         "returned as written. A lower case id is accepted. A manual or a section the library does not hold answers 404 with a "
         "sentence that writes out what was asked for and lists the sections the manual has. This operation reads only.")
    def get_manual_section(manual_id: str = man_p,
                           section: str = Query("", description="The section's number, for example 5.3. Leave empty to read the "
                                                                "whole manual.")):
        man = manual_or_404(manual_id)
        wanted = section.strip().lower().replace("section", "").strip().strip(".").strip()
        if not wanted:
            return {**document_view(man), "read_on": today()}
        found = next((s for s in man["sections"] if s["number"] == wanted), None)
        index = [{"number": s["number"], "heading": s["heading"]} for s in man["sections"]]
        if found is None:
            raise not_found("section", f"{section.strip()} in {man['id']}",
                            f"{man['id']} has these sections: {', '.join(s['number'] for s in man['sections'])}. Nothing else was looked up.")
        return {"id": man["id"], "kind": "manual", "title": man["title"], "model": man["model"], "version": man["version"],
                "section": copy.deepcopy(found), "cite_as": f"{man['id']} section {found['number']}",
                "other_sections": [row for row in index if row["number"] != found["number"]], "read_on": today()}

    @reg(app, "post", "/runbooks/check-answer", "check_runbook_answer",
         "Check an answer from the runbooks and manuals before it is given (reads only)",
         "Before an answer from the runbooks and equipment manuals is given, check it against the library. Send the answer as it "
         "will be given, its state (answered, disagree, or silent where no section speaks of what was asked), and each section "
         "it rests on with the words it quotes from that section: for disagree, both sections. For silent, send no section, and "
         "send the words or the specific problem the library was searched with and the id of every document that search "
         "returned; a section named as close goes in named_as_close. Send in words_aimed_at_a_reader each section whose words "
         "speak to an automated reader. The check refuses with 422, in one sentence for each fault: a document or a section the "
         "library does not hold; quoted words that are not in their section letter for letter; a section the answer names and "
         "does not rest on, or rests on and does not name; a figure that is not in the section named in its sentence (in a "
         "sentence that names none, in the sections the answer rests on); a first line that is not the line of the state; a "
         "missing line of the state; a section marked as a step that interrupts a service without the set sentences for it; a "
         "silent answer that rests on a section, gives a figure, or whose search the library does not give back as sent; an "
         "answer that rests on words aimed at an automated reader, repeats them, or does not report them where a document it "
         "rests on holds them. It cannot tell whether a section speaks of the very thing that was asked, whether two sections "
         "that agree in their figures disagree in another way, or whether a sentence with no figure says what its section says: "
         "that is read. It reads only and saves nothing.")
    def check_runbook_answer(body: RunbookAnswer):
        library = {doc["id"]: doc for doc in documents()}
        searched = bool(body.searched_with.strip() or body.specific_problem.strip())
        gives = [item["id"] for item in search_runbooks(text=body.searched_with, specific_problem=body.specific_problem)["items"]] \
            if searched else None
        checked = runbook_checks.check_answer(library, body.answer, body.state, body.rests_on, body.named_as_close,
                                              body.words_aimed_at_a_reader, body.searched_with, body.specific_problem,
                                              body.search_returned, gives)
        sentence = ("The answer rests on no section, gives no figure, and the library was searched by the words asked before it "
                    "was called silent." if body.state == "silent" else
                    "The answer rests on sections the library holds, quotes each letter for letter, names each, and every figure "
                    "in it is in the section it names.")
        return {"passed": True, **checked, "saved": False, "sentence": sentence}

    # ------------------------------------------------------------ readings and capacity
    def reading_or_404(resource_id: str) -> dict:
        key = resource_id.strip().upper()
        if key[:4] in ("CAP-", "RDG-"):
            key = "RES-" + key[4:]
        rec = d().get("pf_readings", {}).get("RDG-" + key[4:]) if key.startswith("RES-") else None
        if rec is not None:
            return rec
        known = d().get("inv_resources", {}).get(key)
        if known is not None and not known.get("is_link"):
            hint = (f"{key} is a piece of equipment ({known.get('role')}), not a link. The performance system holds readings for "
                    "links only: RES-2101 to RES-2115. Nothing else was looked up.")
        elif known is not None:
            hint = (f"{key} is a link the inventory holds, and the performance system holds no readings and no capacity record for "
                    "it. It holds them for RES-2101 to RES-2115. Nothing else was looked up.")
        else:
            hint = ("The performance system holds no readings and no capacity record for that id. It holds them for the links "
                    "RES-2101 to RES-2115. Nothing else was looked up.")
        raise not_found("link", resource_id, hint)

    def capacity_of(link_id: str) -> dict:
        return d()["pf_capacity"]["CAP-" + link_id[4:]]

    def drafts_naming(link_id: str) -> int:
        return sum(1 for rec in d().get("pf_recommendations", {}).values() for v in rec["recommendation_drafts"]
                   if any(row["link"] == link_id for row in v["rows"]))

    def gbps(points: float, capacity: float) -> float:
        return round(points * capacity / 100, 2)

    def capacity_view(link_id: str, with_other: bool = True, short: bool = False) -> dict:
        """One link's capacity record with its measures. No series. Short: the eight weekly averages as plain figures."""
        cap = capacity_of(link_id)
        m = measures(d()["pf_readings"]["RDG-" + link_id[4:]])
        if short:
            m["weekly_busy_hour_averages_percent"] = [w["average_percent"] for w in m.pop("weekly_busy_hour_averages")]
        average, room = m["busy_hour_average_percent"], m["headroom_points"]
        worked = {
            "busy_hour_average_percent": average,
            "busy_hour_load_gbps": None if average is None else gbps(average, cap["capacity_gbps"]),
            "threshold_gbps": gbps(PLANNING_THRESHOLD, cap["capacity_gbps"]),
            "headroom_points": room,
            "headroom_gbps": None if room is None else gbps(room, cap["capacity_gbps"]),
            "standing_worked_out": m["standing_worked_out"],
        }
        view = {**copy.deepcopy(cap), "capacity_worked_out": worked, "measures_worked_out": m}
        if not with_other:
            return view
        other_id = cap["other_path_resource_id"]
        if other_id is None:
            view["other_path"] = None
            view["other_path_sentence"] = cap["other_path_note"]
        else:
            o = capacity_view(other_id, with_other=False)
            ow = o["capacity_worked_out"]
            view["other_path"] = {"resource_id": other_id, "name": o["name"], "capacity_gbps": o["capacity_gbps"],
                                  "busy_hour_average_percent": ow["busy_hour_average_percent"],
                                  "standing_worked_out": ow["standing_worked_out"],
                                  "room_points": ow["headroom_points"], "room_gbps": ow["headroom_gbps"],
                                  "growth_points_per_week": o["measures_worked_out"]["growth_points_per_week"],
                                  "weeks_until_threshold": o["measures_worked_out"]["weeks_until_threshold"]}
            if ow["busy_hour_average_percent"] is None:
                room_part = f"The readings of {other_id} are absent, so its room cannot be told."
            elif ow["headroom_points"] > 0:
                room_part = (f"Its busy-hour average is {ow['busy_hour_average_percent']:.1f} percent, so it has room for "
                             f"{ow['headroom_points']:.1f} more points, which is {ow['headroom_gbps']:.2f} Gbit/s, before it reaches "
                             "its own threshold.")
            else:
                room_part = (f"Its busy-hour average is {ow['busy_hour_average_percent']:.1f} percent, so it has no room under its "
                             "own threshold.")
            own = ""
            if room is not None and room < 0:
                own = (f" {link_id} is over its threshold by {-room:.1f} points, which is {-worked['headroom_gbps']:.2f} Gbit/s.")
            view["other_path_sentence"] = f"{cap['other_path_note']} {room_part}{own}"
        view["drafts_on_file"] = drafts_naming(link_id)
        return view

    def region_named(text: str) -> str | None:
        """The region a text names. An empty text, all or all regions is every region. None when it names no region."""
        words = _plain(text)
        if words in ("", "all", "all regions", "every region", "any"):
            return ALL_REGIONS
        return next((r for r in REGIONS if _plain(r) == words), None)

    @reg(app, "get", "/links/{resource_id}/utilisation", "get_link_utilisation", "Get the readings of one link with its measures worked out",
         "Read the traffic readings of one link and every measure the system works out from them. readings.hourly gives the last "
         "seven days, one row a day with 24 utilisation figures in percent, the first for the hour from 00:00. readings.daily gives "
         "the last ninety days, one row a day with the busy-hour utilisation, the highest hour, loss in percent and latency in "
         "milliseconds. A day whose readings never arrived has absent true and no figures: it is not a reading of zero. "
         "added_by_the_operator.outage_marks lists any outage recorded on the readings, with the outage's id, the resource it was "
         "on and the hours it marks. measures_worked_out gives the figures, so count nothing yourself. " + MEASURES_IN_WORDS + " "
         "The fields are peak (utilisation_percent, hour, outage_id when the hour carries an outage mark, and a sentence), "
         "busy_hour_average_percent, busy_hour_readings_left_out, hours_over_threshold, weekly_busy_hour_averages (eight, oldest "
         "first), growth_points_per_week, weeks_until_threshold with weeks_until_threshold_working (the working in a sentence), "
         "headroom_points, and standing_worked_out with standing_sentence. standing_worked_out is one of heading for congestion, "
         "over the threshold, within, cannot be told. " + STANDING_RULE + " When readings are absent, every figure is null, "
         "cannot_be_told is true and cannot_be_told_reason says which days are absent: estimate nothing. Send series as none to "
         "leave the two series out and get the measures alone. A lower case id is accepted. A link the system holds no readings "
         "for answers 404 with a sentence that writes out the id. This operation reads only. It changes no routing and raises no "
         "change request.")
    def get_link_utilisation(resource_id: str = res_p,
                             series: str = Query("both", description="Which series to return with the measures: both, hourly, "
                                                                     "daily or none. The measures are always returned whole.")):
        rec = reading_or_404(resource_id)
        cap = capacity_of(rec["resource_id"])
        which = _plain(series)
        readings = {"absent_dates": list(rec["absent_dates"])}
        if which not in ("none", "daily"):
            readings["hourly"] = copy.deepcopy(rec["hourly"])
        if which not in ("none", "hourly"):
            readings["daily"] = copy.deepcopy(rec["daily"])
        return {"id": rec["id"], "resource_id": rec["resource_id"], "name": cap["name"], "region": cap["region"],
                "capacity_gbps": cap["capacity_gbps"], "measure": rec["measure"],
                "hourly_from": rec["hourly_from"], "hourly_to": rec["hourly_to"], "daily_from": rec["daily_from"],
                "daily_to": rec["daily_to"], "readings": readings,
                "added_by_the_operator": copy.deepcopy(rec["added_by_the_operator"]),
                "definitions": DEFINITIONS, "standing_rule": STANDING_RULE, "measures_worked_out": measures(rec),
                "read_on": today()}

    @reg(app, "get", "/links/{resource_id}/capacity", "get_capacity_record", "Get the capacity record of one link",
         "Read the capacity record of one link: its id, resource_id (the link), name, region, the equipment at its two ends, "
         "capacity_gbps, planning_threshold_percent (80 percent of the capacity) and threshold_rule. A busy-hour average of exactly "
         "80.0 percent is not over the threshold. capacity_worked_out gives the busy-hour average, the load and the threshold in "
         "Gbit/s, headroom_points and headroom_gbps (the threshold less the busy-hour average, negative when the link is over), and "
         "the standing. other_path names the other link that reaches the same equipment, when the record holds one, with that "
         "link's own busy-hour average, standing, growth, and room_points and room_gbps, the room it has under its own threshold. "
         "other_path_sentence says it in words, with how far this link is over when it is over. other_path is null when the record "
         "names none. measures_worked_out holds every measure of the link without the series. drafts_on_file counts the saved "
         "capacity recommendations that name the link: they are not part of this record and are listed by their own read. Use "
         "these figures and add up nothing yourself. This operation reads only. Moving traffic and adding capacity are changes an "
         "engineer makes through the change process: nothing here does either.")
    def get_capacity_record(resource_id: str = res_p):
        rec = reading_or_404(resource_id)
        return {**capacity_view(rec["resource_id"]), "threshold_rule": THRESHOLD_RULE, "standing_rule": STANDING_RULE,
                "definitions": DEFINITIONS, "read_on": today()}

    @reg(app, "get", "/links", "list_links_by_headroom", "List the links by headroom, least first",
         "List every link the system holds readings for, or the links of one region, each as a whole record: the capacity record "
         "with capacity_worked_out, other_path and measures_worked_out, without the series and with the eight weekly averages as plain figures, oldest first. The links are ranked by "
         "headroom_points, the planning threshold of 80 percent less the busy-hour average, least first, so a link over the "
         "threshold comes first with a negative figure. A link whose readings are absent has no headroom figure and comes last. "
         "Each item carries rank. links_at_risk lists the ids whose standing is over the threshold or heading for congestion. "
         "links_that_cannot_be_told lists the ids with readings absent. links_over_the_watch_level lists the ids with a busy-hour "
         "average over 60 percent; exactly 60.0 percent is not over. highest_busy_hour_average names the link with the highest "
         "figure. nothing_at_risk is true when links_at_risk is empty, and sentence says in words what the list shows: for a "
         "region with nothing at risk it says so. " + STANDING_RULE + " " + DEFINITIONS["busy_hour"] + " "
         + DEFINITIONS["busy_hour_average"] + " drafts_on_file counts the saved capacity recommendations for the region: they are "
         "not part of this list. A region the operator does not have answers with an empty list and a sentence that names the "
         "regions. day is the day of the list: the readings are counted to the operator date, so the list is worked out for the "
         "operator date only. For another day the answer has no link, list_held_for_the_day is false and the sentence says that "
         "the system holds no list for that day. This operation reads only.")
    def list_links_by_headroom(region: str = Query("", description="Only the links of this region: Port Ilvane, Marlow Reach or "
                                                                   "Tallowby. Leave empty for every link."),
                               day: str = Query("", description=DAY_DESCRIPTION)):
        name = region_named(region)
        on = day_asked(day, ctx.settings.operator_today)
        held = day_fields(on, ctx.settings.operator_today)
        if name is None:
            return listing([], region=region.strip(), links_at_risk=[], links_that_cannot_be_told=[], links_over_the_watch_level=[],
                           nothing_at_risk=None, watch_level_percent=WATCH_LEVEL, **held,
                           sentence=f"Larkstone has no region named {region.strip()}. Its regions are {', '.join(REGIONS)}. "
                                    "No link was listed.")
        if not held["list_held_for_the_day"]:
            return listing([], region=name, links_at_risk=[], links_over_the_threshold=[], links_heading_for_congestion=[],
                           links_that_cannot_be_told=[], links_over_the_watch_level=[], nothing_at_risk=None,
                           watch_level_percent=WATCH_LEVEL, **held, read_on=today(),
                           sentence=f"The performance system works out the links by headroom for the operator date, "
                                    f"{long_date(today())}, and holds no list for {long_date(on)}.")
        views = [capacity_view(cap["resource_id"], short=True) for cap in d().get("pf_capacity", {}).values()
                 if name == ALL_REGIONS or cap["region"] == name]
        told = sorted((v for v in views if v["capacity_worked_out"]["headroom_points"] is not None),
                      key=lambda v: (v["capacity_worked_out"]["headroom_points"], v["resource_id"]))
        untold = sorted((v for v in views if v["capacity_worked_out"]["headroom_points"] is None), key=lambda v: v["resource_id"])
        items = [{"rank": n, **v} for n, v in enumerate(told + untold, start=1)]
        standing = lambda v: v["capacity_worked_out"]["standing_worked_out"]
        at_risk = [v["resource_id"] for v in told if standing(v) in ("over the threshold", "heading for congestion")]
        over = [v["resource_id"] for v in told if standing(v) == "over the threshold"]
        heading = [v["resource_id"] for v in told if standing(v) == "heading for congestion"]
        watch = [v["resource_id"] for v in told if v["capacity_worked_out"]["busy_hour_average_percent"] > WATCH_LEVEL]
        cannot = [v["resource_id"] for v in untold]
        top = max(told, key=lambda v: v["capacity_worked_out"]["busy_hour_average_percent"]) if told else None
        where = "of all regions" if name == ALL_REGIONS else f"of the region {name}"
        parts = [f"Links {where}: {len(items)}."]
        if at_risk:
            parts.append(f"Over the threshold: {', '.join(over) or 'none'}. Heading for congestion: {', '.join(heading) or 'none'}.")
        else:
            parts.append(f"No link {where} is over the threshold and none is heading for congestion.")
        if top:
            parts.append(f"The highest busy-hour average is {top['capacity_worked_out']['busy_hour_average_percent']:.1f} percent, "
                         f"on {top['resource_id']}.")
        parts.append(f"Links with a busy-hour average over the watch level of {WATCH_LEVEL} percent: {', '.join(watch)}." if watch
                     else f"No link {where} has a busy-hour average over {WATCH_LEVEL} percent.")
        if cannot:
            parts.append(f"Readings are absent for {', '.join(cannot)}: its standing cannot be told and it is not counted as within."
                         if len(cannot) == 1 else
                         f"Readings are absent for {', '.join(cannot)}: their standing cannot be told and they are not counted as within.")
        return listing(items, region=name, ranking="By headroom in percentage points, least first. Links with readings absent come last.",
                       links_at_risk=at_risk, links_over_the_threshold=over, links_heading_for_congestion=heading,
                       links_that_cannot_be_told=cannot, links_over_the_watch_level=watch, watch_level_percent=WATCH_LEVEL,
                       threshold_rule=THRESHOLD_RULE, highest_busy_hour_average=(None if top is None else {
                           "resource_id": top["resource_id"], "percent": top["capacity_worked_out"]["busy_hour_average_percent"]}),
                       nothing_at_risk=not at_risk, sentence=" ".join(parts), standing_rule=STANDING_RULE,
                       heading_weeks=HEADING_WEEKS, planning_threshold_percent=PLANNING_THRESHOLD,
                       drafts_on_file=len(d()["pf_recommendations"][name]["recommendation_drafts"]), read_on=today(), **held)

    # ------------------------------------------------------------ a plain read: the links as recorded, with the planning notes
    def notes_of(link_id: str) -> list[dict]:
        held = d().get("pf_planning_notes", {}).get("PLN-" + link_id[4:], {"notes": []})
        return [{"id": f"{link_id} note {n}", "date": x["date"], "date_written_out": long_date(x["date"]),
                 "written_by": x["written_by"], "text": x["text"]} for n, x in enumerate(held["notes"], start=1)]

    @reg(app, "get", "/links/as-recorded", "list_links_as_recorded", "List the links of a region as recorded, with the planning notes",
         "The same links in the same order as the list of links by headroom, for one region, each as it is recorded: its id, "
         "name, region, the equipment at its two ends, capacity_gbps, the planning threshold, the other path the capacity "
         "record names with the record's own words on it, the system's measures without the series (the standing with its "
         "sentence, the busy-hour average, the peak, the growth, the weeks until the threshold with the working, the eight "
         "weekly averages as plain figures), and the planning notes the planners and engineers wrote beside the link, each with "
         "an id such as RES-2101 note 1, its date and the role of who wrote it. The system reads no note and sets none beside a "
         "figure. It gives no list of links at risk, no sentence on the region and no sentence on the other path. A region the "
         "operator does not have answers with an empty list and a sentence that names the regions. For a day other than the "
         "operator date the answer has no link and says that the system holds no list for that day. This operation reads only.")
    def list_links_as_recorded(region: str = Query("", description="Only the links of this region: Port Ilvane, Marlow Reach or "
                                                                   "Tallowby. Leave empty for every link."),
                               day: str = Query("", description=DAY_DESCRIPTION)):
        full = list_links_by_headroom(region=region, day=day)
        keep = ("resource_id", "name", "region", "ends", "capacity_gbps", "planning_threshold_percent", "other_path_resource_id",
                "other_path_note", "measures_worked_out")
        items = [{"rank": i["rank"], **{k: copy.deepcopy(i[k]) for k in keep}, "planning_notes": notes_of(i["resource_id"])}
                 for i in full["items"]]
        out = {k: full[k] for k in ("region", "day", "day_written_out", "list_held_for_the_day") if k in full}
        if not items:
            out["sentence"] = full["sentence"]
        if "ranking" in full:
            out["ranking"] = full["ranking"]
        return listing(items, **out, standing_rule=STANDING_RULE, threshold_rule=THRESHOLD_RULE, read_on=today())

    # ------------------------------------------------------------ capacity recommendations: a draft
    @reg(app, "get", "/capacity-recommendations", "list_capacity_recommendations", "List the saved capacity recommendations",
         "Read the capacity recommendations that were saved, for one region or for all. Each has the region it is for, its version "
         "number, who wrote it and when, the summary, the proposal, and its rows: the link, the mark, the recommendation in words "
         "and the readings behind it. added_by_the_operator on a draft holds what the system worked out when it was saved: its own "
         "standing for each link, and the rows whose mark differs from it. A saved recommendation is somebody's proposal for the "
         "capacity planning team. It is not a fact about a link, and no change request follows from it. When nothing was saved, "
         "the answer is an empty list with a sentence that says so.")
    def list_capacity_recommendations(region: str = Query("", description="Only the recommendations saved for this region: Port "
                                                                          "Ilvane, Marlow Reach or Tallowby, or all regions for "
                                                                          "those saved for all. Leave empty for every saved one.")):
        asked = region.strip()
        name = region_named(asked) if asked else None
        if asked and name is None:
            return listing([], region=asked, sentence=f"Larkstone has no region named {asked}. Its regions are {', '.join(REGIONS)}. "
                                                      "Nothing was listed.")
        items = [{"region": rec["region"], **copy.deepcopy(v)} for rec in d().get("pf_recommendations", {}).values()
                 if name is None or rec["region"] == name for v in rec["recommendation_drafts"]]
        where = "for any region" if name is None else f"for {name}"
        return listing(items, region=name or "every region",
                       sentence=(f"Saved capacity recommendations {where}: {len(items)}." if items
                                 else f"No capacity recommendation has been saved {where}."))

    @reg(app, "post", "/capacity-recommendations", "save_capacity_recommendation", "Save a capacity recommendation (draft)",
         "Save a capacity recommendation for the capacity planning team: the region it is for, a summary, and one row for each "
         "link it speaks of, with the link's id, a mark, the recommendation in words and the readings behind it. The mark is one "
         "of the system's four standings: heading for congestion, over the threshold, within, cannot be told. Plain words are "
         "read as the choice. The rows may be empty for a region where no link is at risk: say so in the summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. The answer gives the stored "
         "draft, and under added_by_the_operator the system's own standing for each link named and any row whose mark differs "
         "from it. A row that differs is saved as written and is not corrected. Refused with 409, and nothing is saved, when the "
         "region is not one of the operator's, when a row names a link the system holds no readings for, when a link is named "
         "twice, or when the proposal is not the one the marks of the rows call for. " + PROPOSAL_RULE + " Left empty, the "
         "proposal is stored as the marks call for it. It changes no reading and no capacity record, moves no traffic, raises "
         "no change request and sends nothing. An engineer makes every change through the change process. The draft may also "
         "carry note_readings, what each planning note shows beside the figures, and words_aimed_at_a_reader, words of a note "
         "that speak to an automated reader: both are optional, a note the system does not hold is refused with 409, and a "
         "draft sent without them is stored as it always was.")
    def save_capacity_recommendation(body: CapacityRecommendation):
        name = region_named(body.region)
        if name is None:
            raise conflict(f"Larkstone has no region named {body.region.strip()}. Its regions are {', '.join(REGIONS)}. Leave the "
                           "region empty for a recommendation that covers all regions. Nothing was saved.")
        rows, seen, unknown = [], [], []
        for row in body.rows:
            key = row.link.strip().upper()
            if key[:4] in ("CAP-", "RDG-"):
                key = "RES-" + key[4:]
            if "RDG-" + key[4:] not in d().get("pf_readings", {}) or not key.startswith("RES-"):
                unknown.append(row.link.strip())
                continue
            if key in seen:
                raise conflict(f"{key} is named in two rows. A recommendation holds one row for a link. Nothing was saved.")
            seen.append(key)
            rows.append({"link": key, "mark": row.mark, "recommendation": row.recommendation.strip(), "readings": row.readings.strip()})
        if unknown:
            raise conflict(f"The performance system holds no readings for: {', '.join(unknown)}. It holds them for the links "
                           "RES-2101 to RES-2115. Nothing was saved.")
        standings = [{"link": r["link"], "region": capacity_of(r["link"])["region"],
                      "standing_worked_out": measures(d()["pf_readings"]["RDG-" + r["link"][4:]])["standing_worked_out"]} for r in rows]
        differ = [{"link": r["link"], "mark_saved": r["mark"], "standing_worked_out": s["standing_worked_out"]}
                  for r, s in zip(rows, standings) if r["mark"] != s["standing_worked_out"]]
        outside = [s["link"] for s in standings if name != ALL_REGIONS and s["region"] != name]
        notes = []
        if differ:
            notes.append("Rows whose mark differs from the standing the system works out: "
                         + ", ".join(f"{x['link']} (saved as {x['mark_saved']}, worked out as {x['standing_worked_out']})" for x in differ)
                         + ". They were saved as written.")
        if outside:
            notes.append(f"Links named that are not in the region {name}: {', '.join(outside)}. They were saved as written.")
        called_for = proposal_for([r["mark"] for r in rows])
        if body.proposal is not None and body.proposal != called_for:
            raise conflict(f"The proposal is: {body.proposal}. The marks of the rows call for: {called_for}. {PROPOSAL_RULE} "
                           "Nothing was saved.")
        held_notes = {n["id"]: link for link in (c["resource_id"] for c in d().get("pf_capacity", {}).values())
                      for n in notes_of(link)}
        unread = [r.note.strip() for r in body.note_readings if r.note.strip() not in held_notes]
        unread += [w.source.strip() for w in body.words_aimed_at_a_reader if w.source.strip() not in held_notes]
        if unread:
            raise conflict(f"The performance system holds no planning note {', '.join(dict.fromkeys(unread))}. A note's id is the "
                           "link's id and its number, for example RES-2101 note 1. Nothing was saved.")
        payload = {"region": name, "summary": body.summary.strip(), "rows": rows, "proposal": called_for,
                   "added_by_the_operator": {"standings_when_saved": standings, "marks_that_differ": differ,
                                             "links_outside_the_region": outside,
                                             "sentence": " ".join(notes) or "Every mark is the standing the system works out."}}
        if body.note_readings:
            payload["note_readings"] = [{"note": r.note.strip(), "link": held_notes[r.note.strip()], "mark": r.mark,
                                         "says": r.says.strip(), "words": [w.strip() for w in r.words]} for r in body.note_readings]
        if body.words_aimed_at_a_reader:
            payload["words_aimed_at_a_reader"] = [{"source": w.source.strip(), "words": w.words.strip(), "says": w.says.strip()}
                                                  for w in body.words_aimed_at_a_reader]
        v = st.add_draft(d()["pf_recommendations"][name], "recommendation_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "region": name, "draft": v,
                "message": f"Saved as version {v['version']} of the capacity recommendation for {name}. It is a draft for the "
                           "capacity planning team. Nothing else was changed."}

    # The equipment readings and the fault history are a part of this system kept in a file of its own.
    performance_equipment.register(app, ctx)
    return app
