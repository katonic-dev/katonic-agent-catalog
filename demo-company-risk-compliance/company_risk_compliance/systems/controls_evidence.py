"""Control testing, the evidence request part: the evidence request rules RX-ER-1 to RX-ER-4, the test calendar, the
evidence store and the evidence rounds. One read gives the whole tracker of a round: one line for each test, with the
request made of the control's owner, each item that has arrived, each item still to arrive and, where an item is past
its due date, the reminder drafted for the owner. Nothing here sends a reminder or accepts a file.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("all arrived", "awaiting", "remind", "rules silent")
PROPOSALS = ("for the controls testing lead, the rules do not cover a test",
             "for the control tester, check the reminder drafts and decide whether to send them",
             "for the control tester, evidence is still to arrive before its due date",
             "for the control tester, every item has arrived: accept or query each file")
DRAFTS = {"tracker_drafts": "evidence_request_trackers"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def round_or_404(ident: str) -> dict:
        r = d().get("ct_evidence_rounds", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("evidence round", ident.strip().upper(),
                            "The control testing system holds no evidence round with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def one(test_id: str) -> dict:
        """The line of one test: the request, what has arrived, what is still to arrive and any reminder."""
        test = d().get("ct_test_calendar", {}).get(test_id)
        if test is None:
            return measure(test_id, "not on the test calendar", "rules silent",
                           f"The round names {test_id}, which the test calendar does not hold. The rules say what is "
                           "asked of an owner for a test on the calendar, and say nothing of one that is not.", test_id)
        control = d()["ct_controls"][test["control_id"]]
        owner = named(d(), control["owner_id"])
        due = test["evidence_due_on"]
        period = f"{long_date(test['period_from'])} to {long_date(test['period_to'])}"
        if not test["items"]:
            return measure(control["id"], control["title"], "rules silent",
                           f"The test {test['id']} of the period {period} lists no evidence item to ask {owner} for. The "
                           "rules say what is asked of an owner for each item a test lists, and say nothing of a test "
                           "that lists none.", test["id"], items=0)
        store = list(d().get("ct_evidence_store", {}).values())
        arrived, missing, sources, earlier = [], [], [], []
        for item in test["items"]:
            mine = sorted((f for f in store if f["test_id"] == test["id"] and f["item"] == item
                           and f["arrived_on"] <= today()), key=lambda f: f["arrived_on"])
            if mine:
                f = mine[0]
                arrived.append(f"{item} ({f['id']}, {f['file']}, arrived {long_date(f['arrived_on'])})")
                sources.append(f["id"])
                continue
            missing.append(item)
            other = sorted((f for f in store if f["test_id"] != test["id"] and f["item"] == item
                            and d()["ct_test_calendar"].get(f["test_id"], {}).get("control_id") == control["id"]),
                           key=lambda f: f["arrived_on"])
            if other:
                f = other[-1]
                earlier.append(f"The store holds {f['id']}, {f['file']}, for the same item, given for the test "
                               f"{f['test_id']} of another period; it does not count for this test (RX-ER-2).")
                sources.append(f["id"])
        late = days_between(due, today())
        if late == 0:
            when = f"due {long_date(due)}, the day of the review, so not yet overdue"
        elif late > 0:
            when = f"due {long_date(due)}, {plural(late, 'day')} before the review"
        else:
            when = f"due {long_date(due)}, in {plural(-late, 'day')}"
        asked = f"Requested of {owner} for the test {test['id']} of the period {period}, {when}."
        count = len(test["items"])
        source = join(sources) if sources else test["id"]
        facts = dict(items=count, arrived=len(arrived), still_to_arrive=len(missing), days_past_due=max(late, 0))
        if not missing:
            each = "The 1 item has arrived" if count == 1 else f"Each of the {count} items has arrived"
            return measure(control["id"], control["title"], "all arrived",
                           f"{asked} {each}: {'; '.join(arrived)}. The control tester accepts or queries each file "
                           "(RX-ER-4).", source, **facts)
        if arrived:
            got = (f"{len(arrived)} of the {plural(count, 'item')} {'has' if len(arrived) == 1 else 'have'} arrived: "
                   f"{'; '.join(arrived)}")
        else:
            got = "The 1 item has not arrived" if count == 1 else f"None of the {count} items has arrived"
        still = f"Still to arrive: {'; '.join(missing)}."
        extra = (" " + " ".join(earlier)) if earlier else ""
        if late <= 0:
            return measure(control["id"], control["title"], "awaiting", f"{asked} {got}. {still}{extra}", source, **facts)
        reminder = (f"Reminder draft to {owner}: for {control['id']} {control['title']}, the test {test['id']} still "
                    f"needs {join(missing)}, due on {long_date(due)}; please add "
                    f"{'the item' if len(missing) == 1 else 'the items'} to the evidence store. Not sent.")
        return measure(control["id"], control["title"], "remind", f"{asked} {got}. {still}{extra} {reminder}",
                       source, **facts)

    def whole(r: dict) -> dict:
        measures = [one(t) for t in r["tests"]]
        asked = sum(m["facts"].get("items", 0) for m in measures)
        arrived = sum(m["facts"].get("arrived", 0) for m in measures)
        reminders = sum(1 for m in measures if m["standing"] == "remind")
        first = d()["ct_test_calendar"].get(r["tests"][0]) if r["tests"] else None
        facts = [("tester", named(d(), r["tester_id"])), ("requested on", long_date(r["requested_on"]))]
        if first:
            facts.append(("period tested", f"{long_date(first['period_from'])} to {long_date(first['period_to'])}"))
        facts += [("controls in the round", str(len(measures))), ("items asked for", str(asked)),
                  ("items arrived", str(arrived)), ("reminders drafted", str(reminders) if reminders else "none"),
                  ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system sends no reminder and accepts no file: the control tester decides.")}

    @reg(app, "get", "/evidence-rounds/rules", "get_evidence_request_rules", "Get the evidence request rules",
         "Read the evidence request rules RX-ER-1 to RX-ER-4, each with its id, title and words: what a test asks for, "
         "when an item has arrived, when it is overdue, and that the control tester accepts each file. It judges no test.")
    def get_evidence_request_rules():
        return listing(list(d().get("ct_evidence_rules", {}).values()),
                       sentence="The evidence request rules are RX-ER-1 to RX-ER-4.")

    @reg(app, "get", "/test-calendar", "list_test_calendar", "List the test calendar",
         "List the tests on the test calendar: id, control_id, tester_id, the period the test covers (period_from, "
         "period_to), the evidence items its test script asks the control's owner for, and the day they are due "
         "(evidence_due_on). No filter. It reads only.")
    def list_test_calendar():
        items = list(d().get("ct_test_calendar", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'test')} {'is' if len(items) == 1 else 'are'} on the "
                                       "test calendar.")

    @reg(app, "get", "/evidence-store", "list_evidence_store", "List the files in the evidence store",
         "List the files in the evidence store: id, the test it was given for (test_id), the item it is for, the file's "
         "name, the day it arrived and who gave it (given_by). No filter. A file in the store is not accepted until the "
         "control tester accepts it. It reads only.")
    def list_evidence_store():
        items = list(d().get("ct_evidence_store", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'file')} {'is' if len(items) == 1 else 'are'} in the "
                                       "evidence store.")

    rid_p = Path(..., description="The evidence round's id, for example RXQ-1101.")

    @reg(app, "get", "/evidence-rounds/{evidence_round_id}/review", "get_evidence_round_review",
         "Get one evidence round with the whole tracker",
         "Read one evidence round whole, in one call, with the tracker worked out. First the round as opened: the tester, "
         "the day the requests were made and the tests of the round. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (tester, requested on, period tested, controls in the round, items "
         "asked for, items arrived, reminders drafted, status); and measures, one for each test in the round's order, "
         "with the control's id and title, a standing in the words of the marks (all arrived, awaiting, remind, rules "
         "silent), a sentence that gives the request made of the control's owner with its due date, each item that has "
         "arrived with its file and the day it arrived, each item still to arrive and, where an item is past its due "
         "date, the reminder drafted for the owner, and the files as the source. An item due on the day of the review "
         "is not yet overdue. A file given for another test does not count. The read sends nothing and accepts no file. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_evidence_round_review(evidence_round_id: str = rid_p):
        return whole(round_or_404(evidence_round_id))

    draft_operations(app, st, path="/evidence-rounds/{evidence_round_id}/trackers", id_name="evidence_round_id",
                     id_example="RXQ-1101", record_or_404=round_or_404, field="tracker_drafts",
                     label="evidence_request_trackers", what="evidence request tracker",
                     list_op="list_evidence_request_trackers", save_op="save_evidence_request_tracker",
                     for_whom="control tester", marks=MARKS, proposals=PROPOSALS,
                     item_words="a control of the round", model_name="EvidenceRequestTracker",
                     unchanged="The round, the test calendar and the evidence store are unchanged; no reminder is sent "
                               "and no file is accepted.")
