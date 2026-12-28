"""ERP, the planning run exceptions (Material Planning Exception Review), against the rules SY-1 to SY-5. Registered on
the ERP app by erp.build.

For a planning run the system works out, from its exception messages, the orders they name and the stock of each item,
one row for each message, grouped by item, with whether it still stands and the figures behind it, each with a standing
in the words of the marks, and the proposal the rules give. The review firms, moves and
cancels no order: that is in systems/erp_decisions.py.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, plural, register_check

SY_MARKS = ("pull in", "push out", "cancel", "past due", "settled", "cannot tell", "none")
SY_ACT = "for the production planner, actions to confirm"
SY_MISSING = "for the production planner, cannot tell: records missing"
SY_NOTHING = "for the production planner, nothing left to act on"
SY_PROPOSALS = (SY_ACT, SY_MISSING, SY_NOTHING)
ACTION = {"reschedule in": "pull in", "reschedule out": "push out", "cancel": "cancel", "past due": "past due"}


def message_standing(kind, order, today, from_day, stock_held) -> str:
    """SY-2 and SY-3: the standing of one message."""
    if order is None or not stock_held:
        return "cannot tell"
    if order["status"] != "open":
        return "settled"
    if kind in ("reschedule in", "reschedule out"):
        return ACTION[kind] if order["due"] == from_day else "settled"
    if kind == "past due":
        return "past due" if order["due"] < today else "settled"
    return "cancel"


def exceptions_of(d: dict, run: dict, today: str) -> dict:
    msgs = sorted((d.get("erp_exception_messages", {}).get(m) for m in run["message_ids"]),
                  key=lambda m: (m["item_id"], m["id"]))
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}
    pos = d.get("erp_purchase_orders", {})
    rows: list[dict] = []
    for m in msgs:
        o = pos.get(m["order_id"])
        s = stock.get(m["item_id"])
        standing = message_standing(m["kind"], o, today, m["from_day"], s is not None)
        head = f"{m['id']} {m['kind']} {m['order_id']}, {m['quantity']} of {who(d, m['item_id'])}"
        if m["kind"] in ("reschedule in", "reschedule out"):
            head += f", from {long_date(m['from_day'])} to {long_date(m['to_day'])}"
        if o is None:
            s_ = f"{head}: the ERP holds no order {m['order_id']}, so the message cannot be told."
        elif s is None:
            s_ = f"{head}: the ERP holds no stock record for {m['item_id']}, so the figures cannot be told."
        elif standing == "settled":
            why = (f"the order is {o['status']}" if o["status"] != "open" else
                   f"the order is now due {long_date(o['due'])}" if m["kind"] != "past due" else
                   f"the order is due {long_date(o['due'])}, {'the' if o['due'] == today else 'after the'} company date, so "
                   "not past due")
            s_ = f"{head}: settled, {why}."
        else:
            others = sorted((p for p in pos.values() if p["item_id"] == m["item_id"] and p["status"] == "open"
                             and p["id"] != o["id"]), key=lambda p: (p["due"], p["id"]))
            other_words = ("; other open orders: " + ", ".join(f"{p['id']} {p['quantity']} due {long_date(p['due'])}"
                                                               for p in others)) if others else "; no other open order"
            due_words = f"due {long_date(o['due'])}" + (", before the company date" if standing == "past due" else "")
            s_ = (f"{head}: stands, {due_words}; {s['on_hand']} on hand, {s['allocated']} allocated{other_words}.")
        rows.append(measure(f"message {m['id']}", "SY-2" if m["kind"] != "past due" else "SY-3", standing, s_, m["order_id"],
                            kind=m["kind"], order_held=o is not None, stock_held=s is not None,
                            order_status=o["status"] if o else None, order_due=o["due"] if o else None,
                            from_day=m["from_day"], item_id=m["item_id"]))
    if not rows:
        rows.append(measure("messages", "SY-1", "none", f"The run {run['id']} holds no exception message.", run["id"], count=0))
    marks = [x["standing"] for x in rows]
    proposal = (SY_ACT if any(k in marks for k in ("pull in", "push out", "cancel", "past due")) else
                SY_MISSING if "cannot tell" in marks else SY_NOTHING)
    items = sorted({m["item_id"] for m in msgs})
    return {
        "company_date": today,
        "headline": (f"{run['id']}, the planning run of {long_date(run['run_on'])} for {who(d, run['planner_id'])} at "
                     f"{who(d, run['plant_id'])}: {plural(len(msgs), 'exception message')} on {plural(len(items), 'item')}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The production planner {who(d, run['planner_id'])} firms, moves or cancels orders.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/sy-rules", "get_exception_rules", "Get the planning exception rules SY-1 to SY-5",
         "Read the rules of a review of a planning run's exception messages, SY-1 to SY-5, each with its id, title and "
         "words: the messages of a run, still standing, past due, the figures behind it and the proposal. It judges no "
         "message.")
    def get_exception_rules():
        return listing(list(d().get("erp_sy_rules", {}).values()), sentence="The exception rules are SY-1 to SY-5.")

    @reg(app, "get", "/exception-messages", "list_exception_messages", "List the planning run exception messages",
         "List the exception messages as held: id, run_id, item_id, order_id, kind (reschedule in, reschedule out, cancel, "
         "past due), from_day, to_day and quantity, and action_taken (the action, the order as it was and as it is, by whom and "
         "when) on a message acted on through act_on_exception_message. It reads only.")
    def list_exception_messages():
        items = list(d().get("erp_exception_messages", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'exception message')}.")

    models = draft_models(
        "ExceptionReview", SY_MARKS, SY_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: message PEX-0000.",
        rule_example="SY-2", source_help="The record the fact comes from, by id: the order the message names.",
        proposal_help="The first that applies: " + "; ".join(SY_PROPOSALS) + ".",
        summary_help="The few lines of summary for the production planner. May be left empty.")
    register_check(
        app, ctx, path="planning-runs/{id}", param="run_id", param_help="The planning run's id, for example MPR-7701.",
        kind="planning run", holder="ERP", lookup=lambda x: d().get("erp_planning_runs", {}).get(x),
        whole=lambda r: exceptions_of(d(), r, today()), draft_field="review_drafts", draft_label="exception_reviews",
        draft_path="exception-reviews", models=models,
        get_op=("get_planning_run", "Get one planning run as held",
                "Read one planning run as held: id, run_on, planner_id, plant_id and message_ids. Nothing is worked out "
                "here. Saved reviews are not part of this read: drafts_on_file only counts them. An id the ERP does not "
                "hold answers 404 with the id written out."),
        case_op=("get_exception_review", "Get one planning run with its exceptions worked out",
                 "Read one planning run whole, in one call. First the run as held. Then, under added_by_the_company: the "
                 "headline sentence; check_rows: each exception message grouped by item, with whether it still stands "
                 "(SY-2, SY-3) and the figures behind it, on hand, allocated and the other open orders (SY-4), each with "
                 "the rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and "
                 "the sentence on who decides. It moves nothing. An id the ERP does not hold answers 404 with the id "
                 "written out."),
        list_op=("list_exception_reviews", "List the reviews saved on a planning run",
                 "Read every review saved on one planning run, oldest first, each with its version number, who wrote it "
                 "and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says "
                 "so."),
        save_op=("save_exception_review", "Save a planning exception review for the production planner (draft)",
                 "Save the review of one planning run: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(SY_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: no order is firmed, moved or cancelled. Refused with 422, and nothing saved, "
                 "when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No order is firmed, moved or cancelled.")
