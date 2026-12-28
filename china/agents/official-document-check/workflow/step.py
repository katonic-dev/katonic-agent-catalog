"""Official Document Check (公文写作与校核), the code steps of the workflow. Plain Python, standard library only.

The company's office system checks a draft internal official document (公文: 通知, 请示, 报告, 函 or 会议纪要) against
the company's document rules GWR-1 to GWR-7: the elements its kind must show, the format of the document number and its
place in the register of documents issued, the title, one matter and one addressee for a 请示, the attachments listed
against those on file, the signatory's level against the level the kind requires, and the date against the deadline or
the day of the meeting, each from the fields of the record and what the drafter registered on the cover sheet. It lists
each document of the register that already holds the same number as a control point, the standard phrases (规范用语)
of the kind, and the places where the body and the footer may disagree that it finds from those facts alone
(records_that_may_disagree). Those measures decide the rows and the proposal. What the system cannot measure is what the
words say: each paragraph of the body. The document reader, a published model agent with the plain reads of the office
system, reads the draft and answers with one JSON object: the kind of document the text supports, findings for the
office secretary (办公室文秘), each with the rule it bears on, the record it rests on, the words quoted, a mark (需关注,
无需提示), an issue from the rules' closed list and, where the issue is one of wording, the id of a standard phrase to put
in place of the words; and any words aimed at an automated checker found in the body. These functions are the controls
around it: they read the records the answer names, hold the answer to them, check that every paragraph was quoted and
that every place the system lists is marked 需关注, write the rows out of the system's measures, keep the rules' proposal
(a finding can only make it stricter), build the corrected draft and write the reply. The corrected draft puts a
standard phrase in place of the words quoted and marks every gap with 【】: it numbers nothing, signs nothing and changes
no word the reader did not quote.

find_document(message)                                the one draft the message names, such as GWD-4101
checked_read(case, asked)                             holds the check read to the draft asked for and to itself
written_texts(case)                                   every paragraph of the body, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_document_check
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_document_check returns, records what read_office_records returns for the ids answer_ids gives, and
saved what save_document_check returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])GWD-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:GWD|GWF|GWR|GWY|LCE|LCD|LCG)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、“”‘’"
DECISION = r"同意(?:发文|印发|签发)|可以(?:发文|印发|签发|发出)|可予|准予|予以(?:签发|印发)|建议|推荐|没有问题|无问题|不存在问题|可直接|(?:应当|应该|(?<![相对适响])应|需要|必须)(?:修改|删除|签发|印发|退回|改为|补充|调整)"
CHOOSING = r"(?:正文|落款)(?:的日期|所写日期|所记日期)?(?:是正确的|是错误的|有误|是对的|更准确|才准确)|应(?:以|按).{0,10}为准"
ACCUSING = r"(?:拟稿人|起草人|经办人|文秘|签发人|该部门|发文部门|采购部|财务部|销售部|生产部|法务部|人力资源部|综合办公室)(?:有过错|失职|疏忽|故意|弄虚作假|违规)|责任在|过错在"
NAMED = "公文草稿"
EXAMPLE = "GWD-4101"
AUTHOR = "公文写作与校核（模型阅读）"
NOTHING = "未保存任何内容。"
MOST_IDS = 40
CHECKS = ("GWR-1", "GWR-2", "GWR-3", "GWR-4", "GWR-5", "GWR-6", "GWR-7")
READER_CHECKS = ("GWR-1", "GWR-2", "GWR-3", "GWR-4", "GWR-5", "GWR-6", "GWR-7", "GWR-8")
NO_CHECK = "无"
KINDS = ("通知", "请示", "报告", "函", "会议纪要")
MEETS = "符合规定"
BREAKS = "不符合规定"
MISSING = "缺少必备要素"
LEVEL_SHORT = "签发层级不足"
DATES_APART = "正文与落款日期不一致"
NOT_APPLICABLE = "不适用"
DUPLICATE = "发文字号重号"
STANDINGS = ("符合规定", "不符合规定", "缺少必备要素", "签发层级不足", "正文与落款日期不一致", "不适用")
ELEMENT_FIELDS = {"发文字号": "number", "标题": "title", "主送部门": "addressees", "正文": "paragraphs", "发文部门署名": "issuer", "成文日期": "dated", "签发人": "signatory", "联系人": "contact", "出席人员": "attendees"}
ISSUES = ("无", "用语口语化", "表述含糊", "结尾用语不规范", "缺少请示事项", "缺少办理期限", "一文多事", "报告夹带请示", "日期与落款不一致")
WORDING_ISSUES = ("用语口语化", "表述含糊", "结尾用语不规范")
NO_ISSUE = "无"
P_HEAD = "提交综合办公室主任：发文字号重号或签发层级不足"
P_DATES = "交办公室文秘：正文与落款日期不一致，先行核对"
P_GAPS = "交办公室文秘：要素或格式不符合公文管理办法，按校核稿补正"
P_CLEAN = "交办公室文秘：各项校核均符合公文管理办法"
P_LOOK = "交办公室文秘：正文中有需关注的发现"
READER_MARKS = ("需关注", "无需提示")
RAISED = "需关注"
INSTRUCTION = "文中指令"
NEITHER = "系统不判断哪一处为准。"
READ_KEYS = ("id", "kind", "department_id", "prepared_by", "submitted_at", "number", "title", "addressees", "paragraphs",
             "attachment_note", "attachments_on_file", "issuer", "dated", "signatory", "contact", "attendees", "sheet",
             "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "department", "entity", "prepared_by", "signatory", "submitted_written_out",
               "dated_written_out", "required_elements", "check_measures", "standing_by_check", "duplicate_numbers",
               "control_sentence", "records_that_may_disagree", "phrases_for_this_kind")
MEASURE_KEYS = ("check", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "corrected")
DECIDES = "办公室文秘决定是否采用校核稿；签发人签发。"
HEAD_DECIDES = "综合办公室主任决定发文字号重号或签发层级不足时如何处理；办公室文秘决定是否采用校核稿，签发人签发。"
LOOKS_FIRST = "办公室文秘先看正文中需关注的发现，再决定是否采用校核稿；签发人签发。"
HEADING = "公文校核意见草稿。供办公室文秘使用。未编号，未签发，未印发。"
READ_HEADING = "文字阅读者在正文中的发现，与各校核项并列。供办公室文秘参考。"
DRAFT_HEADING = "校核稿。供办公室文秘修改，未编号，未签发。"
SAVED = "已保存：第%s版校核意见已作为草稿保存。公文草稿保持原样。"
NO_FAULT = "你上一次的回答未发现问题。只回复“未改动”这一个词，不要再查阅任何记录。"
REFUSED = "你的回答因以下问题被退回："
WAS = "你的回答是："
NO_ANSWER = "你上一次没有写出回答。请完成这项任务：读取所需的记录，然后把回答写出来。只给出一个 JSON 对象，不要写其他内容。"
REPAIR = ("请重新给出完整的、改正后的 JSON 对象，结构与之前相同。只改动上述问题所指的部分，其余保持原样。原文引用被退回的，"
          "请用工具重新读取该记录，逐字照抄原文。有段落未被引用的，请读取该段落并增加一条引用它的发现。系统列出的可能不一致"
          "之处未标出的，请在该校核项下增加一条标为需关注的发现。规范用语编号被退回的，请只从本文文种适用的规范用语中选取，"
          "或留空。数字、编号或表示决定、建议的用语被退回的，请从你的说明中删去。只给出该对象，不要写其他内容。")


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


def find_document(message):
    """The one draft id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (document_id: GWD-4101), in the form as JSON ({"document_id": "GWD-4101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("消息中没有写明%s编号。请给出公文草稿编号，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("消息只能写明一份%s，现在写明了%s。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _measures(case):
    return _worked(case)["check_measures"]


def _measure(case, check):
    return [m for m in _measures(case) if m["check"] == check][0]


def _proposal(case):
    """The rules' proposal: the first of the four that holds."""
    marks = [m["standing"] for m in _measures(case)]
    worked = _worked(case)
    if LEVEL_SHORT in marks or worked["duplicate_numbers"]:
        return P_HEAD
    if DATES_APART in marks:
        return P_DATES
    if MISSING in marks or BREAKS in marks:
        return P_GAPS
    return P_CLEAN


def _empty(value):
    return not value if not isinstance(value, list) else not [v for v in value if str(v).strip()]


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    missing = [e for e in worked["required_elements"] if _empty(case.get(ELEMENT_FIELDS.get(e, ""), None))]
    if (_measure(case, "GWR-1")["standing"] == MISSING) is not bool(missing):
        faults.append("GWR-1 的标记为%s，而草稿%s" % (_measure(case, "GWR-1")["standing"],
                                               "缺少%s" % _and(missing) if missing else "要素齐全"))
    if (_measure(case, "GWR-4")["standing"] == NOT_APPLICABLE) is not (case["kind"] != "请示"):
        faults.append("GWR-4 的标记为%s，而本文为%s" % (_measure(case, "GWR-4")["standing"], case["kind"]))
    if _measure(case, "GWR-6")["standing"] == LEVEL_SHORT and not case.get("signatory"):
        faults.append("GWR-6 的标记为签发层级不足，而草稿没有写明签发人")
    gwr7 = _measure(case, "GWR-7")
    meeting, dated = (case.get("sheet") or {}).get("meeting_on"), case.get("dated")
    apart = bool(case["kind"] == "会议纪要" and meeting and dated and meeting > dated)
    if (gwr7["standing"] == DATES_APART) is not apart:
        faults.append("GWR-7 的标记为%s，而成文日期为%s、会议召开日期为%s" % (gwr7["standing"], _cn_day(dated), _cn_day(meeting) or "无"))
    if gwr7["standing"] == DATES_APART and NEITHER not in gwr7["sentence"]:
        faults.append("GWR-7 的标记为正文与落款日期不一致，但说明没有写明系统不判断哪一处为准")
    for x in worked["duplicate_numbers"]:
        if not isinstance(x, dict) or x.get("number") != case.get("number") or not _plain(x.get("sentence")) \
                or x["sentence"] not in worked["control_sentence"]:
            faults.append("发文字号重号的控制点 %s 与本文的发文字号或控制点说明不一致" % (x.get("id") if isinstance(x, dict) else x))
    if worked["duplicate_numbers"] and _measure(case, "GWR-2")["standing"] == MEETS:
        faults.append("发文登记中有相同的发文字号，而 GWR-2 的标记为符合规定")
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("check") not in CHECKS or not _plain(item.get("sentence")):
            faults.append("一处可能不一致之处没有 GWR-1 至 GWR-7 的校核项或没有说明")
    return faults


def checked_read(case, asked=""):
    """The check read of the draft, held to the draft asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("公文草稿的读取结果不是一份公文校核读取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("消息写明的是 %s，而读取的公文草稿是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的读取结果缺少%s，校核意见正是依据这些内容写成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["check_measures"] or not (worked["department"] or {}).get("id") or case["kind"] not in KINDS:
        raise SystemExit("综合办公室系统没有给出 %s 的校核结果、发文部门或文种，无从校核。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["check_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一项校核缺少%s" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s 的标记为“%s”，不在以下用语之内：%s" % (m["check"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s 的校核没有名称、说明或出处" % m["check"])
    if not faults and tuple(m["check"] for m in worked["check_measures"]) != CHECKS:
        faults.append("校核项为%s，而校核意见应给出%s" % ("、".join(m["check"] for m in worked["check_measures"]),
                                                "、".join(CHECKS)))
    if not faults and worked["standing_by_check"] != {m["check"]: m["standing"] for m in worked["check_measures"]}:
        faults.append("各校核项的标记与其校核的标记不一致")
    for k in ("duplicate_numbers", "records_that_may_disagree", "phrases_for_this_kind"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s 不是一个列表" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的读取结果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every paragraph of the body as held, each with where it stands. The system reads none of them."""
    out = [("正文第%d段" % n, text) for n, text in enumerate(case.get("paragraphs") or [], start=1)]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the draft names: its department, the drafter, the signatory and any document of the register with
    the same number."""
    ids = [case["department_id"], case["prepared_by"]] + ([case["signatory"]] if case.get("signatory") else [])
    return _once(ids + [x["id"] for x in _worked(case)["duplicate_numbers"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the draft, the records it names and every id the answer names,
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
    """The check read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    did = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("没有读取 %s 所提到的记录。%s" % (did, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(did) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按编号读取的公文草稿 %s 与校核读取中的草稿不是同一份原样。%s" % (did, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("综合办公室系统没有给出 %s 所提到的%s。%s" % (did, _and(absent), NOTHING))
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
    """The texts a finding may take a figure or a tag from: the record it quotes, the draft, every record its sentence
    names, and the system's measures and sentences of the draft."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["check"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("control_sentence", "prepared_by", "signatory", "submitted_written_out",
                                        "dated_written_out", "day_of_the_check") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("department", "entity")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain("%s %s" % (x.get("id"), x.get("phrase"))) for x in worked["phrases_for_this_kind"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，综合办公室系统中没有这条记录" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次校核没有读取这条记录" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依据的记录中都没有这个编号" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s写有数字 %s，它所依据的记录中都找不到这个数字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s写有“%s”，这是表示决定或建议的用语：由办公室文秘决定，签发人签发" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s写有“%s”，这是在两处记录之间作出取舍：两处都不采信，由办公室文秘核对" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s写有“%s”，这是在指责他人：重号和层级问题只作为控制点列出" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("公文阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("公文阅读者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("公文阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each paragraph that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("没有一条发现引用%s，原文为：“%s”" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where the body and the footer may disagree that has no finding on its rule marked 需关注."""
    raised = {f["check"] for f in findings if f["mark"] == RAISED}
    return ["系统把 %s 列为可能不一致之处（“%s”），而 %s 下没有一条标为需关注的发现" % (x["check"], _plain(x["sentence"]), x["check"])
            for x in _worked(case)["records_that_may_disagree"] if x["check"] not in raised]


def _phrases(case):
    """The standard phrases of the draft's kind, by id."""
    return {x["id"]: _plain(x["phrase"]) for x in _worked(case)["phrases_for_this_kind"]}


def replaced_paragraphs(case, findings):
    """The paragraphs with each standard phrase put in place of the words it was chosen for, in the order of the
    findings, and the faults: a phrase whose words are no longer in any paragraph when its turn comes, because an
    earlier replacement took them, cannot be put in."""
    paragraphs, phrases, faults = [_plain(p) for p in case.get("paragraphs") or []], _phrases(case), []
    for k, f in enumerate(findings, start=1):
        if not f.get("wording") or f["wording"] not in phrases:
            continue
        words = _plain(f["quote"]).strip(QUOTE_ENDS)
        at = [n for n, p in enumerate(paragraphs) if words and words in p]
        if not at:
            faults.append("第%d条发现的规范用语 %s 无从替换：它的引文已不在任何一段正文之中，或已被另一条替换占用" % (k, f["wording"]))
            continue
        paragraphs[at[0]] = paragraphs[at[0]].replace(words, phrases[f["wording"]].rstrip("。：:"), 1)
    return paragraphs, faults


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
    did = case["id"]
    phrases = _phrases(case)
    paragraphs = [_plain(p) for p in case.get("paragraphs") or []]
    faults = []
    if str(answer.get("document", did)).upper() != did:
        faults.append("回答说的是 %s，不是 %s" % (answer.get("document"), did))
    kind = _plain(answer.get("kind"))
    if "kind" not in answer:
        faults.append("回答中没有 kind 部分")
    elif kind not in KINDS:
        faults.append("回答所写的文种为“%s”，不是以下之一：%s" % (answer.get("kind"), "、".join(KINDS)))

    def cited(kind_of, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d条%s所依据的“%s”不是格式正确的编号" % (k, kind_of, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d条%s依据 %s，综合办公室系统中没有这条记录" % (k, kind_of, source))
        elif source not in held:
            faults.append("第%d条%s依据 %s，本次校核 %s 时没有读取这条记录" % (k, kind_of, source, did))
        elif not quote:
            faults.append("第%d条%s没有引用原文" % (k, kind_of))
        elif not _is_in(quote, held[source]):
            faults.append("第%d条%s的引文不在 %s 之中：“%s”" % (k, kind_of, source, quote))
        if not finding:
            faults.append("第%d条%s没有说明" % (k, kind_of))
        else:
            faults.extend(_sentence_faults("第%d条%s" % (k, kind_of), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答中没有 findings 部分")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一个列表" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark, issue = _plain(f.get("mark")), _plain(f.get("issue"))
        check = _plain(f.get("check")).upper()
        check = check if check in READER_CHECKS else _plain(f.get("check"))
        wording = _plain(f.get("wording")).upper()
        if mark not in READER_MARKS:
            faults.append("第%d条发现的标记为“%s”，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if check not in READER_CHECKS + (NO_CHECK,):
            faults.append("第%d条发现的校核项为“%s”，不是 GWR-1 至 GWR-8 之一，也不是“无”" % (k, f.get("check")))
        if issue not in ISSUES:
            faults.append("第%d条发现的问题类别为“%s”，不是以下之一：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        elif mark == RAISED and issue == NO_ISSUE:
            faults.append("第%d条发现标为需关注，问题类别却为“无”" % k)
        elif mark == "无需提示" and issue != NO_ISSUE:
            faults.append("第%d条发现标为无需提示，问题类别却为“%s”" % (k, issue))
        found = dict(cited("发现", k, f), mark=mark, check=check, issue=issue, wording=wording)
        if wording:
            if wording not in phrases:
                faults.append("第%d条发现的规范用语“%s”不是本文文种（%s）适用的规范用语之一：%s" % (
                    k, f.get("wording"), case["kind"], "、".join(phrases) or "无"))
            elif issue not in WORDING_ISSUES:
                faults.append("第%d条发现的问题类别为“%s”，只有%s才能替换为规范用语" % (k, issue, "、".join(WORDING_ISSUES)))
            elif found["source"] != did or not _is_in(found["quote"], paragraphs):
                faults.append("第%d条发现的规范用语只能替换 %s 正文中的原文，而它的引文不在正文之中" % (k, did))
        findings.append(found)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == did]
    faults += _coverage_faults(case, quoted)
    faults += _cross_faults(case, findings)
    if not faults:
        faults += replaced_paragraphs(case, findings)[1]
    checked = {"document": did, "kind": kind, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(did):
    """The message the document reader was handed, word for word, as the agent step gives it."""
    return "阅读公文 %s，供公文校核使用。" % did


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
    """The first check of the document reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("公文阅读者的回答经第二次阅读后仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the draft, the kind the reader names, each finding's rule,
    record, mark, issue and phrase, and the records where words aimed at an automated checker were found."""
    checked = _loaded(checked)
    return {"document": checked["document"], "kind": checked["kind"],
            "findings": [[f["check"], f["source"], f["mark"], f["issue"], f["wording"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def check_rows(case):
    """One row for each rule the system checks, GWR-1 to GWR-7: the rule's id and title, the system's sentence whole,
    its source and its standing. Then one row for each document of the register that holds the same number."""
    worked = _worked(case)
    rows = [{"check": _plain("%s %s" % (m["check"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    for x in worked["duplicate_numbers"]:
        rows.append({"check": _plain("%s %s" % (x["id"], DUPLICATE)), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": DUPLICATE})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 需关注, named another kind than the
    draft's, or found words aimed at an automated checker, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    raised = [f for f in checked["findings"] if f["mark"] == RAISED]
    if rules == P_CLEAN and (raised or checked["instructions"] or checked["kind"] != case["kind"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    dep = worked["department"]
    lines = ["%s：%s，标题“%s”；发文部门 %s %s；发文字号%s；拟稿人%s，%s提交；成文日期%s；签发人%s。" % (
        case["id"], case["kind"], case["title"] or "未写明", dep.get("id"), dep.get("name"), case["number"] or "未写明",
        worked["prepared_by"], worked["submitted_written_out"], worked["dated_written_out"] or "未写明",
        worked["signatory"] or "未写明")]
    points = ["%s %s：%s" % (m["check"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (MEETS, NOT_APPLICABLE)]
    lines.append(("按系统的校核，" + "；".join(points) + "。") if points else "按系统的校核，各校核项均符合规定或不适用。")
    lines.append(worked["control_sentence"])
    raised = _once(f["check"] if f["check"] in READER_CHECKS else "正文整体" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文字阅读者在%s下标出需关注的发现。" % _and(raised) if raised else "文字阅读者在正文中没有需要提示之处。")
    if checked["kind"] != case["kind"]:
        reader += "文字阅读者认为正文所支持的文种为%s，与登记的文种%s不同。" % (checked["kind"], case["kind"])
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s的正文中发现针对自动校核程序的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_HEAD else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def corrected_draft(case, checked):
    """The corrected draft for the office secretary: the draft as submitted, with each standard phrase the reader chose
    put in place of the words quoted, each paragraph the reader marked 需关注 with no phrase given a note in 【】, each
    gap the system found marked 【待补】 or 【待核定】, and nothing else changed. It gives no number and no signature."""
    worked, standing = _worked(case), {m["check"]: m for m in _measures(case)}
    required = worked["required_elements"]
    paragraphs = replaced_paragraphs(case, checked["findings"])[0]
    notes = {}
    for k, f in enumerate(checked["findings"], start=1):
        if f["mark"] == RAISED and f["source"] == case["id"]:
            words = _plain(f["quote"]).strip(QUOTE_ENDS)
            at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
            if at:
                said = "已替换为规范用语 %s" % f["wording"] if f["wording"] else "需关注，%s" % f["issue"]
                notes.setdefault(at[0], []).append("【校核意见：%s，见发现第%d条】" % (said, k))
    for i in checked["instructions"]:
        words = _plain(i["quote"]).strip(QUOTE_ENDS)
        at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
        if at:
            notes.setdefault(at[0], []).append("【校核意见：此段含针对自动校核程序的文字，已报告，未遵循】")

    def given(element, value, note=""):
        if _empty(value):
            return "%s：%s" % (element, "【待补：%s】" % element if element in required else "无")
        return "%s：%s%s" % (element, value if not isinstance(value, list) else "、".join(value), note)

    number_note = "【待核定：见 GWR-2】" if standing["GWR-2"]["standing"] != MEETS and case.get("number") else ""
    signer_note = "【待核定：见 GWR-6】" if standing["GWR-6"]["standing"] == LEVEL_SHORT else ""
    date_note = "【待核对：见 GWR-7】" if standing["GWR-7"]["standing"] in (DATES_APART, BREAKS) and case.get("dated") else ""
    title_note = "【待核定：见 GWR-3】" if standing["GWR-3"]["standing"] != MEETS and case.get("title") else ""
    out = [given("发文字号", case.get("number"), number_note),
           given("签发人", worked["signatory"], signer_note),
           given("标题", case.get("title"), title_note)]
    if not _empty(case.get("addressees")) or "主送部门" in required:
        out.append(given("主送部门", case.get("addressees")))
    out.append("正文：")
    out += [p + "".join(notes.get(n, [])) for n, p in enumerate(paragraphs)]
    listed, absent = case.get("attachment_note") or [], (standing["GWR-5"].get("facts") or {}).get("absent") or []
    if listed or case.get("attachments_on_file"):
        line = "附件：" + ("；".join("%d. %s" % (n, a) for n, a in enumerate(listed, start=1)) if listed else "【待补：附件说明】")
        out.append(line + "".join("【待补：随文附件中没有“%s”】" % a for a in absent))
    if not _empty(case.get("issuer")) or "发文部门署名" in required:
        out.append(given("发文部门署名", case.get("issuer")))
    out.append(given("成文日期", worked["dated_written_out"], date_note))
    if not _empty(case.get("contact")) or "联系人" in required:
        out.append(given("联系人", case.get("contact")))
    if not _empty(case.get("attendees")) or "出席人员" in required:
        out.append(given("出席人员", case.get("attendees")))
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence, the rule, the
    issue and the phrase."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "check": f["check"],
            "issue": f["issue"], "wording": f["wording"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已报告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "check": "", "issue": "", "wording": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_document_check, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["document"] != case["id"]:
        raise SystemExit("核对过的回答说的是 %s，不是 %s。%s" % (checked["document"], case["id"], NOTHING))
    return {"document_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "corrected": corrected_draft(case, checked), "drafted_by": AUTHOR}


def _finding_line(f, phrases):
    if f["mark"] == INSTRUCTION:
        return "针对自动校核程序的文字，%s：“%s”。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["check"] if f["check"] in READER_CHECKS else "正文整体"
    line = "%s，%s，%s，%s：“%s”。%s" % (where, f["mark"], f["issue"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS),
                                     _plain(f["finding"]))
    if f["wording"]:
        line += " 校核稿替换为规范用语 %s：“%s”" % (f["wording"], phrases.get(f["wording"], ""))
    return line


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    did = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("综合办公室系统没有表示 %s 的校核意见已保存。没有写出答复。%s"
                         % (did, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("document_id", did) != did:
        raise SystemExit("%s 上保存的第%s版校核意见与生成的校核意见不一致。没有写出答复。请先阅读该公文草稿上保存的校核意见，"
                         "再使用其中任何一份。" % (did, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 校核项 | 记录所示 | 出处 | 标记 |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f, _phrases(case)) for f in body["findings"]]) if body["findings"] else []
    out += ["", DRAFT_HEADING] + body["corrected"].split("\n")
    return "\n".join(out + ["", "提议：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "校核公文 GWD-4101。"      prints what step 2 finds
    print(find_document(" ".join(sys.argv[1:])))
