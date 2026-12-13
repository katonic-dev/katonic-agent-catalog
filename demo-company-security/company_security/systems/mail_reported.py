"""Mail protection, the reported email part: the triage rules SE-PH-1 to SE-PH-7 and the emails employees reported.

Two reads serve Reported Phishing Email Triage. The question gives a reported email as text, its sender's name, its
subject and its body, with the three closed lists a model picks from: what the email asks, who it claims to be and
whether it presses the reader. The review takes the model's answer, one pick for each list with the words of the email it
rests on, and measures each pick: on the list or not, and its words in the email or not. It reads the sender checks, the
reply-to address, the sending domain's history and the gateway's stored verdicts for indicators, works out the verdict
by rule SE-PH-6 and lists the other recipients of the same campaign. Nothing here opens a link or an attachment, purges
mail, blocks a sender or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_mail_reported import COMPANY_DOMAIN, NEW_SENDER_DAYS
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not a choice", "check the words", "none fits", "not worked out", "phishing", "simulation", "spam", "safe",
         "indicator found", "recipients listed", "proposed", "no indicator", "no other recipient")
PROPOSALS = (
    "for the security analyst, a pick is missing or not on its list: triage the email by hand",
    "for the security analyst, check the words a pick rests on, then confirm or change the verdict",
    "for the security analyst, no choice fits a part: triage that part by hand",
    "for the security analyst, the records do not settle a verdict: decide it by hand",
    "for the security analyst, confirm the phishing verdict, then decide on purging the campaign's copies and blocking "
    "the sender",
    "for the security analyst, confirm the email as the exercise's and close the report",
    "for the security analyst, confirm the email as unwanted bulk mail and close the report",
    "for the security analyst, confirm the email as safe and close the report")
DRAFTS = {"triage_drafts": "phishing_triage_notes"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("asks", "claims", "pressure")
RULE_OF = {"asks": "SE-PH-1", "claims": "SE-PH-2", "pressure": "SE-PH-3"}
TITLE_OF = {"asks": "What it asks", "claims": "Who it claims to be", "pressure": "Pressure"}
WHAT_OF = {"asks": "what the email asks", "claims": "who the email claims to be", "pressure": "the pressure"}
ASKS = {
    "enter a password or sign in": "The email asks the reader to sign in, or to give a password or a code.",
    "open an attachment": "The email asks the reader to open a file it carries.",
    "pay, or change bank details": "The email asks the reader to pay, or to change where a payment goes.",
    "buy or sign up": "The email asks the reader to buy something or to sign up to something.",
    "read or reply only": "The email asks only to be read, or answered in words.",
}
CLAIMS = {
    "a department of the company": "The email says it is from a team or a department of the company itself.",
    "a supplier or customer": "The email says it is from a business the company buys from or sells to.",
    "a service the company uses": "The email says it is from a service or a system the company uses.",
    "a sender with no tie to the company": "The email says it is from someone with no tie to the company it names.",
}
PRESSURE = {
    "a deadline or a threat": "The email sets a deadline or warns of something that will happen if the reader waits.",
    "no pressure": "The email sets no deadline and makes no threat.",
}
RISKY = ("enter a password or sign in", "open an attachment", "pay, or change bank details")
BAD = ("malicious", "suspicious")


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def domain_of(address) -> str:
    return str(address or "").rsplit("@", 1)[-1].lower()


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def report_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("ml_reported_emails", {}).get(rid)
        if r is None:
            raise not_found("reported email", rid, "Mail protection holds no reported email with that id. Nothing else "
                                                   "was looked up and nothing was saved.")
        return r

    def message_of(r: dict) -> dict:
        return d()["ml_messages"][r["message_id"]]

    def choices() -> dict:
        return {"asks": [{"choice": c, "means": m} for c, m in ASKS.items()],
                "claims": [{"choice": c, "means": m} for c, m in CLAIMS.items()],
                "pressure": [{"choice": c, "means": m} for c, m in PRESSURE.items()]}

    def question_of(r: dict) -> dict:
        m = message_of(r)
        asks = {
            "asks": "What does the email ask the reader to do? Pick the one choice its words name. Where the words ask "
                    "nothing a choice names, answer none.",
            "claims": "Who does the email say it is from? Pick by the sender's name and the words, not by the address. "
                      "Where the words do not say, answer none.",
            "pressure": "Does the email press the reader with a deadline or a threat? Pick by what the words say.",
        }
        lists = choices()
        return {"report": r["id"], "sender_name": m["from_name"], "subject": m["subject"], "body": m["body"],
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

    def pick_measure(r: dict, item: str, picks: list) -> tuple[dict, str | None]:
        """One row for a pick of the model: proposed, check the words, not a choice or none fits. Gives the choice taken
        when it is proposed."""
        m = message_of(r)
        rule, title, what = RULE_OF[item], TITLE_OF[item], WHAT_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for {what}.", m["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for {what}, and one is "
                                                        "asked for.", m["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices()[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for {what} fits "
                                                     "the email.", m["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for {what}.", m["id"], picked=raw[:60]), None
        c = listed[_text(raw)]["choice"]
        whole = _text(" ".join((m["from_name"], m["subject"], m["body"])))
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the email"
            return measure(rule, title, "check the words", f"The answer picks {c}, {said}, and the email's sender name, "
                                                           "subject and body do not hold those words.", m["id"],
                           picked=c), None
        return measure(rule, title, "proposed", f'{c[0].upper()}{c[1:]}, from the words "{quote}".', m["id"],
                       picked=c, quote=quote), c

    def sender_measure(r: dict, claims: str | None) -> tuple[dict, list]:
        m = message_of(r)
        dom = domain_of(m["from_address"])
        found = []
        checks = m["sender_checks"]
        failed = [f"{k.upper()} {v}" for k, v in checks.items() if v != "pass"]
        if failed:
            found.append(f"the sender checks do not pass ({join(failed)})")
        if m["reply_to"] and domain_of(m["reply_to"]) != dom:
            found.append(f"replies go to {m['reply_to']}, at another domain than the sender's")
        known = d().get("ml_sending_domains", {}).get(dom)
        history = ""
        if known is None:
            found.append(f"{dom} is not in the gateway's record of sending domains")
        else:
            age = days_between(known["first_seen_on"], r["reported_at"][:10])
            sent = plural(known["messages_90_days"], "message") if known["messages_90_days"] else "no message"
            days = plural(age, "day")
            limit = (f", exactly the {NEW_SENDER_DAYS} days after which a sender is no longer new"
                     if age == NEW_SENDER_DAYS else "")
            history = f"{dom} was first seen {days} before the report{limit}, with {sent} in the 90 days before"
            if age < NEW_SENDER_DAYS:
                found.append(f"{dom} was first seen {days} before the report, less than {NEW_SENDER_DAYS}, with "
                             f"{sent} in the 90 days before")
        if claims == "a department of the company" and dom != COMPANY_DOMAIN:
            found.append(f"it claims a department of the company and is not sent from {COMPANY_DOMAIN}")
        head = f"{m['id']} from {m['from_name']} <{m['from_address']}>"
        if found:
            return measure("SE-PH-4", "Sender and headers", "indicator found",
                           f"{head}: {plural(len(found), 'indicator')}: " + "; ".join(found) + ".", m["id"],
                           indicators=len(found)), found
        checked = f"the sender checks pass (SPF {checks['spf']}, DKIM {checks['dkim']})"
        rest = ", no reply-to at another domain" if not m["reply_to"] else ", replies go to the sender's domain"
        return measure("SE-PH-4", "Sender and headers", "no indicator",
                       f"{head}: no indicator: {checked}{rest}; {history}.", m["id"], indicators=0), found

    def gateway_measure(r: dict) -> tuple[dict, list]:
        m = message_of(r)
        items = [("link", x["url"], x["gateway_verdict"]) for x in m["links"]] + \
                [("attachment", x["name"], x["gateway_verdict"]) for x in m["attachments"]]
        bulk = " The gateway marks it bulk mail." if m["bulk"] else ""
        if not items:
            return measure("SE-PH-5", "Gateway verdicts", "no indicator",
                           f"No indicator: {m['id']} holds no link and no attachment.{bulk}", m["id"]), []
        found = [f"the {k} {n}, {v}" for k, n, v in items if v in BAD]
        listed = "; ".join(f"the {k} {n}, {v}" for k, n, v in items)
        if found:
            return measure("SE-PH-5", "Gateway verdicts", "indicator found",
                           f"{plural(len(found), 'indicator')} in the gateway's stored verdicts: {listed}. Nothing was "
                           f"opened.{bulk}", m["id"]), found
        return measure("SE-PH-5", "Gateway verdicts", "no indicator",
                       f"No indicator: the gateway's stored verdicts are {listed}. Nothing was opened.{bulk}",
                       m["id"]), []

    def verdict_measure(r: dict, asks: str | None, indicators: int) -> dict:
        m = message_of(r)
        ex = d().get("ml_exercises", {}).get(m["exercise_id"] or "")
        if ex and ex["status"] == "running":
            return measure("SE-PH-6", "Verdict", "simulation",
                           f"Simulation: {m['id']} carries the mark of exercise {ex['id']}, {ex['name']}, which is "
                           f"running, run by {named(d(), ex['owner_id'])}. The email is the exercise's, whatever else is "
                           "found.", ex["id"], verdict="simulation")
        if asks is None:
            return measure("SE-PH-6", "Verdict", "not worked out",
                           "The verdict is not worked out: it follows from what the email asks, which is not proposed.",
                           m["id"])
        count = plural(indicators, "indicator")
        if asks in RISKY:
            if indicators:
                return measure("SE-PH-6", "Verdict", "phishing",
                               f"Phishing: the email asks the reader to {asks}, with {count} in the sender, the headers "
                               "or the gateway's verdicts.", m["id"], verdict="phishing")
            return measure("SE-PH-6", "Verdict", "not worked out",
                           f"The verdict is not worked out: the email asks the reader to {asks}, and no indicator is "
                           "found in the sender, the headers or the gateway's verdicts, so the records do not settle "
                           "it.", m["id"])
        if asks == "buy or sign up":
            if indicators:
                return measure("SE-PH-6", "Verdict", "phishing",
                               f"Phishing: the email asks the reader to buy or sign up, with {count}.", m["id"],
                               verdict="phishing")
            bulk = ", and the gateway marks it bulk mail" if m["bulk"] else ""
            return measure("SE-PH-6", "Verdict", "spam",
                           f"Spam: the email asks the reader to buy or sign up, with no indicator{bulk}.", m["id"],
                           verdict="spam")
        if indicators:
            return measure("SE-PH-6", "Verdict", "not worked out",
                           f"The verdict is not worked out: the email asks only to be read or answered, and the records "
                           f"show {count}, so they do not settle it.", m["id"])
        return measure("SE-PH-6", "Verdict", "safe",
                       "Safe: the email asks only to be read or answered, with no indicator in the sender, the headers "
                       "or the gateway's verdicts.", m["id"], verdict="safe")

    def campaign_measure(r: dict) -> dict:
        m = message_of(r)
        others = sorted((x for x in d()["ml_messages"].values() if x["id"] != m["id"]
                         and x["from_address"] == m["from_address"] and x["subject"] == m["subject"]),
                        key=lambda x: x["id"])
        if not others:
            return measure("SE-PH-7", "Same campaign", "no other recipient",
                           f"No other message in the gateway's log is from {m['from_address']} with the subject "
                           f"\"{m['subject']}\".", m["id"], recipients=0)
        people = join(f"{named(d(), x['to_employee_id'])} in {x['id']}" for x in others)
        return measure("SE-PH-7", "Same campaign", "recipients listed",
                       f"The same sender and subject reached {plural(len(others), 'other person', 'other people')}: "
                       f"{people}.", join(x["id"] for x in others), recipients=len(others))

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows, taken = [], {}
        for item in ITEMS:
            row, choice = pick_measure(r, item, picks)
            rows.append(row)
            taken[item] = choice
        sender, found_s = sender_measure(r, taken["claims"])
        gateway, found_g = gateway_measure(r)
        rows += [sender, gateway, verdict_measure(r, taken["asks"], len(found_s) + len(found_g)), campaign_measure(r)]
        m = message_of(r)
        facts = [("subject", m["subject"]), ("from", f"{m['from_name']} <{m['from_address']}>"),
                 ("received", long_time(m["received_at"])), ("reported by", named(d(), r["reported_by"])),
                 ("reported", long_time(r["reported_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system opens no link or attachment, purges no mail, blocks no sender and writes to no "
                          "one: the security analyst decides.")}

    @reg(app, "get", "/reported-emails/rules", "get_phishing_triage_rules", "Get the phishing triage rules",
         "Read the triage rules SE-PH-1 to SE-PH-7 for a reported email, each with its id, title and words, and the days "
         "after which a sending domain is no longer new. It judges no email.")
    def get_phishing_triage_rules():
        return listing(list(d().get("ml_phishing_rules", {}).values()), new_sender_days=NEW_SENDER_DAYS,
                       company_domain=COMPANY_DOMAIN,
                       sentence="The triage rules are SE-PH-1 to SE-PH-7: a sending domain first seen less than 30 "
                                "days before is new.")

    rid_p = Path(..., description="The reported email's id, for example SERE-6301.")

    @reg(app, "get", "/reported-emails/{report_id}/question", "get_reported_email_question",
         "Get the triage question of one reported email",
         "Read one email an employee reported, in one call, with the question of its triage. First the report as held: "
         "the message it covers, who reported it and when, and its status. Then, under added_by_the_company: the day of "
         "the review and the question: the report's id, the email's sender name, subject and body as text, and three "
         "items (asks, claims, pressure), each with what is asked and its closed list of choices, each choice with what "
         "it means. The question names no employee. Nothing is opened. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_reported_email_question(report_id: str = rid_p):
        r = report_or_404(report_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(r)}}

    @reg(app, "get", "/reported-emails/{report_id}/review", "get_reported_email_review",
         "Get one reported email with a triage answer measured",
         "Read one reported email whole, in one call, with an answer to its triage question measured. The answer is one "
         'JSON object, {"picks": [{"item": "asks", "choice": "open an attachment", "quote": "words of the email"}, '
         '...]}, one pick for each of asks, claims and pressure; "none" as the choice says no choice fits. First the '
         "report as held. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(subject, from, received, reported by, reported, status); and measures, one for each triage rule SE-PH-1 to "
         "SE-PH-7 in order, each with a standing in the words of the marks (not a choice, check the words, none fits, "
         "not worked out, phishing, simulation, spam, safe, indicator found, recipients listed, proposed, no indicator, "
         "no other recipient), a sentence, a source and the facts. A pick is proposed only when its choice is on the "
         "list and its words stand in the email. The indicators come from the sender checks, the reply-to address, the "
         "sending domain's history and the gateway's stored verdicts; the verdict follows rule SE-PH-6. Nothing is "
         "opened. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422; an "
         "id the system does not hold answers 404 with the id written out.")
    def get_reported_email_review(report_id: str = rid_p,
                                  answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                       '[{"item": "asks", "choice": "open an '
                                                                       'attachment", "quote": "Open the attached '
                                                                       'rota"}]}.')):
        return whole(report_or_404(report_id), answer)

    draft_operations(app, st, path="/reported-emails/{report_id}/triage-notes", id_name="report_id",
                     id_example="SERE-6301", record_or_404=report_or_404, field="triage_drafts",
                     label="phishing_triage_notes", what="phishing triage note", list_op="list_phishing_triage_notes",
                     save_op="save_phishing_triage_note", for_whom="security analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a triage rule", model_name="PhishingTriageNote",
                     unchanged="The report and the email are unchanged; no link or attachment is opened, no mail is "
                               "purged, no sender is blocked and no one is written to.")
