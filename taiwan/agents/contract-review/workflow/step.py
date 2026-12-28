"""Contract Review (合約審閱), the code steps of the workflow. Plain Python, standard library only.

The company's legal system measures a contract received from a counterparty against the contract clause playbook
HYR-1 to HYR-8: the total in the body against the sum of the annex's price lines, the payment days, the penalty cap,
the liability cap, the warranty months, the forum, the confidentiality years and the ownership of intellectual
property, each from the figures the legal team registered for the clause, against the bands of the contract's kind. It
lists a required topic that no clause holds, each clause on a topic the playbook does not hold, each open dispute with
the counterparty as a control point, the playbook's standard wording for each topic that is not standard, and the
places where two records may disagree that it finds from figures alone (records_that_may_disagree). Those measures
decide the rows and the proposal. What the system cannot measure is what the words say: the text of each clause, the
annex note and the counterparty's cover letter. The contract reader, a published model agent with the plain reads of
the legal system, reads the contract and answers with one JSON object: findings for the legal specialist (法務專員),
each with the playbook topic it bears on, the record it rests on, the words quoted and a mark (需關注, 無需提示), and
any words aimed at an automated reader found in a text. These functions are the controls around it: they read the
records the answer names, hold the answer to them, check that every text a person wrote was quoted and that every place
the system lists is marked 需關注, write the rows out of the system's measures, keep the rules' proposal (a finding can
only make it stricter) and write the reply.

find_contract(message)                                the one contract the message names, such as RNC-3101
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

PATTERN = r"(?i)(?<![A-Za-z0-9])RNC-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:RNC|RNP|RNZ|RNE|RNB|HYR)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、「」『』"
DECISION = r"接受(?!立場)|批准|建議|推薦|同意簽|可以簽|可簽署|應當簽|無風險|沒有風險|風險可控|風險較低|沒有問題|無問題|不存在問題|可以放行|(?:應當|應該|(?<![相對供響])應|需要|必須)(?:修改|刪除|拒絕|簽署|退回|調整|改為)"
CHOOSING = r"(?:正文|附件一?)(?:的金額|所寫金額|所載金額)?(?:是正確的|是錯誤的|有誤|是對的|更準確|才準確)|應(?:以|按).{0,10}為準"
ACCUSING = r"(?:對方|交易對方|該公司|買方|賣方)(?:有過錯|違約在先|存在過錯|不誠信|惡意)|責任在(?:對方|我方|買方|賣方)|過錯在"
NAMED = "合約"
EXAMPLE = "RNC-3101"
AUTHOR = "合約審閱（模型閱讀）"
NOTHING = "未儲存任何內容。"
MOST_IDS = 40
TOPICS = ("HYR-1", "HYR-2", "HYR-3", "HYR-4", "HYR-5", "HYR-6", "HYR-7", "HYR-8")
NO_TOPIC = "無"
STANDARD = "標準立場"
ACCEPTABLE = "可接受立場"
BEYOND = "超出底線"
MISSING = "缺少必備條款"
DISAGREE = "正文與附件不一致"
NOT_AGREED = "未約定"
UNHELD = "手冊未涉及"
OPEN_DISPUTE = "未結爭議"
STANDINGS = ("標準立場", "可接受立場", "超出底線", "缺少必備條款", "正文與附件不一致", "未約定")
NO_WORDING = ("標準立場", "未約定")
P_BEYOND = "提交法務部主管：存在超出底線的條款或未結爭議"
P_DISAGREE = "交法務專員：正文與附件不一致，先行核對"
P_GAPS = "交法務專員：存在缺失或手冊未涉及的條款"
P_ACCEPT = "交法務專員：可按可接受立場回覆"
P_STANDARD = "交法務專員：各條款均為標準立場"
P_LOOK = "交法務專員：文字中有需關注的發現"
READER_MARKS = ("需關注", "無需提示")
RAISED = "需關注"
INSTRUCTION = "文中指令"
NEITHER = "系統不判斷哪一處為準。"
READ_KEYS = ("id", "title", "kind", "entity_id", "counterparty_id", "requested_by", "received_at", "total_in_body",
             "clauses", "annex", "cover_letter", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "counterparty", "entity", "requested_by", "received_written_out", "our_side",
               "annex_total", "topic_measures", "standing_by_topic", "topics_not_in_the_playbook", "open_disputes",
               "dispute_sentence", "records_that_may_disagree", "playbook_wording")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "法務專員決定如何回覆對方。"
HEAD_DECIDES = "法務部主管決定超出底線的條款和存在未結爭議時如何處理；法務專員決定如何回覆對方。"
LOOKS_FIRST = "法務專員先看文字中需關注的發現，再決定如何回覆對方。"
HEADING = "合約審閱意見草稿。供法務專員使用。未發出。"
READ_HEADING = "文字閱讀者在合約文字中的發現，與各主題並列。供法務專員參考。"
SAVED = "已儲存：第%s版審閱意見已作為草稿儲存。合約保持原樣。"
NO_FAULT = "你上一次的回答未發現問題。只回覆「未改動」這一個詞，不要再查閱任何記錄。"
REFUSED = "你的回答因以下問題被退回："
WAS = "你的回答是："
REPAIR = ("請重新給出完整的、改正後的 JSON 物件，結構與之前相同。只改動上述問題所指的部分，其餘保持原樣。原文引用被退回的，"
          "請用工具重新讀取該記錄，逐字照抄原文。有文字未被引用的，請讀取該文字並增加一條引用它的發現。系統列出的可能不一致"
          "之處未標出的，請在該主題下增加一條標為需關注的發現。數字、編號或表示決定、建議的用語被退回的，請從你的說明中刪去。"
          "只給出該物件，不要寫其他內容。")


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


def _tw_day(iso):
    """2026-11-28 as 2026年11月28日."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    return "%s年%d月%d日" % (iso[:4], int(iso[5:7]), int(iso[8:10]))


def _twd(amount):
    return "新臺幣{:,.0f}元".format(float(amount))


def find_contract(message):
    """The one contract id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (contract_id: RNC-3101), in the form as JSON ({"contract_id": "RNC-3101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("訊息中沒有寫明%s編號。請給出合約編號，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("訊息只能寫明一份%s，現在寫明了%s。%s" % (NAMED, _and(found), NOTHING))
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
            faults.append("%s 的立場為%s，而合約%s約定該主題的條款" % (m["topic"], m["standing"],
                                                              "沒有" if m["topic"] not in held else "有"))
    hc1 = _measure(case, "HYR-1")
    lines = (case["annex"] or {}).get("lines") or []
    if "HYR-1" in held and lines:
        body = float((held["HYR-1"].get("figures") or {}).get("total", case["total_in_body"]))
        apart = abs(body - float(worked["annex_total"])) >= 0.005
        if (hc1["standing"] == DISAGREE) is not apart:
            faults.append("HYR-1 的立場為%s，而正文合約總價為%s、附件合計為%s" % (hc1["standing"], _twd(body),
                                                                      _twd(worked["annex_total"])))
        if hc1["standing"] == DISAGREE and NEITHER not in hc1["sentence"]:
            faults.append("HYR-1 的立場為正文與附件不一致，但說明沒有寫明系統不判斷哪一處為準")
    unheld = [cl["no"] for cl in case["clauses"] if not cl.get("topic")]
    if [x.get("clause") for x in worked["topics_not_in_the_playbook"]] != unheld:
        faults.append("手冊未涉及的條款不是合約中沒有登記主題的條款")
    for x in worked["open_disputes"]:
        if not _plain(x.get("sentence")) or x["sentence"] not in worked["dispute_sentence"]:
            faults.append("未結爭議 %s 的說明不在爭議說明之中" % x.get("id"))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("topic") not in TOPICS or not _plain(item.get("sentence")):
            faults.append("一處可能不一致之處沒有 HYR-1 至 HYR-8 的主題或沒有說明")
    return faults


def checked_read(case, asked=""):
    """The review read of the contract, held to the contract asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("合約的讀取結果不是一份合約審閱讀取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("訊息寫明的是 %s，而讀取的合約是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的讀取結果缺少%s，審閱意見正是依據這些內容寫成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["topic_measures"] or not (worked["counterparty"] or {}).get("id"):
        raise SystemExit("法務系統沒有給出 %s 的衡量結果或交易對方，無從審閱。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一項衡量缺少%s" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s 的立場為「%s」，不在以下用語之內：%s" % (m["topic"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s 的衡量沒有名稱、說明或出處" % m["topic"])
    if not faults and tuple(m["topic"] for m in worked["topic_measures"]) != TOPICS:
        faults.append("衡量的主題為%s，而審閱意見應給出%s" % ("、".join(m["topic"] for m in worked["topic_measures"]),
                                                    "、".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("各主題的立場與其衡量的立場不一致")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("可能不一致之處不是一個列表")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的讀取結果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the contract as held, each with where it stands: the text of each clause, the
    annex note and the counterparty's cover letter. The system reads none of them."""
    out = []
    for cl in case.get("clauses") or []:
        out.append(("%s（%s）的原文" % (cl.get("no"), cl.get("heading")), cl.get("text")))
    annex = case.get("annex") or {}
    if annex.get("note"):
        out.append(("%s的附註" % (annex.get("title") or "附件"), annex["note"]))
    cover = case.get("cover_letter") or {}
    if cover.get("says"):
        out.append(("%s的對方來函" % _tw_day(cover.get("dated")), cover["says"]))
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
        raise SystemExit("沒有讀取 %s 所提到的記錄。%s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按編號讀取的合約 %s 與審閱讀取中的合約不是同一份原樣。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("法務系統沒有給出 %s 所提到的%s。%s" % (cid, _and(absent), NOTHING))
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
    return texts + [_tw_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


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
    out.append(_twd(worked["annex_total"]))
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on a side."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，法務系統中沒有這條記錄" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次審閱沒有讀取這條記錄" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依據的記錄中都沒有這個編號" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s寫有數字 %s，它所依據的記錄中都找不到這個數字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s寫有「%s」，這是表示決定或建議的用語：由法務專員決定" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s寫有「%s」，這是在兩處記錄之間作出取捨：兩處都不採信，由法務專員核對" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s寫有「%s」，這是在指責一方：爭議只作為控制點列出" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("合約閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("合約閱讀者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("合約閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("沒有一條發現引用%s，原文為：「%s」" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its topic marked 需關注."""
    raised = {f["topic"] for f in findings if f["mark"] == RAISED}
    return ["系統把 %s 列為可能不一致之處（「%s」），而 %s 下沒有一條標為需關注的發現" % (x["topic"], _plain(x["sentence"]), x["topic"])
            for x in _worked(case)["records_that_may_disagree"] if x["topic"] not in raised]


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["回答不是一個 JSON 物件"]
    if not isinstance(answer, dict):
        return None, ["回答不是一個 JSON 物件"]
    held = held_records(r)
    cid = r["case"]["id"]
    faults = []
    if str(answer.get("contract", cid)).upper() != cid:
        faults.append("回答說的是 %s，不是 %s" % (answer.get("contract"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d條%s所依據的「%s」不是格式正確的編號" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d條%s依據 %s，法務系統中沒有這條記錄" % (k, kind, source))
        elif source not in held:
            faults.append("第%d條%s依據 %s，本次審閱 %s 時沒有讀取這條記錄" % (k, kind, source, cid))
        elif not quote:
            faults.append("第%d條%s沒有引用原文" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("第%d條%s的引文不在 %s 之中：「%s」" % (k, kind, source, quote))
        if not finding:
            faults.append("第%d條%s沒有說明" % (k, kind))
        else:
            faults.extend(_sentence_faults("第%d條%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答中沒有 findings 部分")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一個列表" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark"))
        topic = _plain(f.get("topic")).upper()
        topic = topic if topic in TOPICS else _plain(f.get("topic"))
        if mark not in READER_MARKS:
            faults.append("第%d條發現的標記為「%s」，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if topic not in TOPICS + (NO_TOPIC,):
            faults.append("第%d條發現的主題為「%s」，不是 HYR-1 至 HYR-8 之一，也不是「無」" % (k, f.get("topic")))
        findings.append(dict(cited("發現", k, f), mark=mark, topic=topic))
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
    return "閱讀合約 %s，供合約審閱使用。" % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 未改動. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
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
        raise SystemExit("合約閱讀者的回答經第二次閱讀後仍被退回：%s。%s" % ("；".join(faults), NOTHING))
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
    """One row for each playbook topic, HYR-1 to HYR-8: the topic's id and title, the system's sentence whole, its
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
        rows.append({"topic": _plain("%s 未結爭議" % x["id"]), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": OPEN_DISPUTE, "wording": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where it is every topic standard or acceptable and the reader marked a finding 需關注, or
    found words aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules in (P_ACCEPT, P_STANDARD) and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    cp, entity = worked["counterparty"], worked["entity"]
    lines = ["%s：%s（%s），我方為%s；簽約主體 %s %s；交易對方 %s %s；正文合約總價%s；%s申請審閱，%s收到。" % (
        case["id"], case["title"], case["kind"], worked["our_side"], entity.get("id"), entity.get("name"), cp.get("id"),
        cp.get("name"), _twd(case["total_in_body"]), worked["requested_by"], worked["received_written_out"])]
    points = ["%s %s：%s" % (m["topic"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (STANDARD, NOT_AGREED)]
    points += ["%s %s：%s" % (x["clause"], x["heading"], UNHELD) for x in worked["topics_not_in_the_playbook"]]
    lines.append(("按系統的衡量，" + "；".join(points) + "。") if points else
                 "按系統的衡量，各主題均為標準立場，或為未約定的非必備條款。")
    lines.append(worked["dispute_sentence"])
    raised = _once(f["topic"] if f["topic"] in TOPICS else "合約整體" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文字閱讀者在%s的文字中標出需關注的發現。" % _and(raised) if raised else "文字閱讀者在合約文字中沒有需要提示之處。")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中發現針對自動審閱程式的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_BEYOND else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the topic."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "topic": f["topic"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已報告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "topic": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_contract_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["contract"] != case["id"]:
        raise SystemExit("核對過的回答說的是 %s，不是 %s。%s" % (checked["contract"], case["id"], NOTHING))
    return {"contract_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    if f["mark"] == INSTRUCTION:
        return "針對自動審閱程式的文字，%s：「%s」。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["topic"] if f["topic"] in TOPICS else "合約整體"
    return "%s，%s，%s：「%s」。%s" % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("法務系統沒有表示 %s 的審閱意見已儲存。沒有寫出答覆。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("contract_id", cid) != cid:
        raise SystemExit("%s 上儲存的第%s版審閱意見與生成的審閱意見不一致。沒有寫出答覆。請先閱讀該合約上儲存的審閱意見，"
                         "再使用其中任何一份。" % (cid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 主題 | 記錄所示 | 出處 | 標記 | 手冊標準措辭 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["topic"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["wording"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return "\n".join(out + ["", "提議：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "審閱合約 RNC-3101。"      prints what step 2 finds
    print(find_contract(" ".join(sys.argv[1:])))
