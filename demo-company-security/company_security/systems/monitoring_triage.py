"""Security monitoring, the triage part: the triage rules SE-AT-1 to SE-AT-7, the hosts with their context and the closed
cases with their disposition.

Two reads serve Security Alert Triage Preparation. The question gives a new alert's words and the words of the events on
the same host or account within 60 minutes, with the two closed lists a model picks from: the activity, and whether the
words name a known task. The review takes the model's answer, one pick for each list with the words it rests on, and
measures each pick: on the list or not, and its words in the alert or its events or not. It gives the host's context, the
related events and the similar closed cases, and works out a proposed verdict and a proposed severity by rules SE-AT-6
and SE-AT-7. Nothing here closes, reclassifies or assigns an alert.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time, minutes_between
from ..seed_monitoring_triage import NEAR_MINUTES, SIMILAR_DAYS
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not a choice", "check the words", "none fits", "not worked out", "true positive", "benign", "proposed",
         "evidence", "nothing found")
PROPOSALS = (
    "for the security analyst, a pick is missing or not on its list: triage the alert by hand",
    "for the security analyst, check the words a pick rests on, then confirm or change the verdict",
    "for the security analyst, no choice fits a part: triage that part by hand",
    "for the security analyst, the records do not settle a verdict: decide it by hand",
    "for the security analyst, confirm the alert as a true positive and open a case at the proposed severity",
    "for the security analyst, confirm the alert as benign and close it with the cited records")
DRAFTS = {"triage_drafts": "alert_triage_notes"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("activity", "known task")
RULE_OF = {"activity": "SE-AT-1", "known task": "SE-AT-2"}
TITLE_OF = {"activity": "Activity", "known task": "Known task"}
ACTIVITY = {
    "a script or program started by a document or a mail": "A file opened from a mail, or an office document, started "
                                                           "a script or a program.",
    "a program run from a temporary folder": "A program or a script ran from a temporary folder, or a task was made to "
                                             "run one.",
    "a sign-in from a new place or device": "An account signed in from a country, an address or a device not seen for "
                                            "it before.",
    "data copied, read or archived in bulk": "Many files were copied, read or put in an archive in a short time.",
    "an admin or support tool used on a task": "An administration or remote support tool was used, on a host it "
                                               "serves.",
    "a scan or test by the company's own team": "A scanner or a test run by the company's own team reached the hosts.",
}
KNOWN = {
    "a known task named": "The words name a scheduled job, a ticket, a change, a scan or a trip on record.",
    "no known task named": "The words name no scheduled job, ticket, change, scan or trip.",
}
RISKY = ("a script or program started by a document or a mail", "a program run from a temporary folder",
         "a sign-in from a new place or device", "data copied, read or archived in bulk")


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def account_kind(account) -> str:
    if not account:
        return "no account"
    if account.startswith("svc-"):
        return "service account"
    if account.startswith("adm."):
        return "administrator account"
    return "person's account"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def alert_or_404(ident: str) -> dict:
        aid = ident.strip().upper()
        r = d().get("mo_alerts", {}).get(aid)
        if r is None:
            raise not_found("alert", aid, "Security monitoring holds no alert with that id. Nothing else was looked up "
                                          "and nothing was saved.")
        return r

    def who(account) -> str:
        return named(d(), account) if account and account.startswith("EMP-") else (account or "no account")

    def related(a: dict) -> list:
        out = []
        for e in d().get("mo_events", {}).values():
            same = (a["host"] and e["host"] == a["host"]) or (a["account"] and e["account"] == a["account"])
            if same and abs(minutes_between(e["at"], a["raised_at"])) <= NEAR_MINUTES:
                out.append(e)
        return sorted(out, key=lambda e: (e["at"], e["id"]))

    def choices() -> dict:
        return {"activity": [{"choice": c, "means": m} for c, m in ACTIVITY.items()],
                "known task": [{"choice": c, "means": m} for c, m in KNOWN.items()]}

    def question_of(a: dict) -> dict:
        rule = d()["mo_detections"][a["rule_id"]]
        asks = {
            "activity": "What do the alert and its events show? Pick the one choice their words name. Where no choice "
                        "fits, answer none.",
            "known task": "Do the words of the alert or its events name a scheduled job, a ticket, a change, a scan or a "
                          "trip? For a known task named, quote the words that name it; for no known task named, quote "
                          "the words of the activity.",
        }
        lists = choices()
        return {"alert": a["id"], "rule": rule["name"], "alert_words": a["summary"],
                "events": [{"event": e["id"], "kind": e["kind"], "words": e["summary"]} for e in related(a)],
                "items": [{"item": i, "ask": asks[i], "choices": lists[i]} for i in ITEMS]}

    def parsed(answer: str) -> list:
        try:
            value = json.loads(answer)
        except ValueError:
            # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
            # Only literal values are read, so nothing in the answer is run.
            try:
                value = ast.literal_eval(answer)
            except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                value = None
        picks = value.get("picks") if isinstance(value, dict) else None
        if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
            raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing "
                                     "was measured and nothing was saved.")
        return picks

    def pick_measure(a: dict, item: str, picks: list) -> tuple[dict, str | None]:
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", a["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", a["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices()[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for the {item} fits "
                                                     "the alert.", a["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", a["id"], picked=raw[:60]), None
        c = listed[_text(raw)]["choice"]
        events = related(a)
        whole = _text(" ".join([a["summary"]] + [e["summary"] for e in events]))
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the alert"
            return measure(rule, title, "check the words", f"The answer picks {c}, {said}, and the alert and its events "
                                                           "do not hold those words.", a["id"], picked=c), None
        where = a["id"] if _text(quote) in _text(a["summary"]) else \
            next((e["id"] for e in events if _text(quote) in _text(e["summary"])), a["id"])
        return measure(rule, title, "proposed", f'{c[0].upper()}{c[1:]}, from the words "{quote}" in {where}.', where,
                       picked=c, quote=quote), c

    def context_measure(a: dict) -> tuple[dict, bool]:
        h = next((x for x in d().get("mo_hosts", {}).values() if x["host"] == a["host"]), None)
        kind = account_kind(a["account"])
        acc = f"the account is {who(a['account'])}, a {kind}" if a["account"] else "the alert names no account"
        if h:
            host = f"{h['host']} is the {h['role']}, rated {h['criticality']}, owned by {named(d(), h['owner_id'])}"
            critical = h["criticality"] == "critical"
        else:
            host = f"{a['host']} is not in the host inventory" if a["host"] else "the alert names no host"
            critical = False
        why = join(x for x, on in ((f"{a['host']} is rated critical", critical),
                                   (f"the account is a {kind}", kind in ("service account", "administrator account")))
                   if on)
        return measure("SE-AT-3", "Host and account", "evidence", f"{host}; {acc}.", a["host"] or a["id"],
                       criticality=h["criticality"] if h else "", account_kind=kind), why

    def events_measure(a: dict) -> dict:
        events = related(a)
        if not events:
            return measure("SE-AT-4", "Related events", "nothing found",
                           f"No event on the same host or account within {NEAR_MINUTES} minutes of the alert.", a["id"])
        parts = []
        for e in events:
            gap = minutes_between(e["at"], a["raised_at"])
            when = (f"{plural(abs(gap), 'minute')} before" if gap > 0 else f"{plural(abs(gap), 'minute')} after"
                    if gap < 0 else "the same minute")
            edge = f", exactly the {NEAR_MINUTES} minutes that count" if abs(gap) == NEAR_MINUTES else ""
            parts.append(f"{e['id']}, {when}{edge}: {e['summary']}")
        return measure("SE-AT-4", "Related events", "evidence",
                       f"{plural(len(events), 'event')} on the same host or account within {NEAR_MINUTES} minutes: "
                       + " ".join(parts), join(e["id"] for e in events), events=len(events))

    def similar(a: dict, outside: bool = False) -> list:
        out = []
        for c in d().get("mo_closed_cases", {}).values():
            same = (a["host"] and c["host"] == a["host"]) or (a["account"] and c["account"] == a["account"])
            if c["rule_id"] == a["rule_id"] and same:
                age = days_between(c["closed_on"], a["raised_at"][:10])
                if (0 <= age <= SIMILAR_DAYS) != outside:
                    out.append((c, age))
        return sorted(out, key=lambda x: x[0]["id"])

    def cases_measure(a: dict) -> tuple[dict, list]:
        found = similar(a)
        if not found:
            older = "".join(f" {c['id']} was closed as {c['disposition']} {plural(age, 'day')} before, outside the "
                            f"{SIMILAR_DAYS} days." for c, age in similar(a, outside=True))
            return measure("SE-AT-5", "Similar cases", "nothing found",
                           f"No closed case of {a['rule_id']} on the same host or account in the {SIMILAR_DAYS} days "
                           f"before the alert.{older}", a["id"]), []
        parts = []
        for c, age in found:
            edge = f", exactly the {SIMILAR_DAYS} days that count" if age == SIMILAR_DAYS else ""
            parts.append(f"{c['id']}, closed as {c['disposition']} {plural(age, 'day')} before{edge}")
        return measure("SE-AT-5", "Similar cases", "evidence",
                       f"{plural(len(found), 'closed case')} of {a['rule_id']} on the same host or account in the "
                       f"{SIMILAR_DAYS} days before: " + "; ".join(parts) + ".",
                       join(c["id"] for c, _ in found), cases=len(found)), [c for c, _ in found]

    def verdict_of(a: dict, activity, known, cases: list) -> dict:
        if activity is None or known is None:
            missing = join(x for x, v in (("the activity", activity), ("the known task", known)) if v is None)
            return measure("SE-AT-6", "Proposed verdict", "not worked out",
                           f"The verdict is not worked out: it follows from {missing}, which is not proposed.", a["id"])
        if known == "no known task named":
            if activity in RISKY:
                return measure("SE-AT-6", "Proposed verdict", "true positive",
                               f"True positive: {activity}, with no known task named in the alert or its events.",
                               a["id"], verdict="true positive")
            return measure("SE-AT-6", "Proposed verdict", "not worked out",
                           f"The verdict is not worked out: {activity}, with no known task named, so the records do not "
                           "settle it.", a["id"])
        tp = [c["id"] for c in cases if c["disposition"] == "true positive"]
        ok = [c["id"] for c in cases if c["disposition"] == "expected activity"]
        if tp:
            return measure("SE-AT-6", "Proposed verdict", "not worked out",
                           f"The verdict is not worked out: a known task is named, and {join(tp)} on the same host or "
                           "account was closed as a true positive, so the records do not settle it.", a["id"])
        if ok:
            return measure("SE-AT-6", "Proposed verdict", "benign",
                           f"Benign: a known task is named, and {join(ok)} closed as expected activity, with none closed "
                           "as a true positive.", join(ok), verdict="benign")
        return measure("SE-AT-6", "Proposed verdict", "not worked out",
                       f"The verdict is not worked out: a known task is named, and no similar case was closed in the "
                       f"{SIMILAR_DAYS} days before, so the records do not settle it.", a["id"])

    def severity_of(a: dict, verdict: dict, weighty: str) -> dict:
        v = verdict["standing"]
        if v == "true positive":
            level = "high" if weighty else "medium"
            why = weighty or "the host is not rated critical and the account is not a service or administrator account"
            return measure("SE-AT-7", "Proposed severity", "proposed", f"{level.capitalize()}: a true positive, and "
                                                                       f"{why}.", a["id"], severity=level)
        if v == "benign":
            return measure("SE-AT-7", "Proposed severity", "proposed", "Low: a benign alert.", a["id"], severity="low")
        return measure("SE-AT-7", "Proposed severity", "not worked out",
                       "The severity is not worked out: it follows from the verdict, which is not worked out.", a["id"])

    def whole(a: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows, taken = [], {}
        for item in ITEMS:
            row, choice = pick_measure(a, item, picks)
            rows.append(row)
            taken[item] = choice
        context, weighty = context_measure(a)
        cases_row, cases = cases_measure(a)
        verdict = verdict_of(a, taken["activity"], taken["known task"], cases)
        rows += [context, events_measure(a), cases_row, verdict, severity_of(a, verdict, weighty)]
        rule = d()["mo_detections"][a["rule_id"]]
        facts = [("rule", f"{rule['id']} {rule['name']}"), ("raised", long_time(a["raised_at"])),
                 ("host", a["host"] or "none"), ("account", who(a["account"])), ("status", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system closes, reclassifies and assigns no alert: the security analyst decides.")}

    @reg(app, "get", "/alerts/triage-rules", "get_alert_triage_rules", "Get the alert triage rules",
         "Read the triage rules SE-AT-1 to SE-AT-7 of the alert queue, each with its id, title and words, with the minutes "
         "within which an event is related and the days within which a closed case is similar. It judges no alert.")
    def get_alert_triage_rules():
        return listing(list(d().get("mo_triage_rules", {}).values()), near_minutes=NEAR_MINUTES,
                       similar_days=SIMILAR_DAYS,
                       sentence="The triage rules are SE-AT-1 to SE-AT-7: events within 60 minutes, cases within 90 "
                                "days.")

    aid_p = Path(..., description="The alert's id, for example SEA-7251.")

    @reg(app, "get", "/alerts/{alert_id}/triage-question", "get_alert_triage_question",
         "Get the triage question of one alert",
         "Read one alert of the queue, in one call, with the question of its triage. First the alert as held: the rule "
         "that raised it, when, the host and the account, the words of what the rule saw and its status. Then, under "
         "added_by_the_company: the day of the review and the question: the alert's id, its rule's name, its words and "
         "the words of each event on the same host or account within 60 minutes, and two items (activity, known task), "
         "each with what is asked and its closed list of choices, each choice with what it means. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_alert_triage_question(alert_id: str = aid_p):
        a = alert_or_404(alert_id)
        return {**received_only(a, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(a)}}

    @reg(app, "get", "/alerts/{alert_id}/triage-review", "get_alert_triage_review",
         "Get one alert with a triage answer measured",
         "Read one alert whole, in one call, with an answer to its triage question measured. The answer is one JSON "
         'object, {"picks": [{"item": "activity", "choice": "a program run from a temporary folder", "quote": "words of '
         'the alert or an event"}, ...]}, one pick for each of activity and known task; "none" as the choice says no '
         "choice fits. First the alert as held. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (rule, raised, host, account, status); and measures, one for each triage rule SE-AT-1 to "
         "SE-AT-7 in order, each with a standing in the words of the marks (not a choice, check the words, none fits, "
         "not worked out, true positive, benign, proposed, evidence, nothing found), a sentence citing its records, a "
         "source and the facts. A pick is proposed only when its choice is on the list and its words stand in the alert "
         "or its events. The verdict follows rule SE-AT-6 and the severity rule SE-AT-7. The read changes nothing. An "
         "answer that is not one JSON object with a list of picks answers 422; an id the system does not hold answers "
         "404 with the id written out.")
    def get_alert_triage_review(alert_id: str = aid_p,
                                answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                     '[{"item": "activity", "choice": "a program run '
                                                                     'from a temporary folder", "quote": "runs a '
                                                                     'program from a temporary folder"}]}.')):
        return whole(alert_or_404(alert_id), answer)

    draft_operations(app, st, path="/alerts/{alert_id}/triage-notes", id_name="alert_id", id_example="SEA-7251",
                     record_or_404=alert_or_404, field="triage_drafts", label="alert_triage_notes",
                     what="alert triage note", list_op="list_alert_triage_notes", save_op="save_alert_triage_note",
                     for_whom="security analyst", marks=MARKS, proposals=PROPOSALS, item_words="a triage rule",
                     model_name="AlertTriageNote",
                     unchanged="The alert is unchanged; it is not closed, reclassified or assigned.")
