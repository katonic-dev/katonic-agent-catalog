"""Service desk, the publishing part: the changes that publish a help page, open a problem record and send a major incident
update. The rules of who decides them, IT-AU-15 to IT-AU-17, are read with the others of the system, by
get_servicedesk_authority_rules in servicedesk_decisions.py. The helper of every change is decisions.py.

Each change rests on a saved draft of the agent that prepares the decision, and the draft is measured again by the
agent's own read when it is used. Where a model picked words, the words the draft quotes are looked up in the note or log
entry they name, and those words are what is published or sent.
"""

import json
import unicodedata
from datetime import datetime, timedelta
from typing import Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_register import named
from ..seed_servicedesk_majorupdates import UPDATE_MINUTES
from .decisions import (CLOSING, Minute, Note, Reason, StaffBody, Text, Version, decide, draft_agrees, measured, must_hold,
                        once, person_or_404, quotes_hold, record_or_404, refused_when, saved_draft, starts_with)
from .servicedesk_decisions import as_held
from .servicedesk_picks import not_shown
from .servicedesk_postchange import tickets
from .shared import is_blank, join, plural

LONGEST_TITLE = 120
NOT_PUBLISHED, NOT_OPENED, NOT_SENT = "Nothing was published.", "Nothing was changed.", "Nothing was sent."
# The part each rule is for, as the read of the agent names it, and the words that open it on the page or in the update.
PAGE_PARTS = {"IT-KA-1": ("symptom", "What you see"), "IT-KA-2": ("cause", "Why it happens"),
              "IT-KA-3": ("steps", "What to do"), "IT-KA-4": ("check", "How to tell it worked")}
UPDATE_PARTS = {"IT-MU-1": ("status", "Where things stand"), "IT-MU-2": ("impact", "Who is affected"),
                "IT-MU-3": ("step", "What is done next"), "IT-MU-4": ("workaround", "What you can do meanwhile")}


class PublishBody(StaffBody):
    draft_version: Version
    title: Text = Field(..., max_length=LONGEST_TITLE, description=(
        f"The title of the page, at most {LONGEST_TITLE} characters. No other help page has it."))
    note: Note = ""


class ProblemBody(StaffBody):
    draft_version: Version
    decision: Literal["open", "add", "none"] = Field(..., description=(
        "open: open a problem record with the incidents. add: add the incidents to the problem record that is open on the "
        "configuration item. none: no problem record is opened."))
    title: Note = Field("", max_length=LONGEST_TITLE, description=(
        f"The title of the problem record, at most {LONGEST_TITLE} characters. Needed to open, and left out otherwise."))
    reason: Reason = Field("", description=(
        "Why, in at least 10 characters. Needed for none where a rule calls for a problem record, and "
        "for every decision where the problem rules are silent."))
    note: Note = ""

    @model_validator(mode="after")
    def _title_to_open(self):
        if self.decision == "open" and not self.title:
            raise ValueError(f"title: to open a problem record needs a title. {CLOSING}")
        if self.decision != "open" and self.title:
            raise ValueError(f"title: only a problem record that is opened is given a title. {CLOSING}")
        return self


class SendBody(StaffBody):
    draft_version: Version
    sent_at: Minute = Field(..., description="When the update goes out, on the company date, for example 2027-02-28T09:30.")
    note: Note = ""


def one_line(text: str) -> str:
    return " ".join(text.split())


def as_read(title: str) -> str:
    """A title as a reader compares it: without case, runs of spaces and characters that show nothing."""
    text = unicodedata.normalize("NFKC", title).casefold()
    return one_line("".join(" " if c.isspace() else "" if is_blank(c) else c for c in text))


def sentence_of(quote: str) -> str:
    words = quote.strip(" .")
    return words[:1].upper() + words[1:] + ("" if words[-1:] in "?!" else ".")


def install(app, ctx: Ctx):
    st = ctx.store

    def held_ids() -> set:
        return {i for held in st.data.values() if isinstance(held, dict) for i in held}

    def parts_of_draft(draft: dict, parts: dict, entries: dict, read: str, ident: str, closing: str) -> tuple[dict, dict]:
        """The words of each part a draft gives, by rule, and the measures of the read on them by rule. 409 where the
        draft is not to be used: words that are not in the entry they name, a part marked as not settled, or a mark that
        is not the present standing."""
        quoted = quotes_hold(draft, entries, closing, not_shown)
        picks, words = [], {}
        for rule, (item, _) in parts.items():
            for row in draft["rows"]:
                if not starts_with(row["item"], rule):
                    continue
                if row["mark"] in ("check the words", "not a choice"):
                    raise conflict(f"Version {draft['version']} marks {rule} {row['mark']}, so that part is not settled. "
                                   f"{closing}")
                if row["mark"] == "proposed":
                    found = quoted[row["item"]]
                    words[rule] = {"entry": found["note"], "quote": one_line(found["quote"])}
                    picks.append({"item": item, "choice": found["note"], "quote": words[rule]["quote"]})
                elif row["mark"] == "none fits":
                    picks.append({"item": item, "choice": "none", "quote": ""})
        measures = measured(app, read, ident, answer=json.dumps({"picks": picks}))["added_by_the_company"]["measures"]
        draft_agrees(draft, measures, closing)
        return words, {m["item"]: m for m in measures}

    def text_of(words: dict, parts: dict) -> str:
        return " ".join(f"{label}: {sentence_of(words[rule]['quote'])}" for rule, (_, label) in parts.items() if rule in words)

    # ------------------------------------------------------------------ a help page

    @reg(app, "post", "/article-candidates/{article_candidate_id}/publish", "publish_help_page",
         "Publish a drafted article as a how-to page (change)",
         "Publish the saved knowledge article of an article candidate as a new how-to page, in the name of the knowledge "
         "manager (IT-AU-15). The page takes the next free id from HOW-9 and the title given, and its text is the words the "
         "draft quotes from the work notes: what you see, why it happens, what to do and how to tell it worked. The cause may "
         "be missing, for IT-KA-2 asks for it only where the work notes say it. The candidate is marked published and keeps "
         "the decision. From then on search_it_help, get_it_help_page and the list of pages in get_reply_question hold the "
         "page. The work notes and the other pages are unchanged. The answer gives the decision, the candidate as held "
         "(article_candidate), the page and a message. "
         + refused_when("article candidate", NOT_PUBLISHED,
                        "the candidate is published already", "the person is not the knowledge manager",
                        "the draft version is not saved",
                        "the draft quotes words that are not in the work note it names, marks a part as not settled, or "
                        "does not agree with the records",
                        "a page on the topic exists (IT-KA-5)",
                        "the work notes do not give the symptom, the steps or the check (IT-KA-1, IT-KA-3, IT-KA-4)",
                        "another help page has the title"))
    def publish_help_page(body: PublishBody, article_candidate_id: str = Path(
            ..., description="The article candidate's id, for example KBD-4706.")):
        end = NOT_PUBLISHED
        with st.lock:
            d = st.data
            r = record_or_404(d["sd_article_candidates"], "article candidate", article_candidate_id, end)
            person_or_404(d, body.decided_by, end)
            once(d, r, end)
            role = must_hold(d, "IT-AU-15", r, body.decided_by, end)
            draft = saved_draft(r, "article_drafts", body.draft_version, "knowledge article", end)
            words, rules = parts_of_draft(draft, PAGE_PARTS, {n["note"]: n["text"] for n in r["work_notes"]},
                                          "get_article_review", r["id"], end)
            if rules["IT-KA-5"]["standing"] == "page exists":
                raise conflict(f"By IT-KA-5 a new page is written only where no page is on the topic. "
                               f"{rules['IT-KA-5']['sentence']} {end}")
            for rule in ("IT-KA-1", "IT-KA-3", "IT-KA-4"):
                if rule not in words:
                    raise conflict(f"By {rule} a how-to page gives this part from the work notes. {rules[rule]['sentence']} {end}")
            title = one_line(body.title)
            same = next((p for name in ("sd_it_policy", "sd_howto") for p in d[name].values()
                         if as_read(p["title"]) == as_read(title)), None)
            if same:
                raise conflict(f"{same['id']} already has the title {same['title']}, and two help pages do not share one. {end}")
            pid = st.next_free("how-to page", 9, held_ids(), lambda n: f"HOW-{n}")
            page = {"id": pid, "kind": "how-to page", "title": title, "text": text_of(words, PAGE_PARTS),
                    "article_candidate_id": r["id"]}
            d["sd_howto"][pid] = page
            r["status"], r["published_page_id"] = "published", pid
            made = decide(st, r, decision="publish", decided_by=body.decided_by, held_as=role, rule_ids=["IT-AU-15"],
                          draft_version=body.draft_version, note=body.note)
            held = as_held(r)
        left = "" if "IT-KA-2" in words else " It gives no cause, for the draft found none in the work notes."
        return {"applied": True, "kind": "change", "article_candidate_id": r["id"], "decision": made,
                "article_candidate": held, "page": page,
                "message": f"{pid}, {title}, is published from version {body.draft_version} of the article of {r['id']} by "
                           f"{named(d, body.decided_by)}.{left} The work notes and the other help pages are unchanged. "
                           f"search_it_help and get_it_help_page show the page."}

    # ------------------------------------------------------------------ a problem record

    @reg(app, "post", "/problem-candidates/{problem_candidate_id}/problem-record", "open_problem_record",
         "Open a problem record, or add incidents to the open one (change)",
         "Decide on a problem candidate in the name of the problem manager, on a saved problem record proposal. Where a problem "
         "rule is silent on the candidate, the IT manager decides in the problem manager's place, with a reason (IT-AU-16). "
         "open opens a problem record on the configuration item, with the next free id from PBR-4383, the title given, every "
         "incident of the candidate and each change IT-PB-4 names. add puts the incidents that are not on it yet on the "
         "problem record that is open on the item. none records that no problem record is opened. An incident that goes on a "
         "record holds the record's id in problem_id; a request and a duplicate stay off it. The candidate keeps the decision, "
         "and get_problem_candidate_review then shows the open record and what it holds. No ticket is reopened or closed. "
         "The answer gives the decision, the candidate as held (problem_candidate), the problem record, or none where none is "
         "opened, and a message. To open without a title, or to give a title with add or none, is refused with 422. "
         + refused_when("problem candidate", NOT_OPENED,
                        "a decision is already recorded on the candidate", "the person is not the problem manager or, where "
                        "the problem rules are silent, the IT manager",
                        "the draft version is not saved", "the draft does not agree with the records",
                        "the problem rules are silent and no reason is given",
                        "to open, a problem record is open on the item (IT-PB-3), or none is silent and none calls for one",
                        "to add, no problem record is open on the item or it holds every incident already",
                        "for none, a rule calls for a problem record or for adding to one and no reason is given"))
    def open_problem_record(body: ProblemBody, problem_candidate_id: str = Path(
            ..., description="The problem candidate's id, for example PBC-4407.")):
        end = NOT_OPENED
        with st.lock:
            d = st.data
            c = record_or_404(d["sd_problem_candidates"], "problem candidate", problem_candidate_id, end)
            person_or_404(d, body.decided_by, end)
            once(d, c, end)
            measures = measured(app, "get_problem_candidate_review", c["id"])["added_by_the_company"]["measures"]
            silent = next((f"{m['item']} is silent on {c['id']}: {m['sentence']} " for m in measures
                           if m["standing"] == "rules silent"), "")
            role = must_hold(d, "IT-AU-16", c, body.decided_by, silent + end, ("IT manager",) if silent else None)
            draft = saved_draft(c, "problem_proposal_drafts", body.draft_version, "problem record proposal", end)
            draft_agrees(draft, measures, end)
            rules = {m["item"]: m for m in measures}
            if silent and not body.reason:
                raise conflict(f"Where the problem rules are silent a decision takes a reason (IT-AU-16). {silent}{end}")
            calls = [rules[i] for i in ("IT-PB-1", "IT-PB-2") if rules[i]["standing"] == "calls for a record"]
            on_item = rules["IT-PB-3"]
            open_id = on_item["facts"].get("problem_id")
            to_add = on_item["standing"] == "add to the open record"
            held = tickets(d)
            incidents = sorted(i for i in c["ticket_ids"] if i in held and held[i].get("kind") == "incident"
                               and not held[i].get("duplicate_of"))
            changes = rules["IT-PB-4"]["facts"].get("changes", [])
            if body.decision == "open":
                if open_id:
                    raise conflict(f"By IT-PB-3 no second problem record is opened on an item. {on_item['sentence']} "
                                   + (f"Add the incidents to {open_id}. " if to_add else "") + end)
                if not calls and not silent:
                    raise conflict(f"No rule calls for a problem record. IT-PB-1: {rules['IT-PB-1']['sentence']} "
                                   f"IT-PB-2: {rules['IT-PB-2']['sentence']} {end}")
                title = one_line(body.title)
                pid = st.next_free("problem record", 4383, held_ids(), lambda n: f"PBR-{n}")
                record = {"id": pid, "title": title, "configuration_item_id": c["configuration_item_id"],
                          "opened_at": st.settings.company_today.isoformat(), "opened_by": body.decided_by,
                          "status": "open, root cause being looked for", "closed_at": None, "incident_ids": [],
                          "root_cause": None}
                d["sd_problems"][pid] = record
                c["status"] = f"problem record {pid} opened"
                done = f"{pid}, {title}, is opened"
            elif body.decision == "add":
                if not to_add:
                    raise conflict(f"There is nothing to add to. IT-PB-3: {on_item['sentence']} {end}")
                record = d["sd_problems"][open_id]
                c["status"] = f"incidents added to problem record {open_id}"
                done = f"{open_id}, {record['title']}, is added to"
            else:
                asked_for = calls + ([on_item] if to_add else [])
                if asked_for and not body.reason:
                    raise conflict(f"{asked_for[0]['item']} asks for a problem record: {asked_for[0]['sentence']} To decide on "
                                   f"none needs a reason. {end}")
                record = None
                c["status"] = "no problem record opened"
            if record is not None:
                put_on = [i for i in incidents if i not in record["incident_ids"]]
                record["incident_ids"] = sorted([*record["incident_ids"], *put_on])
                if changes or body.decision == "open":
                    record["change_ids"] = sorted({*record.get("change_ids", []), *changes})
                for i in put_on:
                    held[i]["problem_id"] = record["id"]
            made = decide(st, c, decision=body.decision, decided_by=body.decided_by, held_as=role, rule_ids=["IT-AU-16"],
                          draft_version=body.draft_version, reason=body.reason, note=body.note)
            candidate = as_held(c)
        who = named(d, body.decided_by)
        if record is None:
            message = (f"No problem record is opened on {c['id']}, by {who}. The tickets and the problem records are unchanged. "
                       "get_problem_candidate_review shows the decision.")
        else:
            message = (f"{done} by {who}, with {join(put_on)}"
                       + (f", and names {join(changes)}" if changes else "")
                       + f". No ticket is reopened or closed. get_problem_candidate_review shows what {record['id']} holds.")
        return {"applied": True, "kind": "change", "problem_candidate_id": c["id"], "decision": made,
                "problem_candidate": candidate, "problem_record": record, "message": message}

    # ------------------------------------------------------------------ an update on a major incident

    @reg(app, "post", "/major-incidents/{major_incident_id}/updates/send", "send_major_incident_update",
         "Send a saved major incident update to the people affected (change)",
         "Record a saved update of an open major incident as sent, in the name of the major incident manager who runs the "
         "incident (IT-AU-17). The text is the words the draft quotes from the log of the incident call: where things stand, "
         "who is affected, what is done next and what people can do meanwhile, without a part the draft finds in no log "
         "entry. The incident then holds the update under updates_sent, last_update_at is the time it was sent, and "
         "update_asked_at is the time the next one is due, one hour later (ITP-16); the draft holds sent_at. An update sent "
         "more than an hour after the last one is still sent, and the message says how late it is. The answer gives the "
         "decision, the incident as held (major_incident), when the next update is due and a message. No real message goes to "
         "anyone, the log is unchanged and the incident stays open. get_major_incident_update_question shows it. "
         + refused_when("major incident", NOT_SENT,
                        "the incident is not open", "that version was sent before",
                        "the person is not the major incident manager of this incident", "the draft version is not saved",
                        "the draft quotes words that are not in the log entry it names, marks a part as not settled, or "
                        "does not agree with the records",
                        "the draft gives no words of the log at all",
                        "sent_at is before the last update, before a log entry the update quotes, or after the company date"))
    def send_major_incident_update(body: SendBody, major_incident_id: str = Path(
            ..., description="The major incident's id, for example MJI-4806.")):
        end = NOT_SENT
        with st.lock:
            d = st.data
            r = record_or_404(d["sd_major_incidents"], "major incident", major_incident_id, end)
            person_or_404(d, body.decided_by, end)
            if r["status"] != "open":
                raise conflict(f"{r['id']} is {r['status']}, and an update is sent only while the incident is open. {end}")
            item = f"version {body.draft_version}"
            once(d, r, end, field="updates_sent", item=item)
            role = must_hold(d, "IT-AU-17", r, body.decided_by, end)
            draft = saved_draft(r, "update_drafts", body.draft_version, "major incident update", end)
            words, _ = parts_of_draft(draft, UPDATE_PARTS, {e["entry"]: e["text"] for e in r["call_log"]},
                                      "get_major_incident_update_review", r["id"], end)
            if not words:
                raise conflict(f"Version {body.draft_version} gives no words of the log, so there is nothing to send. {end}")
            last, today = r["last_update_at"], st.settings.company_today.isoformat()
            if body.sent_at[:10] > today:
                raise conflict(f"The update cannot be sent on {long_time(body.sent_at)}: the company date is {long_date(today)}. "
                               f"{end}")
            if body.sent_at < last:
                raise conflict(f"The last update on {r['id']} went out on {long_time(last)}, and this one cannot be sent "
                               f"before it, on {long_time(body.sent_at)}. {end}")
            quoted = {w["entry"] for w in words.values()}
            newest = max((e for e in r["call_log"] if e["entry"] in quoted), key=lambda e: e["at"])
            if body.sent_at < newest["at"]:
                raise conflict(f"The update quotes {newest['entry']} of {long_time(newest['at'])}, and cannot be sent before "
                               f"it, on {long_time(body.sent_at)}. {end}")
            after = minutes_between(last, body.sent_at)
            late = max(0, after - UPDATE_MINUTES)
            due = (datetime.fromisoformat(body.sent_at) + timedelta(minutes=UPDATE_MINUTES)).isoformat(timespec="minutes")
            r["last_update_at"], r["update_asked_at"], draft["sent_at"] = body.sent_at, due, body.sent_at
            made = decide(st, r, decision="send", decided_by=body.decided_by, held_as=role, rule_ids=["IT-AU-17"],
                          draft_version=body.draft_version, note=body.note, field="updates_sent", item=item,
                          sent_at=body.sent_at, minutes_after_the_last=after, minutes_late=late,
                          text=text_of(words, UPDATE_PARTS))
            held = as_held(r)
        timing = f"{plural(late, 'minute')} late" if late else "within the hour"
        return {"applied": True, "kind": "change", "major_incident_id": r["id"], "decision": made,
                "major_incident": held, "next_update_due_at": due,
                "message": f"Version {body.draft_version} of the update on {r['id']} is recorded as sent on "
                           f"{long_time(body.sent_at)} by {named(d, body.decided_by)}, {plural(after, 'minute')} after the last "
                           f"one, {timing}. The next is due by {long_time(due)}. No real message was sent to anyone, and the "
                           "incident is still open. get_major_incident_update_question shows the time of the last update."}
