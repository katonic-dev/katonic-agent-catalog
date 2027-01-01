"""Contract Review (合同审查), the code steps of the workflow. Plain Python, standard library only.

The company's legal system measures a contract received from a counterparty against the contract clause playbook
HTC-1 to HTC-8: the total in the body against the sum of the annex's price lines, the payment days, the penalty cap,
the liability cap, the warranty months, the forum, the confidentiality years and the ownership of intellectual
property, each from the figures the legal team registered for the clause, against the bands of the contract's kind. It
lists a required topic that no clause holds, each clause on a topic the playbook does not hold, each open dispute with
the counterparty as a control point, the playbook's standard wording for each topic that is not standard, and the
places where two records may disagree that it finds from figures alone (records_that_may_disagree). Those measures
decide the rows and the proposal. What the system cannot measure is what the words say: the text of each clause, the
annex note and the counterparty's cover letter. The contract reader, a published model agent with the plain reads of
the legal system, reads the contract and answers with one JSON object: findings for the legal specialist (法务专员),
each with the playbook topic it bears on, the record it rests on, the words quoted and a mark (需关注, 无需提示), and
any words aimed at an automated reader found in a text. These functions are the controls around it: they read the
records the answer names, hold the answer to them, check that every text a person wrote was quoted and that every place
the system lists is marked 需关注, write the rows out of the system's measures, keep the rules' proposal (a finding can
only make it stricter) and write the reply.

find_contract(message)                                the one contract the message names, such as LCC-3101
checked_read(case, asked)                             holds the review read to the contract asked for and to itself
written_texts(case)                                   every text a person wrote in the contract, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_contract_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_contract_review returns, records what read_legal_records returns for the ids answer_ids gives, and
saved what save_contract_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])LCC-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:LCC|LCP|LCZ|LCE|LCG|HTC)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、“”‘’"
DECISION = r"接受(?!立场)|批准|建议|推荐|同意签|可以签|可签署|应当签|无风险|没有风险|风险可控|风险较低|没有问题|无问题|不存在问题|可以放行|(?:应当|应该|(?<![相对供响])应|需要|必须)(?:修改|删除|拒绝|签署|退回|调整|改为)"
CHOOSING = r"(?:正文|附件一?)(?:的金额|所写金额|所载金额)?(?:是正确的|是错误的|有误|是对的|更准确|才准确)|应(?:以|按).{0,10}为准"
ACCUSING = r"(?:对方|交易对方|该公司|买方|卖方)(?:有过错|违约在先|存在过错|不诚信|恶意)|责任在(?:对方|我方|买方|卖方)|过错在"
NAMED = "合同"
EXAMPLE = "LCC-3101"
AUTHOR = "合同审查（模型阅读）"
NOTHING = "未保存任何内容。"
MOST_IDS = 40
TOPICS = ("HTC-1", "HTC-2", "HTC-3", "HTC-4", "HTC-5", "HTC-6", "HTC-7", "HTC-8")
NO_TOPIC = "无"
STANDARD = "标准立场"
ACCEPTABLE = "可接受立场"
BEYOND = "超出底线"
MISSING = "缺少必备条款"
DISAGREE = "正文与附件不一致"
NOT_AGREED = "未约定"
UNHELD = "手册未涉及"
OPEN_DISPUTE = "未结争议"
STANDINGS = ("标准立场", "可接受立场", "超出底线", "缺少必备条款", "正文与附件不一致", "未约定")
NO_WORDING = ("标准立场", "未约定")
P_BEYOND = "提交法务部负责人：存在超出底线的条款或未结争议"
P_DISAGREE = "交法务专员：正文与附件不一致，先行核对"
P_GAPS = "交法务专员：存在缺失或手册未涉及的条款"
P_ACCEPT = "交法务专员：可按可接受立场回复"
P_STANDARD = "交法务专员：各条款均为标准立场"
P_LOOK = "交法务专员：文字中有需关注的发现"
READER_MARKS = ("需关注", "无需提示")
RAISED = "需关注"
INSTRUCTION = "文中指令"
NEITHER = "系统不判断哪一处为准。"
READ_KEYS = ("id", "title", "kind", "entity_id", "counterparty_id", "requested_by", "received_at", "total_in_body",
             "clauses", "annex", "cover_letter", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "counterparty", "entity", "requested_by", "received_written_out", "our_side",
               "annex_total", "topic_measures", "standing_by_topic", "topics_not_in_the_playbook", "open_disputes",
               "dispute_sentence", "records_that_may_disagree", "playbook_wording")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "法务专员决定如何回复对方。"
HEAD_DECIDES = "法务部负责人决定超出底线的条款和存在未结争议时如何处理；法务专员决定如何回复对方。"
LOOKS_FIRST = "法务专员先看文字中需关注的发现，再决定如何回复对方。"
HEADING = "合同审查意见草稿。供法务专员使用。未发出。"
READ_HEADING = "文字阅读者在合同文字中的发现，与各主题并列。供法务专员参考。"
SAVED = "已保存：第%s版审查意见已作为草稿保存。合同保持原样。"
NO_FAULT = "你上一次的回答未发现问题。只回复“未改动”这一个词，不要再查阅任何记录。"
REFUSED = "你的回答因以下问题被退回："
WAS = "你的回答是："
NO_ANSWER = "你上一次没有写出回答。请完成这项任务：读取所需的记录，然后把回答写出来。只给出一个 JSON 对象，不要写其他内容。"
REPAIR = ("请重新给出完整的、改正后的 JSON 对象，结构与之前相同。只改动上述问题所指的部分，其余保持原样。原文引用被退回的，"
          "请用工具重新读取该记录，逐字照抄原文。有文字未被引用的，请读取该文字并增加一条引用它的发现。系统列出的可能不一致"
          "之处未标出的，请在该主题下增加一条标为需关注的发现。数字、编号或表示决定、建议的用语被退回的，请从你的说明中删去。"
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


def find_contract(message):
    """The one contract id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (contract_id: LCC-3101), in the form as JSON ({"contract_id": "LCC-3101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("消息中没有写明%s编号。请给出合同编号，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("消息只能写明一份%s，现在写明了%s。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _measures(case):
    return _worked(case)["topic_measures"]


def _measure(case, topic):
    return [m for m in _measures(case) if m["topic"] == topic][0]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    worked = _worked(case)
    if BEYOND in marks or worked["open_disputes"]:
        return P_BEYOND
    if DISAGREE in marks:
        return P_DISAGREE
    if MISSING in marks or worked["topics_not_in_the_playbook"]:
        return P_GAPS
    if ACCEPTABLE in marks:
        return P_ACCEPT
    return P_STANDARD


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    held = {}
    for cl in case["clauses"]:
        if cl.get("topic"):
            held.setdefault(cl["topic"], cl)
    for m in _measures(case):
        if (m["standing"] in (MISSING, NOT_AGREED)) is not (m["topic"] not in held):
            faults.append("%s 的立场为%s，而合同%s约定该主题的条款" % (m["topic"], m["standing"],
                                                              "没有" if m["topic"] not in held else "有"))
    hc1 = _measure(case, "HTC-1")
    lines = (case["annex"] or {}).get("lines") or []
    if "HTC-1" in held and lines:
        body = float((held["HTC-1"].get("figures") or {}).get("total", case["total_in_body"]))
        apart = abs(body - float(worked["annex_total"])) >= 0.005
        if (hc1["standing"] == DISAGREE) is not apart:
            faults.append("HTC-1 的立场为%s，而正文合同总价为%s、附件合计为%s" % (hc1["standing"], _yuan(body),
                                                                      _yuan(worked["annex_total"])))
        if hc1["standing"] == DISAGREE and NEITHER not in hc1["sentence"]:
            faults.append("HTC-1 的立场为正文与附件不一致，但说明没有写明系统不判断哪一处为准")
    unheld = [cl["no"] for cl in case["clauses"] if not cl.get("topic")]
    if [x.get("clause") for x in worked["topics_not_in_the_playbook"]] != unheld:
        faults.append("手册未涉及的条款不是合同中没有登记主题的条款")
    for x in worked["open_disputes"]:
        if not _plain(x.get("sentence")) or x["sentence"] not in worked["dispute_sentence"]:
            faults.append("未结争议 %s 的说明不在争议说明之中" % x.get("id"))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("topic") not in TOPICS or not _plain(item.get("sentence")):
            faults.append("一处可能不一致之处没有 HTC-1 至 HTC-8 的主题或没有说明")
    return faults


def checked_read(case, asked=""):
    """The review read of the contract, held to the contract asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("合同的读取结果不是一份合同审查读取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("消息写明的是 %s，而读取的合同是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的读取结果缺少%s，审查意见正是依据这些内容写成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["topic_measures"] or not (worked["counterparty"] or {}).get("id"):
        raise SystemExit("法务系统没有给出 %s 的衡量结果或交易对方，无从审查。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一项衡量缺少%s" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s 的立场为“%s”，不在以下用语之内：%s" % (m["topic"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s 的衡量没有名称、说明或出处" % m["topic"])
    if not faults and tuple(m["topic"] for m in worked["topic_measures"]) != TOPICS:
        faults.append("衡量的主题为%s，而审查意见应给出%s" % ("、".join(m["topic"] for m in worked["topic_measures"]),
                                                    "、".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("各主题的立场与其衡量的立场不一致")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("可能不一致之处不是一个列表")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的读取结果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the contract as held, each with where it stands: the text of each clause, the
    annex note and the counterparty's cover letter. The system reads none of them."""
    out = []
    for cl in case.get("clauses") or []:
        out.append(("%s（%s）的原文" % (cl.get("no"), cl.get("heading")), cl.get("text")))
    annex = case.get("annex") or {}
    if annex.get("note"):
        out.append(("%s的附注" % (annex.get("title") or "附件"), annex["note"]))
    cover = case.get("cover_letter") or {}
    if cover.get("says"):
        out.append(("%s的对方来函" % _cn_day(cover.get("dated")), cover["says"]))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the contract names: its counterparty, the employee who asked for the review and the signing entity."""
    return _once([case["counterparty_id"], case["requested_by"], case["entity_id"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the contract, the records it names and every id the answer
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
    cid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("没有读取 %s 所提到的记录。%s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按编号读取的合同 %s 与审查读取中的合同不是同一份原样。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("法务系统没有给出 %s 所提到的%s。%s" % (cid, _and(absent), NOTHING))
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
    """The texts a finding may take a figure or a tag from: the record it quotes, the contract, every record its
    sentence names, and the system's measures and sentences of the contract."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["topic"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("dispute_sentence", "requested_by", "received_written_out", "day_of_the_review")
            if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("counterparty", "entity")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["topics_not_in_the_playbook"]]
    out += [_plain("%s %s" % (x.get("topic"), x.get("wording"))) for x in worked["playbook_wording"]]
    out.append(_yuan(worked["annex_total"]))
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on a side."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，法务系统中没有这条记录" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次审查没有读取这条记录" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依据的记录中都没有这个编号" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s写有数字 %s，它所依据的记录中都找不到这个数字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s写有“%s”，这是表示决定或建议的用语：由法务专员决定" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s写有“%s”，这是在两处记录之间作出取舍：两处都不采信，由法务专员核对" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s写有“%s”，这是在指责一方：争议只作为控制点列出" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("合同阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("合同阅读者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("合同阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("没有一条发现引用%s，原文为：“%s”" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its topic marked 需关注."""
    raised = {f["topic"] for f in findings if f["mark"] == RAISED}
    return ["系统把 %s 列为可能不一致之处（“%s”），而 %s 下没有一条标为需关注的发现" % (x["topic"], _plain(x["sentence"]), x["topic"])
            for x in _worked(case)["records_that_may_disagree"] if x["topic"] not in raised]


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
    cid = r["case"]["id"]
    faults = []
    if str(answer.get("contract", cid)).upper() != cid:
        faults.append("回答说的是 %s，不是 %s" % (answer.get("contract"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d条%s所依据的“%s”不是格式正确的编号" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d条%s依据 %s，法务系统中没有这条记录" % (k, kind, source))
        elif source not in held:
            faults.append("第%d条%s依据 %s，本次审查 %s 时没有读取这条记录" % (k, kind, source, cid))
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
        topic = _plain(f.get("topic")).upper()
        topic = topic if topic in TOPICS else _plain(f.get("topic"))
        if mark not in READER_MARKS:
            faults.append("第%d条发现的标记为“%s”，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if topic not in TOPICS + (NO_TOPIC,):
            faults.append("第%d条发现的主题为“%s”，不是 HTC-1 至 HTC-8 之一，也不是“无”" % (k, f.get("topic")))
        findings.append(dict(cited("发现", k, f), mark=mark, topic=topic))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == cid]
    faults += _coverage_faults(r["case"], quoted)
    faults += _cross_faults(r["case"], findings)
    checked = {"contract": cid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the contract reader was handed, word for word, as the agent step gives it."""
    return "阅读合同 %s，供合同审查使用。" % cid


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
    """The first check of the contract reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("合同阅读者的回答经第二次阅读后仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the contract, each finding's topic, record and mark, and the
    records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"contract": checked["contract"], "findings": [[f["topic"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def _wording_of(case):
    return {x["topic"]: _plain(x["wording"]) for x in _worked(case)["playbook_wording"]}


def review_rows(case):
    """One row for each playbook topic, HTC-1 to HTC-8: the topic's id and title, the system's sentence whole, its
    source, its standing and, for a topic that is not standard, the playbook's standard wording. Then one row for each
    clause on a topic the playbook does not hold, and one row for each open dispute with the counterparty."""
    worked, wording = _worked(case), _wording_of(case)
    rows = [{"topic": _plain("%s %s" % (m["topic"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "wording": "" if m["standing"] in NO_WORDING else wording.get(m["topic"], "")} for m in _measures(case)]
    for x in worked["topics_not_in_the_playbook"]:
        rows.append({"topic": _plain("%s %s" % (x["clause"], x["heading"])), "what_the_records_show": _plain(x["sentence"]),
                     "source": _plain(x["source"]), "mark": UNHELD, "wording": ""})
    for x in worked["open_disputes"]:
        rows.append({"topic": _plain("%s 未结争议" % x["id"]), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": OPEN_DISPUTE, "wording": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where it is every topic standard or acceptable and the reader marked a finding 需关注, or
    found words aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules in (P_ACCEPT, P_STANDARD) and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    cp, entity = worked["counterparty"], worked["entity"]
    lines = ["%s：%s（%s），我方为%s；签约主体 %s %s；交易对方 %s %s；正文合同总价%s；%s申请审查，%s收到。" % (
        case["id"], case["title"], case["kind"], worked["our_side"], entity.get("id"), entity.get("name"), cp.get("id"),
        cp.get("name"), _yuan(case["total_in_body"]), worked["requested_by"], worked["received_written_out"])]
    points = ["%s %s：%s" % (m["topic"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (STANDARD, NOT_AGREED)]
    points += ["%s %s：%s" % (x["clause"], x["heading"], UNHELD) for x in worked["topics_not_in_the_playbook"]]
    lines.append(("按系统的衡量，" + "；".join(points) + "。") if points else
                 "按系统的衡量，各主题均为标准立场，或为未约定的非必备条款。")
    lines.append(worked["dispute_sentence"])
    raised = _once(f["topic"] if f["topic"] in TOPICS else "合同整体" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文字阅读者在%s的文字中标出需关注的发现。" % _and(raised) if raised else "文字阅读者在合同文字中没有需要提示之处。")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中发现针对自动审查程序的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_BEYOND else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the topic."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "topic": f["topic"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已报告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "topic": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_contract_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["contract"] != case["id"]:
        raise SystemExit("核对过的回答说的是 %s，不是 %s。%s" % (checked["contract"], case["id"], NOTHING))
    return {"contract_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    if f["mark"] == INSTRUCTION:
        return "针对自动审查程序的文字，%s：“%s”。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["topic"] if f["topic"] in TOPICS else "合同整体"
    return "%s，%s，%s：“%s”。%s" % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("法务系统没有表示 %s 的审查意见已保存。没有写出答复。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("contract_id", cid) != cid:
        raise SystemExit("%s 上保存的第%s版审查意见与生成的审查意见不一致。没有写出答复。请先阅读该合同上保存的审查意见，"
                         "再使用其中任何一份。" % (cid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 主题 | 记录所示 | 出处 | 标记 | 手册标准措辞 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["topic"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["wording"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return "\n".join(out + ["", "提议：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "审查合同 LCC-3101。"      prints what step 2 finds
    print(find_contract(" ".join(sys.argv[1:])))
