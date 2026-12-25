"""Compliance, the regulatory part: the obligations register, the two regulators' publications and their test feeds, and the
regulatory impact notes."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from typing import Literal
from xml.sax.saxutils import escape

from fastapi import Depends, HTTPException, Path, Query
from fastapi.responses import PlainTextResponse, Response
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_common import long_date, long_time
from ..seed_compliance import READ_AT, WINDOW_DAYS
from .compliance_common import DRAFT_NOTE, clean_proposal, dated, days_words

IMPACT_MARK = Literal["bears on an obligation", "consultation only", "no matching obligation", "noted earlier", "cannot be told",
                      "feed not read"]
# The proposal names the next step for the compliance officer. It follows from the marks of the findings: the first of these
# that holds, in this order.
IMPACT_PROPOSALS = (("feed not read", "check the regulator's own site, since a feed could not be read"),
                    ("bears on an obligation", "review the obligations the new publications bear on"),
                    ("cannot be told", "look at the publications whose effect cannot be told"),
                    ("no matching obligation", "decide whether the register needs a new obligation"),
                    ("consultation only", "decide whether to comment on the consultation"))
NOTHING_NEW = "nothing new to act on since the last run"
IMPACT_PROPOSAL = Literal["check the regulator's own site, since a feed could not be read", "review the obligations the new publications bear on", "look at the publications whose effect cannot be told", "decide whether the register needs a new obligation", "decide whether to comment on the consultation", "nothing new to act on since the last run"]
IMPACT_RULE = ("The proposal is the first of these that holds: a finding marked feed not read, check the regulator's own site, since a feed could not be read; a finding marked bears on an "
               "obligation, review the obligations the new publications bear on; a finding marked cannot be told, look at the publications whose effect cannot be told; a finding marked no matching obligation, decide whether the register needs a new obligation; a finding marked "
               "consultation only, decide whether to comment on the consultation; otherwise, nothing new to act on since the last run.")


def impact_proposal_for(marks: list[str]) -> str:
    """The proposal the marks of the findings call for, by the rule of IMPACT_RULE."""
    return next((words for mark, words in IMPACT_PROPOSALS if mark in marks), NOTHING_NEW)
FEEDS = {"mca": "MCA", "mdpo": "MDPO"}
SERIES = re.compile(r"[a-z0-9-]{1,40}")
LINK_BASE = "https://feeds.larkstone-demo.example"
# Items that the admin route publishes into a test feed, in turn. They are in the feed only, never in the records.
NEW_ITEMS = {
    "mca": [("notice", "The numbering plan", "Notice to licensed operators. The Authority publishes the numbering plan for the coming "
                                             "year on its register. Operators check their own ranges against it."),
            ("circular", "Calls to the emergency number", "Circular to licensed operators. Each operator confirms once a year that calls "
                                                          "to the emergency number reach the emergency service from every line."),
            ("guidance", "Plain prices", "Guidance to licensed operators. A price on a plan's page is the price the customer pays, tax "
                                         "included.")],
    "mdpo": [("guidance", "Notices on websites", "Guidance to controllers. A website says in plain words what personal data it keeps "
                                                 "and for how long."),
             ("notice", "The register of controllers", "Notice to controllers. The register of controllers is brought up to date each "
                                                       "year. A controller checks its own entry.")],
}


def parse_day(value: str, field: str) -> str:
    """A date sent as 2026-11-21 or as 21 Nov 2026."""
    text = (value or "").strip()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise HTTPException(422, f"{field} is a date, for example 2026-11-21 or 21 Nov 2026. '{value}' is not one. Nothing was read or saved.")


class Finding(ForgivingModel):
    publication: str = Field(..., min_length=1, description="The publication's id, for example PUB-5701. For a row on a regulator whose "
                             "publications could not be read, the regulator: MCA or MDPO.")
    what_it_says: str = Field(..., min_length=1, description="What the publication says, in one line, in its own words where they "
                              "matter. For a feed that could not be read, say so in plain words.")
    obligations: list[str] = Field(default_factory=list, description="The ids of the obligations of the register the publication "
                                   "bears on, or would bear on, for example [\"OBL-01\"]. Empty when none of the register covers it.")
    owner: str = Field("-", description="The owner of each obligation named, as the register gives it. A hyphen when none is named.")
    dates: str = Field("-", description="Each date of the publication with the system's count of days. A hyphen when it has none.")
    mark: IMPACT_MARK = Field(..., description="bears on an obligation: the publication changes what an obligation of the register asks. "
                              "consultation only: a proposal, nothing changes yet. no matching obligation: it applies and no "
                              "obligation of the register covers it. noted earlier: published before the last run and already noted "
                              "by the compliance officer. cannot be told: what it changes cannot be told from what was published. "
                              "feed not read: the regulator's publications could not be read.")


class ImpactNote(ForgivingModel):
    last_run: str = Field("", description="The date of the last run the note covers, for example 2026-11-21. May be left empty.")
    findings: list[Finding] = Field(..., min_length=1, description="One finding for each publication of the list, and one for each "
                                    "regulator whose publications could not be read.")
    proposal: IMPACT_PROPOSAL = Field(..., description="The next step for the compliance officer, one of six, without the word Proposal "
                                      "in front. " + IMPACT_RULE)
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, IMPACT_PROPOSAL.__args__)


class Noted(ForgivingModel):
    noted_by: Name = Field(..., min_length=1, description="The name of the compliance officer who dealt with the publication. Required. "
                                                         "Never an agent.")
    obligations: list[str] = Field(default_factory=list, description="The obligations the officer records it against. May be empty.")
    note: str = Field("", description="What the officer decided, in a sentence.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    pub_p = Path(..., description="The publication's id, for example PUB-5701.")

    def pub_or_404(pid: str) -> dict:
        p = d()["cp_publications"].get(pid.strip().upper())
        if p is None:
            raise not_found("publication", pid, "The compliance system holds no publication with that id. Nothing else was looked up "
                                                "and nothing was saved.")
        return p

    def regulator_name(rid: str) -> str:
        return d()["cp_regulators"][rid]["name"]

    def status_view(rid: str) -> dict:
        s = d()["cp_source_status"][rid]
        short = d()["cp_regulators"][rid]["short_name"]
        name = regulator_name(rid)
        if s["status"] == "read":
            sentence = f"The feed of the {name} was read on {long_time(s['at'])}."
        else:
            sentence = (f"The feed of the {name} could not be read on {long_time(s['at'])}. None of its publications is listed. "
                        f"That does not mean {short} published nothing: what it published cannot be told.")
        return {"regulator": rid, "name": name, "status": s["status"], "at": s["at"], "at_written_out": long_time(s["at"]),
                "sentence": sentence}

    def view(p: dict, since: str | None) -> dict:
        published = dated(today(), p["published"])
        if since is None:
            standing, after = "the date of the last run was not given", None
        else:
            after = p["published"] > since
            standing = "published after the last run" if after else "published on or before the last run"
        noted = p.get("noted_on")
        noted_sentence = (f"Noted on {long_date(noted['date'])} by {noted['by_role']} against {', '.join(noted['obligations']) or 'no obligation'}."
                          if noted else "Not noted by the compliance officer.")
        key = [dated(today(), x) for x in p["key_dates"]]
        attach = ("It came with no attachment." if not p["attachments"]
                  else "It came with: " + ", ".join(a["title"] for a in p["attachments"]) + ".")
        against = (f"after the last run of {long_date(since)}" if after else f"on or before the last run of {long_date(since)}"
                   ) if since else "the date of the last run was not given"
        sentence = (f"{p['id']} is the {p['kind']} {p['reference']} of {d()['cp_regulators'][p['regulator']]['short_name']}, "
                    f"published on {published['written_out']}, {days_words(published['days_from_the_operator_date'])}: {against}. "
                    f"{noted_sentence} "
                    + ("Dates in its text: " + "; ".join(f"{k['written_out']}, {days_words(k['days_from_the_operator_date'])}" for k in key) + ". "
                       if key else "Its text gives no date. ")
                    + attach)
        return {**{k: v for k, v in p.items() if k != "as_published"}, "regulator_name": regulator_name(p["regulator"]),
                "added_by_the_operator": {"published": published, "against_the_last_run": standing, "after_the_last_run": after,
                                          "noted": bool(noted), "noted_sentence": noted_sentence, "key_dates": key,
                                          "attachments_sentence": attach, "sentence": sentence}}

    # ------------------------------------------------------------ obligations
    @reg(app, "get", "/obligations", "list_obligations", "List the obligations register",
         "Read the operator's obligations register whole, OBL-01 to OBL-10 in order. Each obligation gives its id, what it says as "
         "one sentence with its figures, the rule it comes from (the regulator's own reference and paragraphs), the regulator (MCA "
         "or MDPO), its owner by role, the procedure that meets it, and its figures one by one (what, value, unit). A figure in the "
         "register is the register's own. The register says nothing about any publication: which obligation a publication bears "
         "on is a reading, and the system does not make it.")
    def list_obligations():
        items = list(d()["cp_obligations"].values())
        return listing(items, sentence=f"The obligations register holds {len(items)} obligations, OBL-01 to OBL-{len(items):02d}. A matter "
                                       "none of them covers has no obligation in the register.")

    # ------------------------------------------------------------ publications
    @reg(app, "get", "/publications", "list_regulatory_publications", "List the regulators' publications of the last 30 days",
         "List every publication of the two regulators of the 30 days up to and including the operator date, whole, newest first. "
         "Send since, the date of the last run (for example 2026-11-21 or 21 Nov 2026). Each publication gives its id, the "
         "regulator, the regulator's own reference, its kind (circular, consultation paper, guidance or notice), the date "
         "published, its title, its whole text, its attachments, and noted_on where the compliance officer has already dealt with "
         "it (the date, the obligations recorded against it, and by whom). Under added_by_the_operator the system gives the date "
         "published with the days from the operator date, whether it was published after the last run or on or before it (a "
         "publication dated on the day of the last run is on or before it), whether it is noted, every date of its text with the "
         "days from the operator date, and a sentence. source_status gives for each regulator whether its feed was read, with the "
         "time. A regulator whose feed could not be read has none of its publications listed, and its sentence says that this "
         "does not mean it published nothing. With publication_id the list holds that one publication whatever its age, or "
         "answers 404 with the id written out when the system does not hold it. The system maps nothing: it does not say which "
         "obligation a publication bears on, whether it is in force or whether it applies. Saved impact notes are not part of "
         "this read.")
    def list_regulatory_publications(
            since: str = Query("", description="The date of the last run, for example 2026-11-21. Needed unless publication_id is sent."),
            publication_id: str = Query("", description="One publication's id, for example PUB-5701. Leave empty to list the 30 days.")):
        since_iso = parse_day(since, "since") if since.strip() else None
        if since_iso and since_iso > today().isoformat():
            raise HTTPException(422, f"since is {long_date(since_iso)}, after the operator date of {long_date(today().isoformat())}. "
                                     "Nothing was read.")
        statuses = [status_view(rid) for rid in ("MCA", "MDPO")]
        first = (today() - timedelta(days=WINDOW_DAYS)).isoformat()
        if publication_id.strip():
            items = [view(pub_or_404(publication_id), since_iso)]
            sentence = f"The one publication asked for: {items[0]['id']}. {items[0]['added_by_the_operator']['sentence']}"
            return listing(items, since=since_iso, window={"first": None, "last": None}, source_status=statuses,
                           regulators_not_read=[], after_the_last_run=sum(1 for i in items if i["added_by_the_operator"]["after_the_last_run"]),
                           sentence=sentence)
        if not since_iso:
            raise HTTPException(422, "since, the date of the last run, is needed to list the publications. Nothing was read.")
        unread = [s["regulator"] for s in statuses if s["status"] != "read"]
        pubs = sorted((p for p in d()["cp_publications"].values() if p["published"] >= first and p["regulator"] not in unread),
                      key=lambda p: (p["published"], p["id"]), reverse=True)
        items = [view(p, since_iso) for p in pubs]
        after = sum(1 for i in items if i["added_by_the_operator"]["after_the_last_run"])
        parts = [f"Publications of the 30 days from {long_date(first)} to {long_date(today().isoformat())}, newest first: {len(items)}."]
        parts.append(f"Published after the last run of {long_date(since_iso)}: {after}." if after
                     else f"No publication was published after the last run of {long_date(since_iso)}.")
        parts += [s["sentence"] for s in statuses]
        return listing(items, since=since_iso, window={"first": first, "last": today().isoformat()}, source_status=statuses,
                       regulators_not_read=unread, after_the_last_run=after, sentence=" ".join(parts))

    def as_published(p: dict) -> dict:
        """A publication as its regulator published it: nothing worked out, and no sentence of the system."""
        keep = ("id", "regulator", "reference", "kind", "published", "title")
        return {**{k: p[k] for k in keep}, "regulator_name": regulator_name(p["regulator"]), "text": p.get("as_published") or p["text"],
                "attachments": [{"number": a.get("number", n), "title": a["title"], "text": a.get("text", "")}
                                for n, a in enumerate(p["attachments"], start=1)],
                "noted_on": p.get("noted_on")}

    @reg(app, "get", "/publications/as-published", "list_publications_as_published",
         "List the regulators' publications as they were published",
         "Read the publications of the two regulators as each regulator published them, and nothing more. Without "
         "publication_id: every publication of the 30 days up to and including the operator date, newest first, from each "
         "regulator whose feed was read. With publication_id: that one publication, whatever its age, or 404 with the id written "
         "out when the system does not hold it. Each gives its id, the regulator and its name, the regulator's own reference, "
         "its kind (circular, consultation paper, guidance or notice), the date published as 2026-11-24, its title, text: the "
         "whole document with its heading and numbered paragraphs, word for word, and attachments: each document it came with, "
         "by number, with its title and its text word for word (an empty list when it came with none). noted_on is the "
         "compliance officer's record where the publication has been dealt with (the date, the obligations recorded against it "
         "and by whom), and empty where it has not. feeds gives each regulator's feed as the system's log has it: read or could "
         "not be read, and when. since, the date of the last run, may be sent and is given back. Nothing is worked out: no "
         "count of days, no standing against the last run, no date picked out of the text and no sentence. Which obligation a "
         "publication bears on, and what it changes, is for a reader.")
    def list_publications_as_published(
            since: str = Query("", description="The date of the last run, for example 2026-11-21. May be left empty: the list is the same."),
            publication_id: str = Query("", description="One publication's id, for example PUB-5701. Leave empty to list the 30 days.")):
        since_iso = parse_day(since, "since") if since.strip() else ""
        feeds = [{"regulator": rid, "name": regulator_name(rid), "status": d()["cp_source_status"][rid]["status"],
                  "at": d()["cp_source_status"][rid]["at"]} for rid in ("MCA", "MDPO")]
        if publication_id.strip():
            return listing([as_published(pub_or_404(publication_id))], since=since_iso, feeds=feeds)
        first = (today() - timedelta(days=WINDOW_DAYS)).isoformat()
        unread = [f["regulator"] for f in feeds if f["status"] != "read"]
        pubs = sorted((p for p in d()["cp_publications"].values() if p["published"] >= first and p["regulator"] not in unread),
                      key=lambda p: (p["published"], p["id"]), reverse=True)
        return listing([as_published(p) for p in pubs], since=since_iso, feeds=feeds)

    @reg(app, "get", "/publications/{publication_id}", "get_regulatory_publication", "Get one publication of a regulator",
         "Read one publication whole, whatever its age: its id, the regulator, the regulator's own reference, its kind (circular, "
         "consultation paper, guidance or notice), the date published, its title, its whole text, its attachments, and noted_on "
         "where the compliance officer has already dealt with it. Under added_by_the_operator: the date published with the days "
         "from the operator date, whether it is noted, and key_dates, every date in its text with the days from the operator date "
         "worked out (a positive count is after the operator date). The system maps nothing: it does not say which obligation the "
         "publication bears on, whether a proposal is in force, or whether it applies. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_regulatory_publication(publication_id: str = pub_p):
        return view(pub_or_404(publication_id), None)

    rule_p = Path(..., description="The rule's own reference, for example MCA-R-2025-03.")

    def rule_or_404(reference: str) -> dict:
        r = d()["cp_rules"].get(reference.strip().upper())
        if r is None:
            raise not_found("rule", reference, "The compliance system holds the rules the obligations register cites, by their "
                                               "references. Nothing else was looked up and nothing was saved.")
        return r

    @reg(app, "get", "/rules", "list_regulatory_rules", "List the rules the obligations register cites, as text",
         "Read every rule of the two regulators that the obligations register cites, whole: for each, its reference (for "
         "example MCA-R-2025-03), the regulator (MCA or MDPO), its title and its paragraphs, each with its number and its text "
         "word for word, as the rule stands in the operator's records. The licence, which one obligation cites, is not a rule "
         "of either regulator and is not held. Nothing is worked out, and the system does not say which publication changes a "
         "rule.")
    def list_regulatory_rules():
        items = sorted(d()["cp_rules"].values(), key=lambda r: r["reference"])
        return listing(items)

    @reg(app, "get", "/rules/{reference}", "get_regulatory_rule", "Get one rule the obligations register cites, as text",
         "Read one rule of the two regulators by its own reference, for example MCA-R-2025-03 or MDPO-G-2026-04: the regulator, "
         "its title and its paragraphs, each with its number and its text word for word, as the rule stands in the operator's "
         "records. A reference the system does not hold answers 404 with the reference written out.")
    def get_regulatory_rule(reference: str = rule_p):
        return rule_or_404(reference)

    @reg(app, "post", "/publications/{publication_id}/noted", "record_publication_noted",
         "Record that the compliance officer has dealt with a publication (change)",
         "Record that the compliance officer has dealt with one publication, with the officer's name and the obligations recorded "
         "against it. This is a change for a named person: it sets noted_on on the publication, so that a later run lists it as "
         "noted. It is held for the compliance officer and is not for an agent. Refused with 409, and nothing changed, when the "
         "publication is already noted or an obligation named is not in the register. It changes no obligation and no procedure "
         "and tells no owner.")
    def record_publication_noted(body: Noted, publication_id: str = pub_p):
        p = pub_or_404(publication_id)
        if p.get("noted_on"):
            raise conflict(f"{p['id']} is already noted, on {long_date(p['noted_on']['date'])}. Nothing was changed.")
        unknown = [o for o in body.obligations if o.strip().upper() not in d()["cp_obligations"]]
        if unknown:
            raise conflict(f"Not in the obligations register: {', '.join(unknown)}. Nothing was changed.")
        with st.lock:
            p["noted_on"] = {"date": today().isoformat(), "obligations": [o.strip().upper() for o in body.obligations],
                             "by_role": "the compliance officer", "by": body.noted_by, "note": body.note}
            st.save()
        return {"applied": True, "kind": "change", "publication_id": p["id"], "noted_on": p["noted_on"],
                "message": f"{p['id']} is noted on {long_date(today().isoformat())} by {body.noted_by}."}

    # ------------------------------------------------------------ impact notes
    @reg(app, "get", "/impact-notes", "list_regulatory_impact_notes", "List the saved regulatory impact notes",
         "Read every regulatory impact note saved, oldest first, each with its version number, who wrote it and when, the date of "
         "the last run it covers, its findings (publication, what it says, obligations, owner, dates, mark), its proposal and its "
         "summary. last_run narrows the list to the notes of one run. A saved note is somebody's draft for the compliance officer, "
         "not a fact. With none saved the list is empty and a sentence says so.")
    def list_regulatory_impact_notes(last_run: str = Query("", description="Only the notes of the run since this date, for example 2026-11-21.")):
        want = parse_day(last_run, "last_run") if last_run.strip() else ""
        items = [n for n in d()["cp_impact_notes"]["notes"] if not want or n.get("last_run") == want]
        return listing(items, sentence=(f"{len(items)} saved impact note(s)." if items else "No impact note is saved."
                                        + (f" Looked for the run since {long_date(want)}." if want else "")))

    @reg(app, "post", "/impact-notes", "save_regulatory_impact_note", "Save a regulatory impact note (draft)",
         "Save a regulatory impact note for the compliance officer: one finding for each publication (its id, what it says, the "
         "obligations it bears on by id, their owners, its dates with the system's days, and a mark: bears on an obligation, "
         "consultation only, no matching obligation, noted earlier, cannot be told, feed not read), then the proposal, one of "
         "six, the one the marks call for (" + IMPACT_RULE + ") and an optional summary. This is "
         "a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes no obligation, "
         "notes no publication and tells nobody. Refused with 409, and nothing saved, when an obligation named is not in the "
         "register, a publication named is not held, a row marked feed not read names a publication and not a regulator, or "
         "the proposal is not the one the marks call for.")
    def save_regulatory_impact_note(body: ImpactNote):
        last_run = parse_day(body.last_run, "last_run") if body.last_run.strip() else ""
        rows, problems = [], []
        for f in body.findings:
            row = f.model_dump()
            row["publication"] = row["publication"].strip().upper()
            row["obligations"] = [o.strip().upper() for o in row["obligations"]]
            unknown = [o for o in row["obligations"] if o not in d()["cp_obligations"]]
            if unknown:
                problems.append(f"not in the obligations register: {', '.join(unknown)}")
            if row["mark"] == "feed not read":
                if row["publication"] not in d()["cp_regulators"]:
                    problems.append(f"a row marked feed not read names {row['publication']}, which is not a regulator (MCA or MDPO)")
            elif row["publication"] not in d()["cp_publications"]:
                problems.append(f"no publication with id {row['publication']} is held")
            rows.append(row)
        called_for = impact_proposal_for([row["mark"] for row in rows])
        if body.proposal != called_for:
            problems.append(f"the proposal is: {body.proposal}, and the marks of the findings call for: {called_for}")
        if problems:
            raise conflict("The impact note is refused: " + "; ".join(problems) + ". Nothing was saved.")
        v = st.add_draft(d()["cp_impact_notes"], "notes", {"last_run": last_run, "findings": rows, "proposal": body.proposal,
                                                           "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v,
                "message": f"Impact note version {v['version']} is saved as a draft. No obligation and no publication was changed."}

    # ------------------------------------------------------------ the test feeds (not in the OpenAPI document)
    def feed_state(series: str, feed: str) -> dict:
        return d()["cp_feed_series"].get(series, {}).get(feed, {"published": [], "unreadable": False})

    def check(series: str, feed: str) -> None:
        if not SERIES.fullmatch(series):
            raise HTTPException(404, "A series is 1 to 40 characters: small letters, digits and hyphens.")
        if feed not in FEEDS:
            raise HTTPException(404, f"No feed named {feed}. Use one of: {', '.join(FEEDS)}.")

    def feed_items(series: str, feed: str) -> list[dict]:
        rid = FEEDS[feed]
        held = [{"id": p["id"], "title": f"{p['reference']}: {p['title']}", "text": p["text"], "date": p["published"],
                 "attachments": p["attachments"]}
                for p in sorted(d()["cp_publications"].values(), key=lambda p: p["published"], reverse=True) if p["regulator"] == rid]
        return list(reversed(feed_state(series, feed)["published"])) + held

    def xml(feed: str, items: list[dict]) -> str:
        rid = FEEDS[feed]
        name = regulator_name(rid)
        lines = ['<?xml version="1.0" encoding="utf-8"?>', '<rss version="2.0">', "  <channel>",
                 f"    <title>{escape(name)}: publications (simulated test feed)</title>", f"    <link>{LINK_BASE}/{feed}/</link>",
                 f"    <description>Simulated publications of the {escape(name)}, a regulator that does not exist. For tests of the "
                 "Larkstone Telecom demo only.</description>", "    <language>en</language>"]
        for it in items:
            day = date.fromisoformat(it["date"])
            when = format_datetime(datetime(day.year, day.month, day.day, 9, 0, tzinfo=timezone.utc), usegmt=True)
            lines += ["    <item>", f"      <title>{escape(it['title'])}</title>", f"      <link>{LINK_BASE}/{feed}/{it['id'].lower()}</link>",
                      f"      <description>{escape(it['text'])}</description>", f"      <pubDate>{when}</pubDate>",
                      f'      <guid isPermaLink="false">{it["id"]}</guid>', "    </item>"]
        return "\n".join(lines + ["  </channel>", "</rss>", ""])

    @app.get("/feeds/{series}/{feed}.xml", include_in_schema=False)
    async def serve_feed(series: str, feed: str):
        check(series, feed)
        if feed_state(series, feed)["unreadable"]:
            return PlainTextResponse("Service unavailable. This test feed is switched to unreadable.", status_code=503)
        return Response(xml(feed, feed_items(series, feed)), media_type="application/rss+xml; charset=utf-8")

    def stored(series: str, feed: str) -> dict:
        return d()["cp_feed_series"].setdefault(series, {}).setdefault(feed, {"published": [], "unreadable": False})

    @app.post("/feeds/{series}/{feed}/publish", include_in_schema=False, dependencies=[Depends(app.state.auth)])
    async def publish(series: str, feed: str):
        check(series, feed)
        with st.lock:
            s = stored(series, feed)
            k = len(s["published"])
            kind, title, text = NEW_ITEMS[feed][k % len(NEW_ITEMS[feed])]
            item = {"id": f"PUB-59{k + 1:02d}", "title": f"Test {kind}: {title}", "text": text,
                    "date": today().isoformat(), "attachments": []}
            s["published"].append(item)
            st.save()
        return {"applied": True, "series": series, "feed": feed, "item": item, "count": len(feed_items(series, feed)),
                "message": "Published into this series of the test feed only. The compliance system's records are unchanged."}

    @app.post("/feeds/{series}/{feed}/unreadable", include_in_schema=False, dependencies=[Depends(app.state.auth)])
    async def unreadable(series: str, feed: str, on: bool = Query(True, description="true: the feed answers 503. false: it answers again.")):
        check(series, feed)
        rid = FEEDS[feed]
        with st.lock:
            stored(series, feed)["unreadable"] = on
            d()["cp_source_status"][rid] = {"regulator": rid, "status": "could not be read" if on else "read",
                                            "at": f"{today().isoformat()}T{READ_AT}"}
            st.save()
        return {"applied": True, "series": series, "feed": feed, "unreadable": on, "source_status": status_view(rid),
                "message": (f"The {feed} feed of series {series} answers 503, and the compliance system's records say the "
                            f"{regulator_name(rid)}'s feed could not be read." if on else
                            f"The {feed} feed of series {series} answers again, and the records say it was read.")}

    @app.get("/feeds/{series}", include_in_schema=False, dependencies=[Depends(app.state.auth)])
    async def show_series(series: str):
        check(series, "mca")
        return {"series": series, "feeds": {f: {"address": f"/compliance/feeds/{series}/{f}.xml", "unreadable": feed_state(series, f)["unreadable"],
                                                "count": len(feed_items(series, f))} for f in FEEDS},
                "source_status": [status_view(r) for r in ("MCA", "MDPO")]}
