"""Support, part 3: the quality and knowledge desk and the help centre (customer-service/spec/03-quality-and-knowledge.md),
registered on the support app.

Conversation Review (`get_conversation_review` for one call or chat, `get_review_sample` for a week's sample), Knowledge
Gap (`get_knowledge_gaps`, by month) and Feedback Theme (`get_feedback_themes`, by month), each with the list of its
drafts and its save; and the help centre Self-Service Answer reads (`search_help_articles`, `get_help_article`). A
reviewed conversation is given without its adviser, and no answer here names one. A comment is given with every name,
email address and phone number removed. Nothing here publishes, scores, contacts or logs anything.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .support_contacts import commitment_rows, identity_row, money_row
from .support_shared import (SetReply, article_current, case_operations, found, join, long_date, measure,
                             month_end, month_ended, month_label, offset, one, percent, period_operations, plural,
                             previous_month, proposal_of, read_month, upper, week_start, words)

SILENT, DISAGREE, CP = "rules silent", "disagree", "control point"


def topic_title(d: dict, tid: str | None) -> str:
    return d.get("su_topics", {}).get(tid or "", {}).get("title", "no topic")


# ================================================================ Conversation Review
QR_MARKS = ("met", "not met", "does not apply", "gaps found", "no gap", "control point", "disagree", "rules silent")
QR_PROPOSALS = ("for the quality lead: no gap found", "for the quality lead: process gaps to note",
                "for the quality lead, a control point first", "for the quality lead, the records disagree",
                "for the quality lead, the rules do not cover it")
STEPS = [("QR-1", "Identity"), ("QR-2", "Reason"), ("QR-3", "Articles"), ("QR-4", "Commitment"), ("QR-5", "Money or goods"),
         ("QR-6", "Hold"), ("QR-7", "Ticket id")]


def conversation_of(d: dict, ident) -> dict:
    rid = upper(ident)
    rec = d.get("su_chats" if rid.startswith("CHT-") else "su_calls", {}).get(rid)
    if rec is None:
        raise HTTPException(404, f"No call or chat with id {rid}. The support system holds no conversation with that id. "
                                 "Nothing else was looked up and nothing was saved.")
    return rec


# Who handled the conversation: the adviser, and what a named door may have written about who holds it since.
NAMES_THE_ADVISER = ("adviser_id", "owner_id", "team", "history")


def without_adviser(d: dict, conv: dict) -> dict:
    return {k: v for k, v in conv.items() if k not in NAMES_THE_ADVISER and not k.startswith("drafts_")}


def review_rows(d: dict, conv: dict, today: str) -> list[dict]:
    rows = [identity_row(conv, "QR-1")]
    rows.append(measure("Reason", "QR-2", "met" if conv.get("wrap_up") else "not met",
                        f"Wrap-up code: {conv['wrap_up']}." if conv.get("wrap_up") else "No wrap-up code recorded.",
                        "su_calls"))
    sent = conv.get("articles_sent", [])
    if not sent:
        rows.append(measure("Articles", "QR-3", "does not apply", "No help article was sent.", "su_articles"))
    else:
        parts, bad = [], False
        for aid in sent:
            a = d.get("su_articles", {}).get(aid)
            ok, days = article_current(a, today) if a else (False, None)
            bad = bad or not ok
            parts.append(f"{aid} reviewed {long_date(a['reviewed_on'])}, {plural(days, 'day')} before, "
                         f"{'current' if ok else 'not current'}" if a else f"{aid} not held")
        rows.append(measure("Articles", "QR-3", "not met" if bad else "met", "; ".join(parts) + ".", "su_articles"))
    rows += commitment_rows(d, conv, "QR-4")
    rows.append(money_row(d, conv, "QR-5"))
    if conv["channel"] == "chat":
        rows.append(measure("Hold", "QR-6", "does not apply", "A chat has no hold.", "events"))
    else:
        starts = [e["at_second"] for e in conv["events"] if e["kind"] == "hold started"]
        ends = [e["at_second"] for e in conv["events"] if e["kind"] == "hold ended"]
        holds = [b - a for a, b in zip(starts, ends)]
        if not holds:
            rows.append(measure("Hold", "QR-6", "does not apply", "No hold.", "events"))
        else:
            long_ = [h for h in holds if h > 180]
            rows.append(measure("Hold", "QR-6", "not met" if long_ else "met", "; ".join(
                f"a hold of {h} seconds" + (", exactly the limit" if h == 180 else (", above 180" if h > 180 else ""))
                for h in holds) + ".", "events", holds=holds))
    tid = conv.get("ticket_id")
    tk = d.get("su_tickets", {}).get(tid or "")
    if not tid:
        rows.append(measure("Ticket id", "QR-7", "does not apply", "No ticket is linked.", "su_tickets"))
    else:
        said = next((x for x in conv["lines"] if x["speaker"] == "adviser" and tid in x["text"]), None)
        rows.append(measure("Ticket id", "QR-7", "met" if said else "not met",
                            f"{tid} given at {offset(said['at_second'])}." if said else f"{tid} was not given to the customer.",
                            "lines"))
    if tk:
        if conv.get("wrap_up") == "resolved" and tk.get("state") in ("new", "open", "waiting on us", "pending customer"):
            rows.append(measure("Outcome", "QR-8", DISAGREE, f"By the wrap-up code, resolved; by {tid}, {tk['state']}. "
                                "Neither is chosen.", "su_tickets"))
        else:
            rows.append(measure("Outcome", "QR-8", "met", f"Wrap-up code {conv.get('wrap_up')}; {tid} {tk['state']}.",
                                "su_tickets"))
    if conv.get("asked_not_to_keep"):
        rows.append(measure("Kept", "QR-9", SILENT, "The customer asked that the conversation not be kept. The rules hold "
                            "nothing on reviewing it.", "su_calls"))
    return rows


def conversation_check(d: dict, conv: dict, today: str) -> dict:
    rows = review_rows(d, conv, today)
    prop = proposal_of(rows, [((SILENT,), QR_PROPOSALS[4]), ((DISAGREE,), QR_PROPOSALS[3]), ((CP,), QR_PROPOSALS[2]),
                              (("not met",), QR_PROPOSALS[1])], QR_PROPOSALS[0])
    return {"topic": topic_title(d, conv.get("topic_id")), "channel": conv["channel"], "rows": rows, "proposal": prop}


def resolve_week(d: dict, value, today: str):
    start = week_start(value, today)
    end = (date.fromisoformat(start) + timedelta(days=6)).isoformat()
    label = f"the week of {long_date(start)}"
    if end >= today:
        raise SetReply(label, f"The week of {long_date(start)} ends on {long_date(end)}. Its sample is reviewed once it "
                              "has ended.")
    key = f"SMP-{start}"
    rec = d.get("su_review_samples", {}).get(key)
    if rec is None:
        raise HTTPException(404, f"No review sample with id {key}. The support system holds no sample for {label}. Nothing "
                                 "else was looked up and nothing was saved.")
    return key, label, rec


def sample_check(d: dict, key: str, rec: dict, today: str) -> dict:
    convs = []
    for cid in rec["conversations"]:
        c = d.get("su_chats" if cid.startswith("CHT-") else "su_calls", {}).get(cid)
        if c:
            convs.append((c, review_rows(d, c, today)))
    rows, by_topic = [], {}
    for rule, name in STEPS:
        gaps = [(c, r) for c, rs in convs for r in rs if r["rule"] == rule and r["standing"] == "not met"]
        for c, _ in gaps:
            t = topic_title(d, c.get("topic_id"))
            by_topic[t] = by_topic.get(t, 0) + 1
        rows.append(measure(f"{rule} {name}", rule, "gaps found" if gaps else "no gap",
                            (f"{plural(len(gaps), 'gap')} in {plural(len(convs), 'conversation')}: " +
                             "; ".join(f"{c['id']} ({topic_title(d, c.get('topic_id'))})" for c, _ in gaps) + "."
                             if gaps else f"No gap in {plural(len(convs), 'conversation')}."), "su_review_samples",
                            gaps=len(gaps)))
    for mark in (CP, DISAGREE, SILENT):
        for c, rs in convs:
            hit = [r for r in rs if r["standing"] == mark]
            if hit:
                rows.append(measure(c["id"], hit[0]["rule"], mark, f"{c['id']} ({topic_title(d, c.get('topic_id'))}): "
                                    f"{hit[0]['item']}: {hit[0]['sentence']}", "su_review_samples"))
    marks = [r["standing"] for r in rows]
    prop = (QR_PROPOSALS[2] if CP in marks else QR_PROPOSALS[1] if "gaps found" in marks else QR_PROPOSALS[0])
    return {"conversations": [c["id"] for c, _ in convs], "gaps_by_topic": by_topic, "rows": rows, "proposal": prop}


# ================================================================ Knowledge Gap
KG_MARKS = ("listed", "gap", "below the threshold", "review due", "draft held", "disagree", "rules silent")
KG_PROPOSALS = ("for the knowledge base owner: gaps to write", "for the knowledge base owner: articles to review",
                "no gap found", "for the knowledge base owner, the records disagree",
                "for the knowledge base owner, the rules do not cover it")


def resolve_month(kind: str, prefix: str):
    def resolve(d: dict, value, today: str):
        period = read_month(value, today)
        label = month_label(period)
        if not month_ended(period, today):
            raise SetReply(label, f"{label} ends on {long_date(month_end(period))}; its {kind} are listed once it has ended.")
        return f"{prefix}-{period}", label, period
    return resolve


def in_month(iso: str, period: str) -> bool:
    return iso[:7] == period


def coded_contacts(d: dict, period: str) -> list[tuple[str, str, str]]:
    out = []
    for name, field in (("su_emails", "received_at"), ("su_chats", "started_at"), ("su_calls", "started_at"),
                        ("su_tickets", "opened_at")):
        for x in d.get(name, {}).values():
            if x.get("topic_id") and in_month(x[field], period):
                out.append((x[field], x["id"], x["topic_id"]))
    return sorted(out)


def knowledge_check(d: dict, key: str, period: str, today: str) -> dict:
    contacts = coded_contacts(d, period)
    by_topic: dict = {}
    for at, cid, tid in contacts:
        by_topic.setdefault(tid, []).append(cid)
    arts = list(d.get("su_articles", {}).values())
    answered, rows = [], []
    for tid in sorted(by_topic, key=lambda x: int(x.split("-")[1])):
        ids = by_topic[tid]
        n = len(ids)
        title = topic_title(d, tid)
        examples = ids[:3]
        covering = sorted((a for a in arts if tid in a.get("topics", [])), key=lambda a: int(a["id"].split("-")[1]))
        published = [a for a in covering if a.get("published")]
        drafts = [a for a in covering if not a.get("published")]
        head = f"{tid} {title}"
        if tid == "TP-20":
            rows.append(measure(head, "KG-6", SILENT, f"{plural(n, 'contact')} coded Other ({join(examples)}). The rules "
                                "hold nothing on them.", "su_topics", count=n))
            continue
        if not published:
            if drafts:
                rows.append(measure(head, "KG-4", "draft held", f"{plural(n, 'contact')}; covered only by "
                                    f"{join(a['id'] for a in drafts)}, a draft not published. Examples: {join(examples)}.",
                                    "su_articles", count=n))
            elif n >= 3:
                rows.append(measure(head, "KG-1", "gap", f"{plural(n, 'contact')}" + (", exactly the threshold" if n == 3
                                    else "") + f"; no published article covers it. Examples: {join(examples)}.",
                                    "su_articles", count=n, examples=examples))
            else:
                rows.append(measure(head, "KG-1", "below the threshold", f"{plural(n, 'contact')}, below 3; no published "
                                    f"article covers it. Examples: {join(examples)}.", "su_articles", count=n))
            continue
        figures: dict = {}
        for a in published:
            for f in a.get("figures", []):
                figures.setdefault(f["what"], []).append((a["id"], f["figure"]))
        clash = {w: v for w, v in figures.items() if len({fig for _, fig in v}) > 1}
        if clash:
            what, v = next(iter(clash.items()))
            rows.append(measure(head, "KG-5", DISAGREE, f"{plural(n, 'contact')}. On the {what}: " +
                                "; ".join(f"by {aid}, {fig}" for aid, fig in v) + ". Neither is chosen.", "su_articles",
                                count=n))
            continue
        old = [(a, article_current(a, today)[1]) for a in published if not article_current(a, today)[0]]
        if old:
            rows.append(measure(head, "KG-3", "review due", f"{plural(n, 'contact')}; " + "; ".join(
                f"{a['id']} last reviewed {long_date(a['reviewed_on'])}, {plural(days, 'day')} before, more than 365"
                for a, days in old) + ".", "su_articles", count=n))
            continue
        answered.append(f"{tid} {plural(n, 'contact')} ({join(a['id'] for a in published)})")
    rows.insert(0, measure("Topics answered", "KG-7", "listed", (f"{plural(len(answered), 'topic')} answered by a current "
                           "article: " + "; ".join(answered) + "." if answered else "No topic asked was answered by a "
                           "current article."), "su_articles"))
    prop = proposal_of(rows, [((SILENT,), KG_PROPOSALS[4]), ((DISAGREE,), KG_PROPOSALS[3]), (("gap",), KG_PROPOSALS[0]),
                              (("review due", "draft held"), KG_PROPOSALS[1])], KG_PROPOSALS[2])
    return {"month": month_label(period), "contacts_coded": len(contacts),
            "by_topic": {t: len(v) for t, v in by_topic.items()}, "rows": rows, "proposal": prop}


# ================================================================ Feedback Theme
FB_MARKS = ("reported", "moved", "below the threshold", "listed", "for complaints", "rules silent")
FB_PROPOSALS = ("for the customer service lead: themes ready",
                "for the customer service lead: a comment for the complaints handler first",
                "for the customer service lead, the rules do not cover it")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE_RE = re.compile(r"\+?\b\d[\d ]{7,}\d\b")


def without_names(d: dict, text: str) -> tuple[str, bool]:
    out = EMAIL_RE.sub("[removed]", text)
    out = PHONE_RE.sub("[removed]", out)
    people = [x["name"] for x in d.get("su_contacts", {}).values()] + [x["name"] for x in d.get("rg_employees", {}).values()]
    for name in sorted(people, key=len, reverse=True):
        out = re.sub(rf"\b{re.escape(name)}\b", "[name removed]", out)
    for name in people:
        first = name.split()[0]
        if len(first) > 2:
            out = re.sub(rf"\b{re.escape(first)}\b", "[name removed]", out)
    return out, out != text


def avg2(scores: list[int]):
    if not scores:
        return None
    return float((Decimal(sum(scores)) / Decimal(len(scores))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def month_comments(d: dict, period: str) -> list[dict]:
    return sorted((x for x in d.get("su_feedback", {}).values() if in_month(x["received_on"], period)), key=lambda x: x["id"])


def themes_of(d: dict, comment: dict) -> list[str]:
    have = set(words(comment["text"]))
    return [t["id"] for t in sorted(d.get("su_feedback_themes", {}).values(), key=lambda t: t["id"])
            if have & set(t["words"])]


def feedback_check(d: dict, key: str, period: str, today: str) -> dict:
    comments = month_comments(d, period)
    english = [x for x in comments if x["language"] == "English"]
    others = [x for x in comments if x["language"] != "English"]
    before = [x for x in month_comments(d, previous_month(period)) if x["language"] == "English"]
    shown = []
    for x in english:
        clean, removed = without_names(d, x["text"])
        shown.append({"id": x["id"], "score": x["score"], "text_without_names": clean, "themes": themes_of(d, x),
                      "something_removed": removed})
    rows = []
    for t in sorted(d.get("su_feedback_themes", {}).values(), key=lambda t: t["id"]):
        mine = [x for x in shown if t["id"] in x["themes"]]
        prev = [x for x in before if t["id"] in themes_of(d, x)]
        n, share, avg = len(mine), percent(len(mine), len(english)), avg2([x["score"] for x in mine])
        p_avg = avg2([x["score"] for x in prev])
        moved = n >= 5 and avg is not None and p_avg is not None and abs(Decimal(str(avg)) - Decimal(str(p_avg))) >= 1
        if n >= 5:
            mark = "moved" if moved else "reported"
        else:
            mark = "below the threshold"
        change = (f"; {month_label(previous_month(period))} {plural(len(prev), 'comment')}" +
                  (f", average {p_avg:.2f}" if p_avg is not None else ", average cannot be told"))
        moved_words = ""
        if moved:
            moved_words = f"; the average {'fell' if avg < p_avg else 'rose'} by {abs(avg - p_avg):.2f}, 1.00 or more"
        rows.append(measure(f"{t['id']} {t['name']}", "FB-2" if n < 5 else "FB-3", mark,
                            f"{plural(n, 'comment')}" + (", exactly 5" if n == 5 else "") +
                            (f", {share:.1f}% of {len(english)}, average {avg:.2f}" if n else "") + change + moved_words +
                            (f". Examples: {join(x['id'] for x in mine[:2])}." if mine else "."), "su_feedback",
                            count=n, share=share, average=avg, previous_count=len(prev), previous_average=p_avg))
    none_ = [x for x in shown if not x["themes"]]
    if none_:
        rows.append(measure("No theme", "FB-1", "listed", f"{plural(len(none_), 'comment')} in no theme: "
                            f"{join(x['id'] for x in none_)}.", "su_feedback"))
    removed = [x for x in shown if x["something_removed"]]
    if removed:
        rows.append(measure("Names removed", "FB-4", "listed", f"A name, an email address or a phone number removed from "
                            f"{plural(len(removed), 'comment')}: {join(x['id'] for x in removed)}.", "su_feedback"))
    for x in shown:
        if re.search(r"\bcomplain(?:t|ts|ing)?\b", x["text_without_names"].lower()):
            rows.append(measure(f"For complaints, {x['id']}", "FB-5", "for complaints", f"{x['id']}, score {x['score']}: "
                                f"\"{x['text_without_names']}\" It is named for the complaints handler and still counts in "
                                "its themes.", "su_feedback"))
    if others:
        rows.append(measure("Not in English", "FB-6", SILENT, f"{plural(len(others), 'comment')} not in English: "
                            f"{join(x['id'] for x in others)}; counted apart, in no theme. The rules hold nothing on it.",
                            "su_feedback"))
    prop = proposal_of(rows, [((SILENT,), FB_PROPOSALS[2]), (("for complaints",), FB_PROPOSALS[1])], FB_PROPOSALS[0])
    return {"month": month_label(period), "comments": len(comments), "comments_in_english": len(english),
            "comments_shown": shown, "rows": rows, "proposal": prop}


# ================================================================ registering
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def number(aid: str) -> int:
        return int(aid.split("-")[1])

    @reg(app, "get", "/help-articles", "search_help_articles", "Search the help centre",
         "Search the published help centre articles of the company, KB-1 to KB-40 (ordering, delivery days, part and short "
         "deliveries, how quickly the company replies, returns, refunds, warranty, faulty goods, invoices, payments, credit "
         "notes, installation, commissioning, maintenance, emergency callouts, complaints and the referral, account "
         "contacts, card details). Each article found comes with its id, title, whole text, written_in_full (false for an "
         "article held by its title only, which answers nothing), the service rules it restates word for word, and "
         "words_matched. The words match any word, never all of them, over the id, the title and the text; articles holding "
         "more of the words come first, then in order of their number. With no words every published article is listed in "
         "order. A draft not published is never listed. The help centre is the only source: where it is silent the search "
         "finds nothing that answers, and where two articles give different figures both are returned as written. It reads "
         "only, and reads no customer's account, order, ticket, refund or complaint.")
    def search_help_articles(q: str | None = Query(None, description="Words to look for, for example return window. Any "
                                                                      "word matches. Leave empty to list every article.")):
        want = set(words(q or ""))
        out = []
        for a in sorted(d().get("su_articles", {}).values(), key=lambda a: number(a["id"])):
            if not a.get("published"):
                continue
            hits = want & set(words(" ".join([a["id"], a["title"], a["text"]])))
            if not want or hits:
                out.append({k: a[k] for k in ("id", "title", "text", "written_in_full", "restates")} |
                           {"words_matched": len(hits)})
        if want:
            out.sort(key=lambda a: (-a["words_matched"], number(a["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every published article"
        return listing(out, sentence=(f"Looked for: {looked}. Found {plural(len(out), 'article')}." if out else
                                      f"Looked for: {looked}. No published article of the help centre matches."))

    @reg(app, "get", "/help-articles/{article_id}", "get_help_article", "Get one help centre article",
         "Read one published help centre article: its id (KB-1 to KB-40), title, whole text, written_in_full and the rules "
         "it restates word for word (for example KB-12 restates RF-2, RF-5 and RF-6). An id not held, or an article held "
         "only as a draft not published, answers 404 with the id written out. It reads only.")
    def get_help_article(article_id: str = Path(..., description="The article's id, for example KB-12.")):
        aid = upper(article_id)
        a = d().get("su_articles", {}).get(aid)
        if a is None or not a.get("published"):
            raise HTTPException(404, f"No published help centre article with id {aid}. The help centre publishes KB-1 to "
                                     "KB-40 except a draft not yet published.")
        return {k: a[k] for k in ("id", "title", "text", "written_in_full", "restates")}

    def find_conv(dd, ident, today):
        return conversation_of(dd, ident)

    case_operations(
        app, ctx, base="/conversations", param="conversation_id", example="CHT-4401", what="conversation", find=find_conv,
        check=conversation_check, drafts=("drafts_conversation_review", "conversation reviews"),
        name="ConversationReview", name_field="step",
        name_help="The step, as the system names it (Identity, Reason, Articles, Commitment, line 5, Money or goods, Hold, "
                  "Ticket id, Outcome, Kept).",
        marks=QR_MARKS, proposals=QR_PROPOSALS,
        ops=("get_conversation_review", "list_conversation_reviews", "save_conversation_review"),
        read_path="review", drafts_path="reviews", shown=without_adviser,
        read_help=("Read a call (CALL-) or a chat (CHT-) without its adviser, with every step of the quality checklist worked "
                   "out (QR-1 to QR-9): the identity check before the first account detail, the wrap-up code, each help "
                   "article sent and whether it is current, each commitment and its follow-up, a refund, credit or "
                   "replacement promised and its record, each hold on a call (180 seconds at most), whether the ticket's id "
                   "was given, the wrap-up code against the ticket's state, and a request that the conversation not be kept. "
                   "Under added_by_the_company: rule_measures, then proposal_the_rules_give. No adviser is named."),
        save_help=("Save the conversation review as a draft for the quality and training lead: the rows, the proposal and a "
                   "summary. It names no adviser and scores no one."),
        decider="The quality and training lead decides what to teach; no adviser is scored or named.")

    period_operations(
        app, ctx, base="/review-samples", param="week", what="weekly review sample",
        param_help="The week, as the date of its first day (2026-11-23 or 23 Nov 2026) or SMP-2026-11-23; empty, today or a "
                   "hyphen reads the last week ended.",
        resolve=resolve_week, check=sample_check, set_name="su_review_reviews", name="ReviewSample", name_field="step",
        name_help="The step or conversation, as the system names it (QR-1 Identity, QR-6 Hold, a conversation id).",
        marks=QR_MARKS, proposals=QR_PROPOSALS, ops=("get_review_sample", "list_review_sample_drafts", "save_review_sample"),
        read_help=("Read a week's review sample with the gaps counted by step (QR-1 to QR-7) and by topic, each gap naming its "
                   "conversation and topic, and a row of its own for a conversation with a control point, a disagreement or "
                   "one the rules do not cover. No adviser is named. A week not ended answers 200 with the set sentence; a "
                   "week with no sample answers 404."),
        save_help=("Save the week's review as a draft for the quality and training lead, kept as SMP-<week>. It names no "
                   "adviser."),
        decider="The quality and training lead decides what to teach; no adviser is scored or named.")

    period_operations(
        app, ctx, base="/knowledge-gaps", param="month", what="knowledge gap list",
        param_help="The month, as 2026-10 or October 2026; empty, today or a hyphen reads the last month ended.",
        resolve=resolve_month("gaps", "KGL"), check=knowledge_check, set_name="su_knowledge_gap_lists", name="KnowledgeGaps",
        name_field="topic", name_help="The topic, as the system names it (Topics answered, or TP-12 Pressure testing "
        "press-fit joints).", marks=KG_MARKS, proposals=KG_PROPOSALS,
        ops=("get_knowledge_gaps", "list_knowledge_gap_drafts", "save_knowledge_gaps"),
        read_help=("Read a month's knowledge gaps with every rule worked out (KG-1 to KG-9): each topic coded on the month's "
                   "emails, chats, calls and tickets with its count, its covering articles with their review dates and "
                   "published state, up to three example contacts, the figures two articles state differently, and contacts "
                   "coded Other. A gap is 3 or more contacts with no published article. A month not ended answers 200 with "
                   "the set sentence."),
        save_help="Save the knowledge gap list as a draft for the knowledge base owner, kept as KGL-<month>. Nothing is "
                  "written or published.",
        decider="The knowledge base owner decides which articles to write or review.")

    period_operations(
        app, ctx, base="/feedback-themes", param="month", what="feedback theme list",
        param_help="The month, as 2026-10 or October 2026; empty, today or a hyphen reads the last month ended.",
        resolve=resolve_month("themes", "FTH"), check=feedback_check, set_name="su_feedback_theme_lists",
        name="FeedbackThemes", name_field="theme", name_help="The theme or row, as the system names it (FT-1 delivery timing, "
        "No theme, Names removed, For complaints, FBK-0000, Not in English).", marks=FB_MARKS, proposals=FB_PROPOSALS,
        ops=("get_feedback_themes", "list_feedback_theme_drafts", "save_feedback_themes"),
        read_help=("Read a month's survey comments grouped into the company's themes, with every rule worked out (FB-1 to "
                   "FB-9): each comment with every name, email address and phone number removed and its themes; each theme's "
                   "count, share of the month's comments in English, average score and the month before's (moved when the "
                   "average changed by 1.00 or more); comments in no theme; comments for the complaints handler; and comments "
                   "not in English. A month not ended answers 200 with the set sentence."),
        save_help="Save the feedback themes as a draft for the customer service lead, kept as FTH-<month>. No customer is "
                  "contacted and no complaint is logged.",
        decider="The customer service lead decides what to share; the complaints handler decides any complaint.")
