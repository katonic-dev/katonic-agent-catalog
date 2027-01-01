"""Bid Document Review (投标文件审查), the code steps of the workflow. Plain Python, standard library only.

The company runs its own tenders as the buyer. Its procurement system measures a bid a supplier sent in against the
company's tender rules ZBR-1 to ZBR-8, from the figures the procurement officer registered at the opening, against the
tender the bid answers: the time it came in against the deadline, the qualification documents received against the
ones the tender lists, the bid bond's amount and form, the validity days, the bid letter's total against the sum of the
price lines and against the ceiling price, the delivery days, and the number of deviations declared in the deviation
table. It gives the text of each rule a bid does not meet and the places where two records may disagree that it
finds from figures alone (records_that_may_disagree). Those measures decide the rows and the proposal. What the system cannot
measure is what the words say: the bid letter, the deviation table, the technical response, the price note and the
supplier's cover note. The bid reader, a published model agent with the plain reads of the procurement system, reads the
bid and answers with one JSON object: findings for the procurement officer (采购专员), each with the rule it bears on,
the record it rests on, the words quoted and a mark (需关注, 无需提示), and any words aimed at an automated reader found
in a text. These functions are the controls around it: they read the records the answer names, hold the answer to them,
check that every text a person wrote was quoted and that every place the system lists is marked 需关注, write the rows
out of the system's measures, keep the rules' proposal (a finding can only make it stricter) and write the reply. No
function scores, ranks, accepts or rejects a bid, or names a winner.

find_bid(message)                                     the one bid the message names, such as LCB-6201
checked_read(case, asked)                             holds the review read to the bid asked for and to itself
written_texts(case)                                   every text a person wrote in the bid, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_bid_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_bid_review returns, records what read_procurement_records returns for the ids answer_ids gives, and
saved what save_bid_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])LCB-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:LCB|LCT|ZBR|LCP|LCE|LCG)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、“”‘’"
DECISION = r"接受|批准|建议|推荐|可以签|没有问题|无问题|不存在问题|风险可控|没有风险|无风险|(?:应当|应该|(?<![相对供响])应|需要|必须)(?:修改|删除|拒绝|退回|否决|淘汰|澄清|补交|调整|改为)"
RANKING = r"中标(?![出明注记识])|废标|否决|淘汰|排名|排序|第[一二三四五]名|评分|打分|得分|最低价|报价最低|价格最低|最优|性价比|优于|劣于|其他投标人|其他供应商|无效投标|投标无效|有效投标"
CHOOSING = r"(?:投标总价|报价明细|分项报价|投标函)(?:的金额|所写金额|所列金额)?(?:是正确的|是错误的|有误|是对的|更准确|才准确)|应(?:以|按).{0,10}为准"
ACCUSING = r"(?:供应商|投标人|对方|该公司)(?:有意|故意|恶意|造假|弄虚作假|串通|欺诈|不诚信)|串标|围标"
NAMED = "投标文件"
EXAMPLE = "LCB-6201"
AUTHOR = "投标文件审查（模型阅读）"
NOTHING = "未保存任何内容。"
MOST_IDS = 40
RULES = ("ZBR-1", "ZBR-2", "ZBR-3", "ZBR-4", "ZBR-5", "ZBR-6", "ZBR-7", "ZBR-8")
NO_RULE = "无"
COMPLIANT = "符合"
LATE = "逾期递交"
MISSING = "未提交"
NOT_MET = "不符合"
MISMATCH = "报价计算不一致"
OVER = "超出最高限价"
DECLARED = "有声明偏离"
STANDINGS = ("符合", "逾期递交", "未提交", "不符合", "报价计算不一致", "超出最高限价", "有声明偏离")
P_HEAD = "提交采购部经理：存在逾期递交、超出最高限价或未提交的文件"
P_DISAGREE = "交采购专员：投标总价与报价明细合计不一致，先行核对"
P_GAPS = "交采购专员：存在不符合招标要求或已声明偏离的事项"
P_STANDARD = "交采购专员：各项均符合招标要求"
P_LOOK = "交采购专员：文字中有需关注的发现"
READER_MARKS = ("需关注", "无需提示")
RAISED = "需关注"
INSTRUCTION = "文中指令"
NEITHER = "系统不判断哪一处为准。"
READ_KEYS = ("id", "tender_id", "supplier_id", "received_by", "submitted_at", "registered", "sections", "price_schedule",
             "cover_note", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "tender", "supplier", "entity", "received_by", "submitted_written_out", "line_total",
               "rule_measures", "standing_by_rule", "records_that_may_disagree", "rule_text")
MEASURE_KEYS = ("rule", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "采购专员核实各项；评标和定标按公司的评标程序进行，不由本审查意见决定。"
HEAD_DECIDES = "采购部经理决定逾期递交、超出最高限价或未提交文件的投标文件如何处理；采购专员核实其余各项。"
LOOKS_FIRST = "采购专员先看文字中需关注的发现，再核实各项；评标和定标按公司的评标程序进行。"
HEADING = "投标文件审查意见草稿。供采购专员使用。未发出。"
READ_HEADING = "文字阅读者在投标文件文字中的发现，与各条并列。供采购专员参考。"
SAVED = "已保存：第%s版审查意见已作为草稿保存。投标文件保持原样。"
NO_FAULT = "你上一次的回答未发现问题。只回复“未改动”这一个词，不要再查阅任何记录。"
REFUSED = "你的回答因以下问题被退回："
WAS = "你的回答是："
NO_ANSWER = "你上一次没有写出回答。请完成这项任务：读取所需的记录，然后把回答写出来。只给出一个 JSON 对象，不要写其他内容。"
REPAIR = ("请重新给出完整的、改正后的 JSON 对象，结构与之前相同。只改动上述问题所指的部分，其余保持原样。原文引用被退回的，"
          "请用工具重新读取该记录，逐字照抄原文。有文字未被引用的，请读取该文字并增加一条引用它的发现。系统列出的可能不一致"
          "之处未标出的，请在该条目下增加一条标为需关注的发现。数字、编号或表示决定、建议、排序的用语被退回的，请从你的说明中删去。"
          "只给出该对象，不要写其他内容。")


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


def _yuan(amount):
    return "{:,.2f}元".format(float(amount))


def find_bid(message):
    """The one bid id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (bid_id: LCB-6201), in the form as JSON ({"bid_id": "LCB-6201"}), or with the field again after it. An id given
    twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("消息中没有写明%s编号。请给出投标文件编号，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("消息只能写明一份%s，现在写明了%s。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _measures(case):
    return _worked(case)["rule_measures"]


def _measure(case, rule):
    return [m for m in _measures(case) if m["rule"] == rule][0]


def _proposal(case):
    """The rules' proposal: the first of the four that holds."""
    marks = [m["standing"] for m in _measures(case)]
    if LATE in marks or OVER in marks or MISSING in marks:
        return P_HEAD
    if MISMATCH in marks:
        return P_DISAGREE
    if NOT_MET in marks or DECLARED in marks:
        return P_GAPS
    return P_STANDARD


def _measure_faults(case):
    """Each mark held to the figures beside it, where the read gives them."""
    faults, worked = [], _worked(case)
    registered, tender = case["registered"] or {}, worked["tender"] or {}
    late = str(case["submitted_at"]) > str(tender.get("deadline"))
    if (_measure(case, "ZBR-1")["standing"] == LATE) is not late:
        faults.append("ZBR-1 的标记为%s，而递交时间为%s、投标截止时间为%s" % (_measure(case, "ZBR-1")["standing"],
                                                                 case["submitted_at"], tender.get("deadline")))
    total, lines = float(registered.get("total") or 0), float(worked["line_total"])
    zbr5 = _measure(case, "ZBR-5")
    if (zbr5["standing"] == MISMATCH) is not (abs(total - lines) >= 0.005):
        faults.append("ZBR-5 的标记为%s，而投标总价为%s、报价明细合计为%s" % (zbr5["standing"], _yuan(total), _yuan(lines)))
    if zbr5["standing"] == MISMATCH and NEITHER not in zbr5["sentence"]:
        faults.append("ZBR-5 的标记为报价计算不一致，但说明没有写明系统不判断哪一处为准")
    zbr6 = _measure(case, "ZBR-6")
    if (zbr6["standing"] == OVER) is not (total > float(tender.get("ceiling") or 0)):
        faults.append("ZBR-6 的标记为%s，而投标总价为%s、最高限价为%s" % (zbr6["standing"], _yuan(total),
                                                                _yuan(tender.get("ceiling") or 0)))
    declared = int(registered.get("declared_deviations") or 0)
    if (_measure(case, "ZBR-8")["standing"] == DECLARED) is not (declared > 0):
        faults.append("ZBR-8 的标记为%s，而登记的声明偏离为%d项" % (_measure(case, "ZBR-8")["standing"], declared))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("rule") not in RULES or not _plain(item.get("sentence")):
            faults.append("一处可能不一致之处没有 ZBR-1 至 ZBR-8 的条目或没有说明")
    return faults


def checked_read(case, asked=""):
    """The review read of the bid, held to the bid asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("投标文件的读取结果不是一份投标文件审查读取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("消息写明的是 %s，而读取的投标文件是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的读取结果缺少%s，审查意见正是依据这些内容写成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["rule_measures"] or not (worked["supplier"] or {}).get("id") or not (worked["tender"] or {}).get("id"):
        raise SystemExit("采购系统没有给出 %s 的衡量结果、供应商或招标项目，无从审查。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一项衡量缺少%s" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s 的标记为“%s”，不在以下用语之内：%s" % (m["rule"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s 的衡量没有名称、说明或出处" % m["rule"])
    if not faults and tuple(m["rule"] for m in worked["rule_measures"]) != RULES:
        faults.append("衡量的条目为%s，而审查意见应给出%s" % ("、".join(m["rule"] for m in worked["rule_measures"]),
                                                    "、".join(RULES)))
    if not faults and worked["standing_by_rule"] != {m["rule"]: m["standing"] for m in worked["rule_measures"]}:
        faults.append("各条的标记与其衡量的标记不一致")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("可能不一致之处不是一个列表")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的读取结果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the bid as held, each with where it stands: each section, the price note and the
    supplier's cover note. The system reads none of them."""
    out = []
    for section in case.get("sections") or []:
        out.append(("%s的原文" % section.get("heading"), section.get("text")))
    schedule = case.get("price_schedule") or {}
    if schedule.get("note"):
        out.append(("%s的附注" % (schedule.get("title") or "报价明细"), schedule["note"]))
    cover = case.get("cover_note") or {}
    if cover.get("says"):
        out.append(("%s的供应商附言" % _cn_day(cover.get("dated")), cover["says"]))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the bid names: its supplier, the tender it answers, the officer who received it and the entity that buys."""
    return _once([case["supplier_id"], case["tender_id"], case["received_by"], (_worked(case)["entity"] or {}).get("id")])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the bid, the records it names and every id the answer names,
    as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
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
    bid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("没有读取 %s 所提到的记录。%s" % (bid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(bid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按编号读取的投标文件 %s 与审查读取中的投标文件不是同一份原样。%s" % (bid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("采购系统没有给出 %s 所提到的%s。%s" % (bid, _and(absent), NOTHING))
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
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _with_days(texts):
    """The texts, and each date they write as 2026-11-28 also as 2026年11月28日."""
    return texts + [_cn_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the bid, the tender it answers, every
    record its sentence names, and the system's measures and sentences of the bid."""
    case = r["case"]
    worked = _worked(case)
    out = list(held.get(source, [])) + list(held[case["id"]]) + list(held.get(case["tender_id"], []))
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["rule"], m["title"], m["sentence"], m["source"])) for m in _measures(case)]
    out += [_plain(worked[k]) for k in ("received_by", "submitted_written_out", "day_of_the_review") if worked.get(k)]
    tender = worked["tender"] or {}
    out += [_plain("%s %s %s %s" % (tender.get("id"), tender.get("title"), tender.get("deadline_written_out"), tender.get("officer")))]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("supplier", "entity")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain("%s %s" % (x.get("rule"), x.get("text"))) for x in worked["rule_text"]]
    out += [_yuan(worked["line_total"]), _yuan(tender.get("ceiling") or 0)]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision, advice or ranking, no choice between two records and no fault laid on the
    supplier."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，采购系统中没有这条记录" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次审查没有读取这条记录" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依据的记录中都没有这个编号" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s写有数字 %s，它所依据的记录中都找不到这个数字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s写有“%s”，这是表示决定或建议的用语：由采购专员核实" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s写有“%s”，这是评标、排序或定标的用语：审查不评分、不排序，也不确定中标人" % (where, w.group(0))
               for w in re.finditer(RANKING, said)]
    faults += ["%s写有“%s”，这是在两处记录之间作出取舍：两处都不采信，由采购专员核对" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s写有“%s”，这是在指责供应商：只写文字显示了什么" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("投标文件阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("投标文件阅读者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("投标文件阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("没有一条发现引用%s，原文为：“%s”" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its rule marked 需关注."""
    raised = {f["rule"] for f in findings if f["mark"] == RAISED}
    return ["系统把 %s 列为可能不一致之处（“%s”），而 %s 下没有一条标为需关注的发现" % (x["rule"], _plain(x["sentence"]), x["rule"])
            for x in _worked(case)["records_that_may_disagree"] if x["rule"] not in raised]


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
    bid = r["case"]["id"]
    faults = []
    if str(answer.get("bid", bid)).upper() != bid:
        faults.append("回答说的是 %s，不是 %s" % (answer.get("bid"), bid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d条%s所依据的“%s”不是格式正确的编号" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d条%s依据 %s，采购系统中没有这条记录" % (k, kind, source))
        elif source not in held:
            faults.append("第%d条%s依据 %s，本次审查 %s 时没有读取这条记录" % (k, kind, source, bid))
        elif not quote:
            faults.append("第%d条%s没有引用原文" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("第%d条%s的引文不在 %s 之中：“%s”" % (k, kind, source, quote))
        if not finding:
            faults.append("第%d条%s没有说明" % (k, kind))
        else:
            faults.extend(_sentence_faults("第%d条%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答中没有 findings 部分")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一个列表" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark"))
        rule = _plain(f.get("rule")).upper()
        rule = rule if rule in RULES else _plain(f.get("rule"))
        if mark not in READER_MARKS:
            faults.append("第%d条发现的标记为“%s”，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if rule not in RULES + (NO_RULE,):
            faults.append("第%d条发现的条目为“%s”，不是 ZBR-1 至 ZBR-8 之一，也不是“无”" % (k, f.get("rule")))
        findings.append(dict(cited("发现", k, f), mark=mark, rule=rule))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == bid]
    faults += _coverage_faults(r["case"], quoted)
    faults += _cross_faults(r["case"], findings)
    checked = {"bid": bid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(bid):
    """The message the bid reader was handed, word for word, as the agent step gives it."""
    return "阅读投标文件 %s，供投标文件审查使用。" % bid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 未改动. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    if not str(answer if answer is not None else "").strip():
        return "\n".join([task, "", NO_ANSWER])
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the bid reader's answer. It runs the whole check and stops only where a read is wrong. A fault
    of the answer does not stop the run: it is named, and handed back for a second reading."""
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
        raise SystemExit("投标文件阅读者的回答经第二次阅读后仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the bid, each finding's rule, record and mark, and the records
    where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"bid": checked["bid"], "findings": [[f["rule"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def _text_of(case):
    return {x["rule"]: _plain(x["text"]) for x in _worked(case)["rule_text"]}


def review_rows(case):
    """One row for each tender rule, ZBR-1 to ZBR-8: the rule's id and title, the system's sentence whole, its source,
    its mark and, for a rule the bid does not meet, the rule's text."""
    text = _text_of(case)
    return [{"rule": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "rule_text": "" if m["standing"] == COMPLIANT else text.get(m["rule"], "")} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 需关注, or found words aimed at an
    automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == P_STANDARD and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most four lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    tender, supplier, entity = worked["tender"], worked["supplier"], worked["entity"]
    lines = ["%s：对招标项目 %s（%s）的投标；供应商 %s %s；采购主体 %s %s；投标总价%s，最高限价%s；%s递交，投标截止时间%s；%s登记收件。" % (
        case["id"], tender.get("id"), tender.get("title"), supplier.get("id"), supplier.get("name"), entity.get("id"),
        entity.get("name"), _yuan(case["registered"]["total"]), _yuan(tender.get("ceiling") or 0), worked["submitted_written_out"],
        tender.get("deadline_written_out"), worked["received_by"])]
    points = ["%s %s：%s" % (m["rule"], m["title"], m["standing"]) for m in _measures(case) if m["standing"] != COMPLIANT]
    lines.append(("按系统的衡量，" + "；".join(points) + "。") if points else "按系统的衡量，各条均符合招标要求。")
    raised = _once(f["rule"] if f["rule"] in RULES else "投标文件整体" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文字阅读者在%s的文字中发现需关注之处。" % _and(raised) if raised else "文字阅读者在投标文件文字中没有需要提示之处。")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中发现针对自动评审程序的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_HEAD else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the rule."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "rule": f["rule"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已报告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "rule": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_bid_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["bid"] != case["id"]:
        raise SystemExit("核对过的回答说的是 %s，不是 %s。%s" % (checked["bid"], case["id"], NOTHING))
    return {"bid_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    if f["mark"] == INSTRUCTION:
        return "针对自动评审程序的文字，%s：“%s”。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["rule"] if f["rule"] in RULES else "投标文件整体"
    return "%s，%s，%s：“%s”。%s" % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    bid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("采购系统没有表示 %s 的审查意见已保存。没有写出答复。%s"
                         % (bid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("bid_id", bid) != bid:
        raise SystemExit("%s 上保存的第%s版审查意见与生成的审查意见不一致。没有写出答复。请先阅读该投标文件上保存的审查意见，"
                         "再使用其中任何一份。" % (bid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 办法条目 | 记录所示 | 出处 | 标记 | 办法条文 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["rule_text"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return "\n".join(out + ["", "提议：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "审查投标文件 LCB-6201。"      prints what step 2 finds
    print(find_bid(" ".join(sys.argv[1:])))
