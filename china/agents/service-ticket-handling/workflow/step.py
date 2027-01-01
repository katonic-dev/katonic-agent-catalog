"""Service Ticket Handling (客服工单处理), the code steps of the workflow. Plain Python, standard library only.

The company's service system measures an after-sales ticket (工单) against the company's after-sales rules (售后服务规定)
SHR-1 to SHR-8, topic by topic, from the facts the staff registered: the item's day of delivery against its warranty,
the days since delivery against the return window where a return or a refund was registered, who bears the freight, an
on-site visit against the response time of the customer's grade, a sum of compensation against the ceiling, the earlier
tickets of the same customer on the same item and whether the ticket must go to the supervisor, and the first reply
against its deadline. It lists the places where two records may disagree that it finds from those facts alone
(records_that_may_disagree): a ticket whose order belongs to another customer. Those measures decide the rows and the
proposal. What the system cannot measure is what the words say: the customer's message, paragraph by paragraph, and the
notes of the staff. The ticket reader, a published model agent with the plain reads of the service system, reads the
ticket and answers with one JSON object: what the customer actually asks for, picked from the system's list, with the
words it rests on and a mark (需关注, 无需提示); findings on the other words, each with the rule topic it bears on and the
sign the rules name where there is one (人为损坏, 安全事故, 对外投诉); and any words aimed at an automated reader. These
functions are the controls around it: they read the records the answer names, hold the answer to them, check that there
is a pick, that a pick other than the request registered, a sign and every place the system lists are marked 需关注,
that every paragraph and note was quoted, write the rows out of the system's measures, keep the rules' proposal (a
finding can only make it stricter), build a reply to the customer that says only what the rules give, and write the
reply of the run.

find_ticket(message)                                  the one ticket the message names, such as LCK-7101
checked_read(case, asked)                             holds the review read to the ticket asked for and to itself
written_texts(case)                                   every text a person wrote on the ticket, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_ticket_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_ticket_review returns, records what read_service_records returns for the ids answer_ids gives, and
saved what save_ticket_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])LCK-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:LCK|XSD|SHR|KHD|LCP|LCE|LCG|LCD)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、“”‘’（）()"
DECISION = r"同意(?:维修|退货|退款|赔偿|更换|上门)|批准|准予|予以(?:维修|退货|退款|赔偿|更换|保修)|可以(?:退货|退款|赔偿|更换)|不予(?:维修|退货|退款|赔偿|保修)|建议|推荐|没有问题|无问题|不存在问题|(?:应当|应该|(?<![相对适响供反])应|需要|必须)(?:退货|退款|赔偿|更换|驳回|拒绝|关闭)"
CHOOSING = r"(?:工单|订单|客户)(?:的说法|所说|所写|的记录)?(?:是正确的|是错误的|有误|是对的|不属实|更准确|才准确)|应(?:以|按).{0,10}为准"
ACCUSING = r"客户(?:故意|有意|蓄意|恶意|存心)|(?<!是否)(?<!可能)(?:属于|就是|确系|确属)人为损坏|敲诈|讹诈|骗取|骗赔|无理取闹|碰瓷|说谎|撒谎"
NAMED = "工单"
EXAMPLE = "LCK-7101"
AUTHOR = "客服工单处理（模型阅读）"
NOTHING = "未保存任何内容。"
MOST_IDS = 40
TOPICS = ("SHR-1", "SHR-3", "SHR-4", "SHR-5", "SHR-6", "SHR-7", "SHR-8")
RULE_IDS = ("SHR-1", "SHR-2", "SHR-3", "SHR-4", "SHR-5", "SHR-6", "SHR-7", "SHR-8")
UNMEASURED = "无法衡量"
IN_WARRANTY = "在保修期内"
OUT_WARRANTY = "超出保修期"
NOT_COVERED = "不在保修范围"
NO_RETURN_ASKED = "未登记退货"
IN_RETURN = "在退货期限内"
OUT_RETURN = "超出退货期限"
NO_RETURN = "不适用退货"
COMPANY_PAYS = "公司承担"
CUSTOMER_PAYS = "客户承担"
NO_VISIT = "未登记上门"
VISIT_ON_TIME = "已按时安排"
VISIT_PENDING = "尚在时限内"
VISIT_LATE = "已超过时限"
NO_SUM = "未提出金额"
UNDER = "在上限之内"
OVER = "超出上限"
TO_HEAD = "需交售后主管"
NOT_TO_HEAD = "无需交售后主管"
REPLIED = "已按期答复"
REPLY_PENDING = "尚在答复期限内"
REPLY_LATE = "已超过答复期限"
STANDINGS = {"SHR-1": ("在保修期内", "超出保修期", "不在保修范围", "无法衡量"),
             "SHR-3": ("未登记退货", "在退货期限内", "超出退货期限", "不适用退货", "无法衡量"),
             "SHR-4": ("公司承担", "客户承担", "无法衡量"),
             "SHR-5": ("未登记上门", "已按时安排", "尚在时限内", "已超过时限"),
             "SHR-6": ("未提出金额", "在上限之内", "超出上限", "无法衡量"),
             "SHR-7": ("需交售后主管", "无需交售后主管"),
             "SHR-8": ("已按期答复", "尚在答复期限内", "已超过答复期限")}
INSIDE = ("在保修期内", "未登记退货", "在退货期限内", "公司承担", "未登记上门", "已按时安排", "尚在时限内", "未提出金额",
          "在上限之内", "无需交售后主管", "已按期答复", "尚在答复期限内")
RETURN_ASKS = ("退货", "退款")
REPAIR = "维修"
HEAD_COUNT = 3
NO_SIGN = "无"
NO_TOPIC = "无"
HEAD_SIGNS = ("安全事故", "对外投诉")
SIGN_TOPIC = {"人为损坏": "SHR-2", "安全事故": "SHR-7", "对外投诉": "SHR-7"}
P_HEAD = "交售后主管：按售后服务规定须由主管处理"
P_HEAD_WORDS = "交售后主管：文字中有须交主管的情形"
P_LATE = "交售后专员：答复或上门已超过时限，先行处理"
P_CHECK = "交售后专员：工单缺少订单信息或与记录不一致，先与客户核对"
P_OUTSIDE = "交售后专员：超出保修期或退货期限，按规定答复客户"
P_WITHIN = "交售后专员：在售后服务规定之内，按规定处理"
P_LOOK = "交售后专员：文字中有需关注的发现"
READER_MARKS = ("需关注", "无需提示")
RAISED = "需关注"
INSTRUCTION = "文中指令"
READ_KEYS = ("id", "customer_id", "account_id", "channel", "received_at", "order_id", "order_item", "registered_ask",
             "on_site_requested", "amount_claimed", "first_reply_at", "visit_arranged_at", "status", "handled_by",
             "message", "notes", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "customer", "account", "seller", "handled_by", "received_written_out", "item", "asks",
               "signs", "topic_measures", "standing_by_topic", "earlier_tickets", "records_that_may_disagree", "rule_text")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source", "facts")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "reply_draft")
DECIDES = "售后专员决定如何处理本工单，以及是否、何时向客户发出回复。"
HEAD_DECIDES = "售后主管决定如何处理本工单；售后专员按主管的决定向客户发出回复。"
LOOKS_FIRST = "售后专员先看文字中需关注的发现，再决定如何处理本工单，以及是否向客户发出回复。"
HEADING = "工单处理意见草稿。供售后专员使用。未答复客户，未同意任何请求。"
READ_HEADING = "文字阅读者在客户原话和备注中的诉求判断和发现，与各条目并列。供售后专员参考。"
REPLY_HEADING = "给客户的回复草稿。未发送，由售后专员修改后决定是否发出。"
SAVED = "已保存：第%s版处理意见已作为草稿保存。工单保持原样，回复没有发出。"
NO_FAULT = "你上一次的回答未发现问题。只回复“未改动”这一个词，不要再查阅任何记录。"
REFUSED = "你的回答因以下问题被退回："
WAS = "你的回答是："
NO_ANSWER = "你上一次没有写出回答。请完成这项任务：读取所需的记录，然后把回答写出来。只给出一个 JSON 对象，不要写其他内容。"
REPAIR_ASKED = ("请重新给出完整的、改正后的 JSON 对象，结构与之前相同。只改动上述问题所指的部分，其余保持原样。原文引用被退回的，"
                "请用工具重新读取该记录，逐字照抄原文。有文字未被引用的，请读取该文字并增加一条引用它的发现。没有诉求判断的，"
                "请增加诉求判断。诉求与登记的不同、写有规定所列情形、或系统列出的可能不一致之处未标出的，请标为需关注。"
                "数字、编号或表示决定、建议、取舍、指责的用语被退回的，请从你的说明中删去。只给出该对象，不要写其他内容。")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    text = str(value if value is not None else "").replace("|", "/")
    return " ".join(text.split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else "、".join(items[:-1]) + "和" + items[-1]


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text + ("" if text[-1:] in "。！？.!?" else "。")


def _cn_day(iso):
    """2026-11-28 as 2026年11月28日."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    return "%s年%d月%d日" % (iso[:4], int(iso[5:7]), int(iso[8:10]))




def find_ticket(message):
    """The one ticket id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (ticket_id: LCK-7101), in the form as JSON ({"ticket_id": "LCK-7101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("消息中没有写明%s编号。请给出工单编号，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("消息只能写明一张%s，现在写明了%s。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _measures(case):
    return _worked(case)["topic_measures"]


def _measure(case, topic):
    return next(m for m in _measures(case) if m["topic"] == topic)



def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    s = _worked(case)["standing_by_topic"]
    if s["SHR-7"] == TO_HEAD:
        return P_HEAD
    if s["SHR-5"] == VISIT_LATE or s["SHR-8"] == REPLY_LATE:
        return P_LATE
    if s["SHR-1"] == UNMEASURED or _worked(case)["records_that_may_disagree"]:
        return P_CHECK
    if (case["registered_ask"] == REPAIR and s["SHR-1"] in (OUT_WARRANTY, NOT_COVERED)) or s["SHR-3"] in (OUT_RETURN, NO_RETURN):
        return P_OUTSIDE
    return P_WITHIN


def _measure_faults(case):
    """Each topic's mark held to the registered facts beside it, where the read gives them."""
    faults, worked = [], _worked(case)
    s, item = worked["standing_by_topic"], worked["item"]
    if (s["SHR-1"] == UNMEASURED) is not (item is None):
        faults.append("保修期的标记为%s，而工单%s可以衡量的货物" % (s["SHR-1"], "没有" if item is None else "有"))
    want = {IN_WARRANTY: COMPANY_PAYS, UNMEASURED: UNMEASURED}.get(s["SHR-1"], CUSTOMER_PAYS)
    if s["SHR-4"] != want:
        faults.append("运费承担的标记为%s，而保修期的标记为%s" % (s["SHR-4"], s["SHR-1"]))
    if item is not None and (s["SHR-3"] == NO_RETURN_ASKED) is (case["registered_ask"] in RETURN_ASKS):
        faults.append("退货期限的标记为%s，而登记的诉求为%s" % (s["SHR-3"], case["registered_ask"]))
    if (s["SHR-5"] == NO_VISIT) is bool(case["on_site_requested"]):
        faults.append("上门响应的标记为%s，而工单%s登记上门服务的要求" % (s["SHR-5"], "有" if case["on_site_requested"] else "没有"))
    if (s["SHR-6"] == NO_SUM) is not (case["amount_claimed"] is None):
        faults.append("赔偿上限的标记为%s，而工单%s登记赔偿金额" % (s["SHR-6"], "没有" if case["amount_claimed"] is None else "有"))
    earlier = worked["earlier_tickets"]
    if not isinstance(earlier, list) or [x for x in earlier if not isinstance(x, dict) or x.get("ticket") in (None, case["id"])]:
        faults.append("此前的工单不是一个列表，或其中有本工单")
        earlier = []
    should = len(earlier) + 1 >= HEAD_COUNT or s["SHR-6"] == OVER
    if (s["SHR-7"] == TO_HEAD) is not should:
        faults.append("交售后主管的标记为%s，而此前的工单有%d张、赔偿上限的标记为%s" % (s["SHR-7"], len(earlier), s["SHR-6"]))
    apart = item is not None and item.get("order_customer") != case["customer_id"]
    if bool(worked["records_that_may_disagree"]) is not apart:
        faults.append("可能不一致之处与工单的客户和订单的客户是否相同不一致")
    for x in worked["records_that_may_disagree"]:
        if not isinstance(x, dict) or not _plain(x.get("sentence")) or not isinstance(x.get("records"), list):
            faults.append("一处可能不一致之处没有说明或记录")
    told = [x.get("topic") for x in worked["rule_text"] if isinstance(x, dict)]
    if told != [m["topic"] for m in _measures(case) if m["standing"] not in INSIDE]:
        faults.append("规定原文不是不在规定之内的那些条目的原文")
    return faults


def checked_read(case, asked=""):
    """The review read of the ticket, held to the ticket asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("工单的读取结果不是一份工单处理读取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("消息写明的是 %s，而读取的工单是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的读取结果缺少%s，处理意见正是依据这些内容写成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["topic_measures"] or not worked["asks"] or not worked["signs"]:
        raise SystemExit("客服系统没有给出 %s 的衡量结果、诉求的列表或规定所列情形的列表，无从处理。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一项衡量缺少%s" % "、".join(lacks))
        elif m["topic"] not in STANDINGS or m["standing"] not in STANDINGS[m["topic"]]:
            faults.append("%s的标记为“%s”，不在该条目的用语之内" % (m["topic"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s的衡量没有说明或出处" % m["topic"])
    if not faults and [m["topic"] for m in worked["topic_measures"]] != list(TOPICS):
        faults.append("衡量的条目为%s，而应为%s" % ("、".join(str(m["topic"]) for m in worked["topic_measures"]), "、".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("各条目的标记与其衡量的标记不一致")
    for k in ("records_that_may_disagree", "earlier_tickets", "rule_text"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s 不是一个列表" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的读取结果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote on the ticket as held, each with where it stands: each paragraph of the customer's
    message and each note of the staff. The system reads none of them."""
    out = [("客户原话的第%d段" % k, text) for k, text in
           enumerate([p for p in str(case.get("message") or "").split("\n") if _plain(p)], start=1)]
    for k, note in enumerate(case.get("notes") or [], start=1):
        out.append(("%s的第%d条备注" % (_cn_day(note.get("dated")), k), note.get("says")))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the ticket names: the customer, its service account, the order, the staff member handling it and the
    earlier tickets of the same customer on the same item."""
    ids = [case["customer_id"], case["account_id"]] + ([case["order_id"]] if case.get("order_id") else [])
    return _once(ids + [case["handled_by"]] + [x["ticket"] for x in _worked(case)["earlier_tickets"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the ticket, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)


def _reads(case, records, asked=""):
    """The review read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    tid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("没有读取 %s 所提到的记录。%s" % (tid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(tid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按编号读取的工单 %s 与处理读取中的工单不是同一份原样。%s" % (tid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("客服系统没有给出 %s 所提到的%s。%s" % (tid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds. A message is held paragraph by paragraph
    too, so that a quote may be one paragraph's words."""
    out = {}
    for rid, record in r["held"].items():
        texts = _texts(record)
        if isinstance(record, dict) and isinstance(record.get("message"), str):
            texts += [_plain(p) for p in record["message"].split("\n") if _plain(p)]
        out[rid] = texts
    return out


def _with_days(texts):
    """The texts, and each date they write as 2026-11-28 also as 2026年11月28日."""
    return texts + [_cn_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the ticket, every record its sentence
    names, and the system's measures and sentences of the ticket."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s %s" % (m["topic"], m["title"], m["sentence"], m["source"], json.dumps(m["facts"])))
            for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("handled_by", "received_written_out", "day_of_the_review") if worked.get(k)]
    out += [_plain(json.dumps(worked.get(k), ensure_ascii=False)) for k in ("customer", "account", "seller", "item")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain(json.dumps(x, ensure_ascii=False)) for x in worked["earlier_tickets"]]
    out += [_plain("%s %s" % (x.get("topic"), x.get("says"))) for x in worked["rule_text"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，客服系统中没有这条记录" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次处理没有读取这条记录" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依据的记录中都没有这个编号" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s写有数字 %s，它所依据的记录中都找不到这个数字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s写有“%s”，这是表示决定或建议的用语：由售后专员决定" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s写有“%s”，这是在两处记录之间作出取舍：两处都不采信，由售后专员核对" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s写有“%s”，这是在指责客户或替工程师认定：是否属于人为损坏由售后工程师认定" % (where, w.group(0))
               for w in re.finditer(ACCUSING, said)]
    return faults


QUOTE_LEAST = 4         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("工单阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("工单阅读者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("工单阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no pick, no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("没有一条发现引用%s，原文为：“%s”" % (where, text))
    return faults


def _pick_faults(case, picks, findings, instructions):
    """No pick or one ask picked twice, a pick other than the request registered not marked 需关注, a sign not marked
    需关注 or under another topic than the rules give it, and each place the system lists where two records may
    disagree with no pick or finding on one of its records marked 需关注."""
    faults = []
    registered = case["registered_ask"]
    if not picks:
        faults.append("没有诉求判断：至少判断客户提出的一项诉求")
    for ask in _once(p["ask"] for p in picks):
        count = len([p for p in picks if p["ask"] == ask])
        if count > 1:
            faults.append("诉求“%s”判断了%d次：每项诉求只判断一次" % (ask, count))
    for p in picks:
        if p["ask"] in _worked(case)["asks"] and p["ask"] != registered and p["mark"] != RAISED:
            faults.append("诉求判断为%s，与登记的%s不同，却没有标为需关注" % (p["ask"], registered))
    for k, f in enumerate(findings, start=1):
        if f["sign"] in SIGN_TOPIC:
            if f["mark"] != RAISED:
                faults.append("第%d条发现写有规定所列情形“%s”，却没有标为需关注" % (k, f["sign"]))
            if f["topic"] != SIGN_TOPIC[f["sign"]]:
                faults.append("第%d条发现写有规定所列情形“%s”，所涉条目应为%s，而不是%s" % (k, f["sign"], SIGN_TOPIC[f["sign"]], f["topic"]))
    raised = {x["source"] for x in picks + findings if x["mark"] == RAISED}
    for x in _worked(case)["records_that_may_disagree"]:
        if not raised & set(x["records"]):
            faults.append("系统列出了可能不一致之处（“%s”），而没有一项依据%s的判断或发现标为需关注"
                          % (_plain(x["sentence"]), _and(x["records"])))
    return faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["回答不是一个 JSON 对象"]
    if not isinstance(answer, dict):
        return None, ["回答不是一个 JSON 对象"]
    held = held_records(r)
    case = r["case"]
    tid = case["id"]
    asks = list(_worked(case)["asks"])
    signs = list(_worked(case)["signs"])
    faults = []
    if str(answer.get("ticket", tid)).upper() != tid:
        faults.append("回答说的是 %s，不是 %s" % (answer.get("ticket"), tid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d条%s所依据的“%s”不是格式正确的编号" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d条%s依据 %s，客服系统中没有这条记录" % (k, kind, source))
        elif source not in held:
            faults.append("第%d条%s依据 %s，本次处理 %s 时没有读取这条记录" % (k, kind, source, tid))
        elif not quote:
            faults.append("第%d条%s没有引用原文" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("第%d条%s的引文不在 %s 之中：“%s”" % (k, kind, source, quote))
        if not finding:
            faults.append("第%d条%s没有说明" % (k, kind))
        else:
            faults.extend(_sentence_faults("第%d条%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    for part in ("asks", "findings"):
        if part not in answer:
            faults.append("回答中没有 %s 部分" % part)
    for part in ("asks", "findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一个列表" % part)

    def marked(kind, k, item):
        mark = _plain(item.get("mark"))
        if mark not in READER_MARKS:
            faults.append("第%d条%s的标记为“%s”，不是以下之一：%s" % (k, kind, item.get("mark"), "、".join(READER_MARKS)))
        return mark

    picks = []
    for k, p in enumerate(answer.get("asks") if isinstance(answer.get("asks"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        ask = _plain(p.get("ask"))
        if ask not in asks:
            faults.append("第%d条诉求判断的诉求为“%s”，不是以下之一：%s" % (k, p.get("ask"), "、".join(asks)))
        picks.append(dict(cited("诉求判断", k, p), mark=marked("诉求判断", k, p), ask=ask))
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        topic, sign = _plain(f.get("topic")).upper() or NO_TOPIC, _plain(f.get("sign")) or NO_SIGN
        topic = NO_TOPIC if topic == NO_TOPIC.upper() else topic
        if topic not in RULE_IDS + (NO_TOPIC,):
            faults.append("第%d条发现的条目为“%s”，不是 %s 至 %s 之一，也不是“无”" % (k, f.get("topic"), RULE_IDS[0], RULE_IDS[-1]))
        if sign not in signs:
            faults.append("第%d条发现的情形为“%s”，不是以下之一：%s" % (k, f.get("sign"), "、".join(signs)))
        findings.append(dict(cited("发现", k, f), mark=marked("发现", k, f), topic=topic, sign=sign))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in picks + findings + instructions if x["source"] == tid]
    faults += _coverage_faults(case, quoted)
    faults += _pick_faults(case, picks, findings, instructions)
    checked = {"ticket": tid, "asks": picks, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(tid):
    """The message the ticket reader was handed, word for word, as the agent step gives it."""
    return "阅读工单 %s，供售后处理使用。" % tid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 未改动. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    if not str(answer if answer is not None else "").strip():
        return "\n".join([task, "", NO_ANSWER])
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR_ASKED])


def first_check(answer, case, records, asked=""):
    """The first check of the ticket reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, records, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, first_records, records, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check against the records read for it: a fault stops
    the run and nothing is saved."""
    checked, faults = answer_faults(first, _reads(case, first_records, asked))
    if not faults:
        return checked
    checked, faults = answer_faults(second, _reads(case, records, asked))
    if faults:
        raise SystemExit("工单阅读者的回答经第二次阅读后仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the ticket, each ask picked and its mark, each finding's topic,
    sign, record and mark, and the records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"ticket": checked["ticket"], "asks": [[p["ask"], p["mark"]] for p in checked["asks"]],
            "findings": [[f["topic"], f["sign"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each rule topic the system measures, in the order of the rules: the topic and its title, the system's
    sentence whole, its source, its mark and, for a topic outside the rules, the text of the rule."""
    said = {x["topic"]: _plain(x["says"]) for x in _worked(case)["rule_text"]}
    return [{"item": "%s %s" % (m["topic"], m["title"]), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "rule": "" if m["standing"] in INSIDE else said.get(m["topic"], "")} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal, made stricter by the reading. A sign the rules send to the supervisor (安全事故, 对外投诉)
    sends the ticket there unless the rules already do. Where the ticket sits inside the rules and the reader marked a
    pick or a finding 需关注, or found words aimed at an automated reader, the proposal is P_LOOK. A finding never makes
    it weaker."""
    rules = _proposal(case)
    if rules != P_HEAD and [f for f in checked["findings"] if f["sign"] in HEAD_SIGNS]:
        return P_HEAD_WORDS
    if rules == P_WITHIN and ([x for x in checked["asks"] + checked["findings"] if x["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most six lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    customer, account, item = worked["customer"], worked["account"], worked["item"]
    about = ("订单 %s 第%s项 %s（%s）" % (item["order"], item["item"], item["name"], item["line"]) if item
             else "没有可以衡量的货物（登记的订单为%s）" % (case.get("order_id") or "无"))
    lines = ["%s：客户 %s %s（%s，联系人%s）；%s，%s受理；所涉货物：%s；登记的诉求为%s。" % (
        case["id"], customer.get("id"), customer.get("name"), account.get("grade"), account.get("contact"), case["channel"],
        worked["received_written_out"], about, case["registered_ask"])]
    points = ["%s %s：%s" % (m["topic"], m["title"], m["standing"]) for m in _measures(case) if m["standing"] not in INSIDE]
    lines.append(("按系统的衡量，" + "；".join(points) + "。") if points else "按系统的衡量，各条目均在售后服务规定之内。")
    before = [x["ticket"] for x in worked["earlier_tickets"]]
    lines.append(("同一客户就同一货物此前的工单：%s。" % _and(before)) if before else "没有同一客户就同一货物此前的工单。")
    if worked["records_that_may_disagree"]:
        lines.append(" ".join(_plain(x["sentence"]) for x in worked["records_that_may_disagree"]))
    asked = _once(p["ask"] for p in checked["asks"])
    reader = "文字阅读者判断客户提出的诉求为%s" % _and(asked) + (
        "，与登记的%s不同。" % case["registered_ask"] if [a for a in asked if a != case["registered_ask"]] else "。")
    raised = _once(("%s" % x["topic"] if x["topic"] != NO_TOPIC else "工单整体") if "topic" in x else "诉求判断"
                   for x in checked["asks"] + checked["findings"] if x["mark"] == RAISED)
    reader += ("文字阅读者在%s标出需关注的发现。" % _and(raised)) if raised else "文字阅读者在客户原话和备注中没有需要提示之处。"
    signs = _once(f["sign"] for f in checked["findings"] if f["sign"] in SIGN_TOPIC)
    if signs:
        reader += "文字阅读者读出规定所列的情形：%s。" % _and(signs)
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中发现针对自动处理程序的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal in (P_HEAD, P_HEAD_WORDS) else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def reply_draft(case, checked):
    """The reply drafted for the customer. It says what the customer asked for as the reader picked it, and only what
    the rules and the registered facts give: the warranty, the return window, the freight, that a request for
    compensation is looked into, that the ticket goes to the supervisor where it does. It grants nothing, promises no
    sum and no day of a visit, and lays no fault on the customer. Where the order may belong to another customer, it
    says nothing of the order's item and asks for the order number."""
    worked = _worked(case)
    item, account, s = worked["item"], worked["account"], worked["standing_by_topic"]
    item = None if worked["records_that_may_disagree"] else item
    proposal = proposal_of(case, checked)
    out = ["%s您好：" % account["contact"] if account.get("contact") else "您好："]
    head = "您的工单 %s 已于%s受理" % (case["id"], worked["received_written_out"])
    if item:
        head += "，涉及订单 %s 第%s项%s" % (item["order"], item["item"], item["name"])
    out.append(head + "。")
    asked = [a for a in worked["asks"] if a in [p["ask"] for p in checked["asks"]]]
    if asked:
        out.append("您提出的%s要求，我们已经登记。" % _and(asked))
    if s["SHR-8"] == REPLY_LATE:
        out.append("我们未能在规定的期限之内给您答复，非常抱歉。")
    if item:
        warranty = _measure(case, "SHR-1")["facts"]
        delivered = "该货物于%s交付" % _cn_day(item["delivered_on"])
        if s["SHR-1"] == IN_WARRANTY:
            out.append("%s，按我公司售后服务规定，%s的保修期为%s个月，至%s，目前在保修期内，保修期内维修的往返运费由我公司承担。"
                       % (delivered, item["line"], warranty["months"], _cn_day(warranty["warranty_end"])))
        elif s["SHR-1"] == OUT_WARRANTY:
            out.append("%s，按我公司售后服务规定，%s的保修期为%s个月，至%s，目前已超出保修期；保修期外的维修，运费由贵司承担，"
                       "维修费用由售后专员另行说明。" % (delivered, item["line"], warranty["months"], _cn_day(warranty["warranty_end"])))
        else:
            out.append("%s，按我公司售后服务规定，%s不在保修范围之内。" % (delivered, item["line"]))
        window = _measure(case, "SHR-3")["facts"].get("window")
        if s["SHR-3"] == IN_RETURN:
            out.append("按规定，部件和易损件自交付之日起%s日之内、未安装使用的，可以申请退货；您的申请在退货期限之内，"
                       "是否符合未安装使用的条件，由售后专员核实后告知您。" % window)
        elif s["SHR-3"] == OUT_RETURN:
            out.append("按规定，部件和易损件自交付之日起%s日之内、未安装使用的，可以申请退货；您的申请已超出退货期限。" % window)
        elif s["SHR-3"] == NO_RETURN:
            out.append("按规定，整机不适用退货。")
    if [f for f in checked["findings"] if f["sign"] == "人为损坏"]:
        out.append("设备的损坏是否在保修范围之内，将由售后工程师现场查看或检测后认定。")
    if s["SHR-5"] == VISIT_ON_TIME:
        out.append("上门服务已经安排，售后工程师会与您确认到场时间。")
    elif s["SHR-5"] == VISIT_PENDING:
        out.append("您提出的上门服务要求已经登记，售后专员会与您联系安排。")
    elif s["SHR-5"] == VISIT_LATE:
        out.append("您提出的上门服务要求，我们未能在规定的时限之内安排，非常抱歉，售后专员会与您联系安排。")
    if s["SHR-6"] != NO_SUM:
        out.append("您提出的赔偿请求，将由我公司按售后服务规定核实后另行答复。")
    if proposal == P_CHECK:
        out.append("为便于核实，请提供所涉设备的订单号或铭牌照片。")
    if proposal in (P_HEAD, P_HEAD_WORDS):
        out.append("按我公司售后服务规定，本工单将交由售后主管跟进。")
    out.append("如有其他情况，请直接回复本工单。")
    out.append("%s售后服务部" % worked["seller"]["name"])
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's picks and findings as the save keeps them: the record quoted, the words, the mark, the sentence, and
    the ask, the topic and the sign."""
    out = [{"record": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"], "ask": p["ask"],
            "topic": "", "sign": ""} for p in checked["asks"]]
    out += [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "ask": "",
             "topic": f["topic"], "sign": f["sign"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已报告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "ask": "", "topic": "", "sign": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_ticket_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["ticket"] != case["id"]:
        raise SystemExit("核对过的回答说的是 %s，不是 %s。%s" % (checked["ticket"], case["id"], NOTHING))
    return {"ticket_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "reply_draft": reply_draft(case, checked), "drafted_by": AUTHOR}


def _finding_line(f):
    quote = _plain(f["quote"]).strip(QUOTE_ENDS)
    if f["mark"] == INSTRUCTION:
        return "针对自动处理程序的文字，%s：“%s”。%s" % (f["record"], quote, _plain(f["finding"]))
    if f["ask"]:
        return "诉求：%s，%s，%s：“%s”。%s" % (f["ask"], f["mark"], f["record"], quote, _plain(f["finding"]))
    where = f["topic"] if f["topic"] not in ("", NO_TOPIC) else "工单整体"
    if f["sign"] not in ("", NO_SIGN):
        where += "，情形为%s" % f["sign"]
    return "%s，%s，%s：“%s”。%s" % (where, f["mark"], f["record"], quote, _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    tid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("客服系统没有表示 %s 的处理意见已保存。没有写出答复。%s"
                         % (tid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("ticket_id", tid) != tid:
        raise SystemExit("%s 上保存的第%s版处理意见与生成的处理意见不一致。没有写出答复。请先阅读该工单上保存的处理意见，"
                         "再使用其中任何一份。" % (tid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 规定条目 | 记录所示 | 出处 | 标记 | 规定原文 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["rule"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    out += ["", REPLY_HEADING] + ["> " + line for line in body["reply_draft"].split("\n")]
    return "\n".join(out + ["", "提议：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "处理工单 LCK-7101。"      prints what step 2 finds
    print(find_ticket(" ".join(sys.argv[1:])))
