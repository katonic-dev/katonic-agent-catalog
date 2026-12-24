"""Fraud, part: scam reports. The reports of a period, the groups by sender with their counts, the categories and
the blocking procedure, the triage as a draft, and the blocking request that a member of the fraud desk submits."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, reg
from ..named import Name
from ..seed_common import MONTHS, long_date
from ..seed_customer import account_whole, line_by_number
from ..seed_fraud_scams import MINIMUM_CUSTOMERS, MINIMUM_REPORTS, PERIOD_DAYS
from ..store import now_iso

CATEGORY = Literal["SC-1", "SC-2", "SC-3", "SC-4", "SC-5", "SC-6", "SC-7"]
CLASS = Literal["SC-1", "SC-2", "SC-3", "SC-4", "SC-5", "SC-6", "SC-7", "not classed"]
MARK = Literal["request drafted", "below the minimum", "not a scam", "own line", "shared wording", "worth a look",
               "categories silent", "missing"]
PROPOSAL = Literal["for the fraud desk to decide what is blocked", "for the fraud desk, no sender reaches the minimum"]
REPORT_ID = re.compile(r"SCM-\d+", re.IGNORECASE)
MINIMUM_WORDS = f"{MINIMUM_REPORTS} reports from {MINIMUM_CUSTOMERS} different customers"


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value):
    """A proposal may arrive as it stands in a reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in PROPOSAL.__args__:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _ids(value):
    """Report ids may arrive as a list or as one line of text. Every id of the form SCM-1801 in it is taken, in upper case."""
    if isinstance(value, str):
        return [m.upper() for m in REPORT_ID.findall(value)]
    if isinstance(value, list):
        return [v.strip().upper() if isinstance(v, str) else v for v in value]
    return value


def n_of(count: int, one: str, many: str | None = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def customers_of(count: int) -> str:
    return "1 customer" if count == 1 else f"{count} different customers"


def and_join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class ReportClass(ForgivingModel):
    report_id: str = Field(..., min_length=1, description="The id of the report, for example SCM-1801.")
    category: CLASS = Field(..., description="The category the report is classed in, one of SC-1 to SC-7, as read from its wording. "
                            "not classed when the categories do not cover the report or the report holds no wording.")
    reason: str = Field("", description="Why, in a few words. May be left empty.")

    @field_validator("report_id", mode="before")
    @classmethod
    def _upper(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class TriageRow(ForgivingModel):
    sender_or_wording: str = Field(..., min_length=1, description="The sender exactly as reported, for a row about one sender. The "
                                   "shared wording, for a row that lists single reports from several senders together.")
    report_ids: list[str] = Field(default_factory=list, description="The ids of the reports the row is about, as the system gave "
                                  "them. A list, or one line of text that holds the ids.")
    reports: str = Field("-", description="The counts as the system gave them, in words, for example: 6 reports from 6 different "
                         "customers. A hyphen when the row has no count to give.")
    category: str = Field("-", description="The category of the reports, one of SC-1 to SC-7. A hyphen when the reports are not "
                          "classed: the categories do not cover them, or a report holds no wording.")
    against_the_blocking_procedure: str = Field("-", description="What the blocking procedure gives for this row, in one line, with "
                                                "the step by its id and the system's figures, for example: BP-2 met, 6 of 5. A hyphen "
                                                "when no step bears on the row.")
    mark: MARK = Field(..., description="request drafted: a blocking request for this sender is in this triage. below the minimum: "
                       "the sender does not reach the minimum of BP-2. not a scam: the reports are unwanted marketing, SC-7. own "
                       "line: the sender number is a Larkstone line. shared wording: single reports from several senders that share "
                       "a wording. worth a look: a point the fraud desk should see, such as a sender name one character away from "
                       "another. categories silent: no category covers the report. missing: the report lacks what is needed to class it.")
    reading: str = Field("", description="Optional. What a reader of the wordings writes on the row: why the sender is or is not "
                         "put up, with the words of the wordings it rests on. Kept with the row as it is sent, and judged by nobody "
                         "but the fraud desk. Left out of the saved row when empty.")

    @field_validator("report_ids", mode="before")
    @classmethod
    def _report_ids(cls, value):
        return _ids(value)


class RequestReport(ForgivingModel):
    report_id: str = Field(..., min_length=1, description="The id of the report, for example SCM-1801.")
    date: str = Field("", description="The date of the report as the system gave it, written out, for example 24 Nov 2026.")
    wording: str = Field("", description="The wording of the report exactly as the customer gave it.")

    @field_validator("report_id", mode="before")
    @classmethod
    def _upper(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class DraftedRequest(ForgivingModel):
    sender: str = Field(..., min_length=1, description="The one sender the request names: the number or the sender name, character "
                        "for character as reported. It is compared exactly with the senders of the period's groups.")
    category: CATEGORY = Field(..., description="The category of the sender's reports, one of SC-1 to SC-6. A request with SC-7 is refused.")
    reports: list[RequestReport] = Field(default_factory=list, description="One entry for each report of the sender in the period: "
                                         "its id, its date and the wording as reported. An entry may be sent as the id alone.")

    @field_validator("reports", mode="before")
    @classmethod
    def _reports(cls, value):
        if isinstance(value, str):
            value = _ids(value)
        if isinstance(value, list):
            return [{"report_id": v} if isinstance(v, str) else v for v in value]
        return value


class ScamTriage(ForgivingModel):
    period_last_day: str = Field("", description="The last day of the period the triage is for, as 2026-11-28 or 28 Nov 2026. Leave "
                                 "empty for the operator date. The period is the 7 days up to and including that day.")
    report_classes: list[ReportClass] = Field(default_factory=list, description="The class of each report of the period: the "
                                              "report's id and its category, or not classed. Send every report of the period.")
    rows: list[TriageRow] = Field(..., min_length=1, description="The rows of the triage: one for each sender with two or more "
                                  "reports, one for each set of single reports that share a wording across senders, and one for "
                                  "each other single report.")
    blocking_requests: list[DraftedRequest] = Field(default_factory=list, description="The blocking requests drafted, one for each "
                                                    "sender. Leave empty when no sender reaches the minimum or none may be asked for.")
    proposal: PROPOSAL = Field(..., description="for the fraud desk to decide what is blocked: the usual proposal. for the fraud "
                               "desk, no sender reaches the minimum: no sender of the period has the minimum of reports and "
                               "customers. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value)


class SubmitRequest(ForgivingModel):
    sender: str = Field(..., min_length=1, description="The sender of the drafted blocking request, character for character.")
    triage_version: int = Field(..., ge=1, description="The version number of the saved triage that holds the drafted request.")
    period_last_day: str = Field("", description="The last day of the period of that triage. Leave empty for the operator date.")
    submitted_by: Name = Field(..., min_length=1, description="The name of the member of the fraud desk who submits the request. "
                              "Required. Never an agent.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    day_q = Query("", description="The last day of the period, as 2026-11-28 or 28 Nov 2026. Leave empty for the operator date. "
                                  "The period is the 7 days up to and including that day.")

    # ------------------------------------------------------------ the period
    def last_day_of(text: str) -> date:
        raw = (text or "").strip()
        if not raw:
            return today()
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            pass
        parts = raw.replace(",", " ").split()
        if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
            month = next((i + 1 for i, m in enumerate(MONTHS) if parts[1].lower().startswith(m.lower())), None)
            if month:
                try:
                    return date(int(parts[2]), month, int(parts[0]))
                except ValueError:
                    pass
        raise HTTPException(422, f"The last day of the period could not be read as a date: {raw}. Write it as "
                                 f"{today().isoformat()} or as {long_date(today().isoformat())}, or leave it empty for the "
                                 "operator date. Nothing was looked up and nothing was saved.")

    def period_of(text: str) -> dict:
        last = last_day_of(text)
        first = last - timedelta(days=PERIOD_DAYS - 1)
        a, b = first.isoformat(), last.isoformat()
        return {"first_day": a, "last_day": b, "first_day_written_out": long_date(a), "last_day_written_out": long_date(b),
                "days": PERIOD_DAYS, "operator_date": today().isoformat(),
                "written_out": f"{long_date(a)} to {long_date(b)}",
                "sentence": (f"The period is the {PERIOD_DAYS} days up to and including {long_date(b)}: {long_date(a)} to "
                             f"{long_date(b)}, both days included.")}

    def in_period(r: dict, p: dict) -> bool:
        return p["first_day"] <= r["reported_on"] <= p["last_day"]

    def reports_in(p: dict) -> list[dict]:
        return [r for r in d()["fr_scm_reports"].values() if in_period(r, p)]

    def drafts_on_file(p: dict) -> dict:
        return {"scam_triages": len(d()["fr_scm_triages"].get(p["last_day"], {}).get("drafts", []))}

    # ------------------------------------------------------------ whole records
    def report_whole(r: dict) -> dict:
        """One report as received, with the customer who made it by id and name. Nothing that is the same on every report."""
        who = d()["cu_customers"].get(r["customer_id"], {})
        added = {"reported_on_written_out": long_date(r["reported_on"])}
        if not r["wording"]:
            added["sentence"] = "The customer gave only the number. The report holds no wording."
        return {**r, "reported_by": {"customer_id": r["customer_id"], "name": who.get("name")}, "added_by_the_operator": added}

    def brief(r: dict) -> dict:
        return {"id": r["id"], "date": r["reported_on"], "date_written_out": long_date(r["reported_on"]), "kind": r["kind"],
                "wording": r["wording"], "customer_id": r["customer_id"]}

    def own_line(sender: str, kind: str) -> dict:
        """Whether a sender number is the number of a Larkstone line. A sender name cannot be one."""
        if kind != "number":
            return {"is_a_larkstone_line": False, "line_id": None, "line": None, "account": None,
                    "sentence": f"{sender} is a sender name, not a number, so no Larkstone line can hold it."}
        ln = line_by_number(d(), sender)
        if ln is None:
            return {"is_a_larkstone_line": False, "line_id": None, "line": None, "account": None,
                    "sentence": f"No Larkstone line holds the number {sender}."}
        acc = account_whole(d(), ln["account_id"])
        return {"is_a_larkstone_line": True, "line_id": ln["id"], "line": ln, "account": acc,
                "sentence": (f"The number {sender} is the number of the Larkstone line {ln['id']}, on the account {acc['id']} of "
                             f"{acc['customer']['id']} {acc['customer']['name']}. The record says whose line the number is. It "
                             "says nothing on who placed a call or sent a message.")}

    def groups_of(p: dict) -> list[dict]:
        """One group for each sender of the period, the sender compared character for character, in the order of the first report."""
        by_sender: dict = {}
        for r in reports_in(p):
            by_sender.setdefault(r["sender"], []).append(r)
        submitted = [q for q in d()["fr_scm_requests"].values() if q["period"]["last_day"] == p["last_day"]]
        out = []
        for sender, reports in by_sender.items():
            per_customer: dict = {}
            for r in reports:
                per_customer.setdefault(r["customer_id"], []).append(r["id"])
            n_reports, n_customers = len(reports), len(per_customer)
            reached = n_reports >= MINIMUM_REPORTS and n_customers >= MINIMUM_CUSTOMERS
            shared = [f"{and_join(ids)} are both from {cid} and count as one customer." if len(ids) == 2
                      else f"{and_join(ids)} are all from {cid} and count as one customer."
                      for cid, ids in per_customer.items() if len(ids) > 1]
            on_limit = reached and MINIMUM_CUSTOMERS in (n_reports, n_customers)
            verdict = ((f"It is reached: exactly {MINIMUM_REPORTS} meets it." if on_limit else "It is reached.") if reached
                       else "It is not reached.")
            others = [r for r in d()["fr_scm_reports"].values() if r["sender"] == sender and not in_period(r, p)]
            if others:
                named = and_join([f"{r['id']} of {long_date(r['reported_on'])}" for r in others])
                outside = (f"{n_of(len(others), 'more report')} {'names' if len(others) == 1 else 'name'} {sender} outside the "
                           f"period: {named}. {'It is' if len(others) == 1 else 'They are'} not counted.")
            else:
                outside = f"No other report names {sender} outside the period."
            out.append({
                "sender": sender, "sender_kind": reports[0]["sender_kind"],
                "report_ids": [r["id"] for r in reports], "report_count": n_reports,
                "customer_count": n_customers, "customer_ids": list(per_customer),
                "customers_with_more_than_one_report": [{"customer_id": cid, "report_ids": ids}
                                                        for cid, ids in per_customer.items() if len(ids) > 1],
                "reports": [brief(r) for r in reports],
                "minimum": {"minimum_reports": MINIMUM_REPORTS, "minimum_customers": MINIMUM_CUSTOMERS, "reached": reached,
                            "sentence": " ".join([f"{sender} has {n_of(n_reports, 'report')} from {customers_of(n_customers)} in "
                                                  f"the period."] + shared +
                                                 [f"The minimum of BP-2 is {MINIMUM_WORDS}.", verdict])},
                "larkstone_line": own_line(sender, reports[0]["sender_kind"]),
                "outside_the_period": {"report_count": len(others), "report_ids": [r["id"] for r in others],
                                       "reports": [brief(r) for r in others], "sentence": outside},
                "blocking_requests_submitted": [q["id"] for q in submitted if q["sender"] == sender]})
        return out

    # ------------------------------------------------------------ reads
    @reg(app, "get", "/scam-reports", "list_scam_reports", "List the scam reports of a period",
         "List every report customers made of a call or a message in one period, each whole, in one call. The period is the 7 "
         "days up to and including the last day sent, or up to the operator date when none is sent, and the answer gives its "
         "first and last day. Each report gives: its id, the date it was made, whether it was a call or a message, the sender "
         "exactly as the customer reported it (a number or a sender name), the wording as the customer gave it (empty when the "
         "customer gave only the number), the ids of the customer, the account and the line of the person who reported it, "
         "and under reported_by that customer as id and name only: the whole customer record is in the customer system. Under "
         "added_by_the_operator the date is written out, and for a report with no wording a sentence says so. The operation classes no report, compares no wording and says of nobody that they placed a call. A period "
         "with no report answers with an empty list and a sentence that says so. A saved triage is not part of this read: only "
         "a count of them is given. A last day that cannot be read as a date is refused with 422.")
    def list_scam_reports(last_day: str = day_q):
        p = period_of(last_day)
        items = [report_whole(r) for r in reports_in(p)]
        sentence = (f"{n_of(len(items), 'report')} {'is' if len(items) == 1 else 'are'} held for the period {p['written_out']}."
                    if items else f"No scam report is held for the period {p['written_out']}.")
        return listing(items, period=p, drafts_on_file=drafts_on_file(p), sentence=sentence)

    @reg(app, "get", "/scam-reports/groups", "get_scam_report_groups", "Get the scam reports of a period grouped by sender",
         "Group the reports of one period by sender and count them, in one call. The period is the same as in the list of "
         "reports: the 7 days up to and including the last day sent, or up to the operator date. Two reports are in one group "
         "only when the sender is the same character for character: a sender name that differs in one character is a group of "
         "its own. Each group gives: the sender and whether it is a number or a sender name; the ids of its reports and their "
         "number; the number of different customers who made them, with any customer who made more than one; each report "
         "briefly (id, date, call or message, wording, customer); the minimum of the blocking procedure (5 reports from 5 "
         "different customers) and whether the group reaches it, with a sentence, where exactly 5 reaches it; whether the "
         "sender number is the number of a Larkstone line, with the line's id and the line, its account and its customer whole; "
         "how many more reports name the same sender outside the period, with their ids and dates, which are not counted; and "
         "the ids of any blocking request already submitted for the sender in this period. The answer also names the senders "
         "that reach the minimum. Reaching the minimum is a count only: whether a blocking request follows also depends on the "
         "category of the reports and on the other steps. The operation classes no report and compares no wording. A period "
         "with no report answers with an empty list and a sentence that says so.")
    def get_scam_report_groups(last_day: str = day_q):
        p = period_of(last_day)
        groups = groups_of(p)
        total = sum(g["report_count"] for g in groups)
        reaching = [g["sender"] for g in groups if g["minimum"]["reached"]]
        if not groups:
            sentence = f"No scam report is held for the period {p['written_out']}, so there is no group."
        else:
            sentence = (f"{n_of(total, 'report')} in the period {p['written_out']}, from {n_of(len(groups), 'sender')}. "
                        + (f"{n_of(len(reaching), 'sender')} {'reaches' if len(reaching) == 1 else 'reach'} the minimum of "
                           f"{MINIMUM_WORDS}: {and_join(reaching)}." if reaching
                           else f"No sender reaches the minimum of {MINIMUM_WORDS}.")
                        + " The system has counted. It has classed no report and compared no wording.")
        return listing(groups, period=p, report_count=total, senders_that_reach_the_minimum=reaching,
                       drafts_on_file=drafts_on_file(p), sentence=sentence)

    @reg(app, "get", "/scam-reports/sender", "get_scam_sender_group", "Get the group of one sender in a period",
         "Read the reports of one sender in one period, with the system's counts, in one call. The sender is compared "
         "character for character, as in the groups of the period: a sender name that differs in one character is another "
         "sender. The period is the 7 days up to and including the last day sent, or up to the operator date when none is "
         "sent. The answer gives the period and the one group as the groups of the period give it: the sender and whether it "
         "is a number or a sender name, the ids of its reports and their number, the number of different customers who made "
         "them, each report briefly (id, date, call or message, wording, customer), the minimum of the blocking procedure and "
         "whether the group reaches it, with a sentence, whether the sender number is the number of a Larkstone line, with a "
         "sentence, and the reports that name the sender outside the period, which are not counted. The operation classes no "
         "report, compares no wording and says of nobody that they placed a call. A sender the period holds no report from is "
         "answered with 404 and a sentence. A last day that cannot be read as a date is refused with 422.")
    def get_scam_sender_group(sender: str = Query(..., min_length=1, description="The sender exactly as reported, a number "
                                                  "such as +999 555 0147 or a sender name such as MERIDIAPOST."),
                              last_day: str = day_q):
        p = period_of(last_day)
        wanted = sender.strip()
        g = next((x for x in groups_of(p) if x["sender"] == wanted), None)
        if g is None:
            raise HTTPException(404, f"The period {p['written_out']} holds no report from the sender {wanted}, written exactly so: "
                                     "a sender is compared character for character. Nothing else was read.")
        return {"period": p, "group": g, "sentence": g["minimum"]["sentence"]}

    @reg(app, "get", "/blocking-procedure", "get_blocking_procedure", "Get the scam categories and the blocking procedure",
         "Read the two lists a triage of scam reports is made against. categories holds SC-1 to SC-7 in order, each with its id, "
         "its name, its text and whether a report of that category may go into a blocking request (SC-7, unwanted marketing "
         "from a real business, may not). steps holds the blocking procedure BP-1 to BP-7 in order, each with its id, its "
         "title, its text, the figure it turns on where it has one, which way a value exactly on the limit falls, and how it is "
         "judged: counted or looked up by the system, or read from the wording of the reports. Exactly 5 reports from 5 "
         "different customers meets BP-2. The lists say only what is written in them: where neither covers a report, that is "
         "for the fraud desk. The operation classes nothing and drafts nothing.")
    def get_blocking_procedure():
        categories, steps = list(d()["fr_scm_categories"].values()), list(d()["fr_scm_procedure"].values())
        return {"categories": categories, "category_count": len(categories), "steps": steps, "step_count": len(steps),
                "sentence": f"{len(categories)} categories, SC-1 to SC-7, and {len(steps)} steps of the blocking procedure, BP-1 to BP-7."}

    @reg(app, "get", "/scam-triages", "list_scam_triages", "List the saved triages of a period's scam reports",
         "Read every triage saved for one period, oldest first. The period is named by its last day, and is the period to the "
         "operator date when none is sent. Each triage gives its version number, who wrote it and when, the class of each "
         "report, the rows (sender or wording, report ids, counts, category, against the blocking procedure, mark), the "
         "blocking requests drafted, each with the system's own count of the sender beside it, the proposal and the summary. "
         "The answer also holds the blocking requests a member of the fraud desk has submitted for the period, and the last "
         "days of other periods that have a saved triage. A saved triage is somebody's proposal for the fraud desk, not a "
         "decision, and a drafted request is not a submitted one. With nothing saved the list is empty and a sentence says so.")
    def list_scam_triages(last_day: str = day_q):
        p = period_of(last_day)
        items = d()["fr_scm_triages"].get(p["last_day"], {}).get("drafts", [])
        submitted = [q for q in d()["fr_scm_requests"].values() if q["period"]["last_day"] == p["last_day"]]
        others = sorted(day for day, t in d()["fr_scm_triages"].items() if day != p["last_day"] and t.get("drafts"))
        sentence = (f"{n_of(len(items), 'saved triage')} for the period {p['written_out']}." if items
                    else f"No triage is saved for the period {p['written_out']}.")
        return listing(items, period=p, blocking_requests_submitted=submitted,
                       other_periods_with_a_saved_triage=[{"last_day": day, "last_day_written_out": long_date(day)} for day in others],
                       sentence=sentence)

    # ------------------------------------------------------------ the draft
    @reg(app, "post", "/scam-triages", "save_scam_triage", "Save the triage of a period's scam reports (draft)",
         "Save the triage of the scam reports of one period: the class of each report (SC-1 to SC-7, or not classed), the rows "
         "(the sender or the shared wording, the report ids, the counts, the category, what the blocking procedure gives, and a "
         "mark: request drafted, below the minimum, not a scam, own line, shared wording, worth a look, categories silent, "
         "missing), the blocking requests drafted (each with the one sender exactly as reported, the category, and for each "
         "report its id, its date and the wording), the proposal (for the fraud desk to decide what is blocked; for the fraud "
         "desk, no sender reaches the minimum) and an optional summary. This is a draft: stored for the period with who wrote "
         "it, a time and a version number, with earlier versions kept. It changes nothing else: no request is submitted, no "
         "number and no sender is blocked, and no report is changed. The saved draft carries, beside each drafted request, the "
         "system's own count of that sender and the reports as the system holds them, and says which reports of the period "
         "were given no class. Refused with 409, and nothing saved, when a blocking request names a sender the groups of the "
         "period do not hold (the sender is compared character for character), a sender below the minimum of 5 reports from 5 "
         "different customers (exactly 5 reaches it), a sender number that is a Larkstone line, or a report classed SC-7, also "
         "when the request itself is given the category SC-7. A triage with no blocking request is accepted. Refused with 422 "
         "when no row is sent, or a mark or the proposal is not one of the fixed choices.")
    def save_scam_triage(body: ScamTriage):
        p = period_of(body.period_last_day)
        groups = {g["sender"]: g for g in groups_of(p)}
        classes = {c.report_id: c.category for c in body.report_classes}
        marketing = "Unwanted marketing from a real business is not a scam and never goes into a blocking request (BP-3)."
        checked = []
        for q in body.blocking_requests:
            sender = q.sender.strip()
            g = groups.get(sender)
            if g is None:
                raise conflict(f"A blocking request names the sender {sender}. The groups of the period {p['written_out']} hold no "
                               "sender written exactly so: a sender is compared character for character (BP-1, BP-6). Nothing was saved.")
            if not g["minimum"]["reached"]:
                raise conflict(f"A blocking request names the sender {sender}. It has {n_of(g['report_count'], 'report')} from "
                               f"{customers_of(g['customer_count'])} in the period {p['written_out']}, below the minimum of "
                               f"{MINIMUM_WORDS} (BP-2). Nothing was saved.")
            if g["larkstone_line"]["is_a_larkstone_line"]:
                raise conflict(f"A blocking request names the sender {sender}. That number is the number of the Larkstone line "
                               f"{g['larkstone_line']['line_id']}. A Larkstone customer's own line is not put in a blocking "
                               "request: it goes to the fraud desk with the line's id (BP-5). Nothing was saved.")
            sent_ids = [r.report_id for r in q.reports]
            as_marketing = [rid for rid in dict.fromkeys(g["report_ids"] + sent_ids) if classes.get(rid) == "SC-7"]
            if q.category == "SC-7":
                raise conflict(f"The blocking request for {sender} is given the category SC-7. {marketing} Nothing was saved.")
            if as_marketing:
                raise conflict(f"The blocking request for {sender} holds {n_of(len(as_marketing), 'report')} classed SC-7 in this "
                               f"triage: {and_join(as_marketing)}. {marketing} Nothing was saved.")
            not_of_group = [rid for rid in sent_ids if rid not in g["report_ids"]]
            left_out = [rid for rid in g["report_ids"] if rid not in sent_ids]
            notes = [f"The system counts {n_of(g['report_count'], 'report')} from {customers_of(g['customer_count'])} for {sender} "
                     f"in the period: {and_join(g['report_ids'])}."]
            if not_of_group:
                notes.append(f"The request as sent also lists {and_join(not_of_group)}, which the system does not hold under this "
                             "sender in the period.")
            if left_out:
                notes.append(f"The request as sent leaves out {and_join(left_out)}.")
            checked.append({**q.model_dump(), "sender": sender,
                            "as_the_system_holds_it": {"sender": sender, "report_count": g["report_count"],
                                                       "customer_count": g["customer_count"], "reports": g["reports"],
                                                       "reports_sent_that_the_group_does_not_hold": not_of_group,
                                                       "reports_of_the_group_left_out": left_out,
                                                       "sentence": " ".join(notes)}})
        held = [r["id"] for r in reports_in(p)]
        no_class = [rid for rid in held if rid not in classes]
        strangers = [rid for rid in classes if rid not in held]
        if not held:
            class_note = f"The period {p['written_out']} holds no report."
        elif no_class:
            class_note = (f"{len(held) - len(no_class)} of the {n_of(len(held), 'report')} of the period were given a class or "
                          f"marked not classed. Not sent: {and_join(no_class)}.")
        else:
            class_note = f"Each of the {n_of(len(held), 'report')} of the period was given a class or marked not classed."
        if strangers:
            class_note += f" Sent and not held in the period: {and_join(strangers)}."
        payload = {"period": {k: p[k] for k in ("first_day", "last_day", "first_day_written_out", "last_day_written_out")},
                   "report_classes": [c.model_dump() for c in body.report_classes],
                   "rows": [{k: v for k, v in r.model_dump().items() if k != "reading" or v} for r in body.rows],
                   "blocking_requests": checked,
                   "blocking_request_count": len(checked), "proposal": body.proposal, "summary": body.summary,
                   "checked_by_the_system": {"reports_in_the_period": len(held), "reports_given_no_class": no_class,
                                             "report_ids_not_held_in_the_period": strangers,
                                             "senders_that_reach_the_minimum": [s for s, g in groups.items() if g["minimum"]["reached"]],
                                             "sentence": class_note}}
        with st.lock:
            record = d()["fr_scm_triages"].setdefault(p["last_day"], {"last_day": p["last_day"], "first_day": p["first_day"]})
            v = st.add_draft(record, "drafts", payload, body.drafted_by)
        drafted = (f"with {n_of(len(checked), 'blocking request')} drafted" if checked else "with no blocking request drafted")
        return {"applied": True, "kind": "draft", "period": p, "draft": v,
                "message": (f"Triage version {v['version']} is saved for the period {p['written_out']} as a draft, {drafted}. No request "
                            "was submitted and nothing was blocked.")}

    # ------------------------------------------------------------ the change, held for the fraud desk
    @reg(app, "post", "/blocking-requests", "submit_blocking_request", "Record that the fraud desk submitted a blocking request (change)",
         "Record that a named member of the fraud desk submitted one blocking request that a saved triage holds as drafted. "
         "This is a change for a named person: it is held for the fraud desk and is not for an agent. It takes the sender, the "
         "version number of the saved triage and the last day of the period (the operator date when left empty), and the name "
         "of the member of the fraud desk. It records a request with an id of its own, the status submitted, the sender, the "
         "category, the reports as the system holds them, the version it came from, who submitted it and when. It blocks "
         "nothing: no number and no sender is blocked by this operation, and the record says so. Refused with 409, and nothing "
         "changed, when no saved triage of that version exists for the period, when that triage holds no drafted request for "
         "the sender (the sender is compared character for character), when a request for that sender is already recorded as "
         "submitted for the period, or when a request already submitted for that sender, for another period, holds any of the "
         "same reports. Refused with 422 when no name is given.")
    def submit_blocking_request(body: SubmitRequest):
        p = period_of(body.period_last_day)
        sender = body.sender.strip()
        drafts = d()["fr_scm_triages"].get(p["last_day"], {}).get("drafts", [])
        if body.triage_version > len(drafts):
            raise conflict(f"No saved triage with version {body.triage_version} exists for the period {p['written_out']}. A blocking "
                           "request is drafted in a triage first. Nothing was submitted or changed.")
        draft = drafts[body.triage_version - 1]
        drafted = next((q for q in draft["blocking_requests"] if q["sender"] == sender), None)
        if drafted is None:
            raise conflict(f"Version {body.triage_version} of the triage for the period {p['written_out']} holds no drafted blocking "
                           f"request for the sender {sender}. A sender is compared character for character. Nothing was "
                           "submitted or changed.")
        already = next((q for q in d()["fr_scm_requests"].values()
                        if q["sender"] == sender and q["period"]["last_day"] == p["last_day"]), None)
        if already:
            raise conflict(f"A blocking request for {sender} is already recorded as submitted for the period {p['written_out']}: "
                           f"{already['id']}, by {already['submitted_by']}. Nothing was changed.")
        sent_ids = [r["id"] for r in drafted["as_the_system_holds_it"]["reports"]]
        for q in d()["fr_scm_requests"].values():
            same = [r["id"] for r in q["reports"] if q["sender"] == sender and r["id"] in sent_ids]
            if same:
                raise conflict(f"The blocking request {q['id']} for {sender}, submitted by {q['submitted_by']} for the period "
                               f"{q['period']['first_day_written_out']} to {q['period']['last_day_written_out']}, already holds "
                               f"{n_of(len(same), 'report')} of this one: {and_join(same)}. Nothing was changed.")
        with st.lock:
            rid = st.next_free("fr_scm_request", 1881, d()["fr_scm_requests"], lambda n: f"BRQ-{n}")
            held = drafted["as_the_system_holds_it"]
            record = {"id": rid, "status": "submitted", "sender": sender, "category": drafted["category"],
                      "period": {k: p[k] for k in ("first_day", "last_day", "first_day_written_out", "last_day_written_out")},
                      "report_count": held["report_count"], "customer_count": held["customer_count"], "reports": held["reports"],
                      "triage_version": body.triage_version, "submitted_by": body.submitted_by,
                      "role": "member of the fraud desk", "submitted_at": now_iso(), "blocked": False,
                      "sentence": (f"{rid} is a request to block the sender {sender}, recorded as submitted. Nothing is blocked "
                                   "by this record.")}
            d()["fr_scm_requests"][rid] = record
            st.save()
        return {"applied": True, "kind": "change", "request": record,
                "message": (f"{rid} is recorded as submitted by {body.submitted_by} for the sender {sender}. Nothing was blocked: "
                            "the record is a request and no more.")}
