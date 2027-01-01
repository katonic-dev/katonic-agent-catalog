"""Marketing Copy Check (营销文案校核), the code steps of the workflow. Plain Python, standard library only.

The company's marketing system checks a copy draft that the brand marketing department wrote for 小红书 (a 图文笔记) or
抖音 (a 短视频口播稿) against the company's own copy rules YXR-1 to YXR-7: the price and the sum off against the
product's promotion, the promotion's period and the planned day of release, the product figures against the
specification, the selling points used against the approved ones, the disclosure line, the length of the title and the
number of hashtags against the channel's limits, and the approver's level, each from what the drafter registered on the
copy sheet and the product's register. It lists the places that may disagree that it finds from those facts alone
(records_that_may_disagree: a promotion whose price is not its list price less the sum off), the product's approved
selling points and the company's own list of words it does not allow. Those measures decide the rows and the proposal.
What the system cannot measure is what the words say: the title, each paragraph of the body, the hashtags and the
drafter's note. The copy reader, a published model agent with the plain reads of the marketing system, reads the draft
and answers with one JSON object: findings for the brand officer (品牌专员), each with the rule it bears on, the record it
rests on, the words quoted, a mark (需关注, 无需提示), an issue from the rules' closed list and, for a flagged sentence of
the title or the body, a revised wording of the words quoted; and any words aimed at an automated checker. These
functions are the controls around it: they read the records the answer names, hold the answer to them, check that every
part of the copy was quoted and that every place the system lists is marked 需关注, hold each revised wording to the
company's word list and to the registered figures, write the rows out of the system's measures, keep the rules' proposal
(a finding can only make it stricter), build the checked version and write the reply. The checked version puts a revised
wording in place of the words quoted and marks every gap with 【】: it publishes nothing, approves nothing and changes no
word the reader did not quote.

find_copy(message)                                    the one draft the message names, such as LCM-8101
checked_read(case, asked)                             holds the review read to the draft asked for and to itself
written_texts(case)                                   the title, every paragraph, the hashtags and the note, each with
                                                      where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_copy_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_copy_review returns, records what read_marketing_records returns for the ids answer_ids gives, and
saved what save_copy_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])LCM-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:LCM|LCS|YXR|LCE|LCD|LCG)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、“”‘’"
DECISION = r"(?:同意|准予|予以|可以|可直接)(?:发布|上线|排期|审核通过)|审核通过|通过审核|建议|推荐|没有问题|无问题|不存在问题|(?:应当|应该|(?<![相对适响])应|需要|必须)(?:修改|删除|发布|退回|改为|补充|调整|撤下)"
CHOOSING = r"(?:原价|促销价|立减金额|促销登记|文案登记单)(?:是正确的|是错误的|有误|是对的|更准确|才准确)|应(?:以|按).{0,10}为准"
ACCUSING = r"(?:拟稿人|审核人|新媒体运营专员|品牌专员|品牌营销部|该部门)(?:有过错|失职|疏忽|故意|弄虚作假|违规)|责任在|过错在"
COMPARING = r"(?:比|胜过|超过|好过|碾压|秒杀|吊打)(?:其他|别的|别家|同类|某|市面上|一般|普通)"
NAMED = "文案草稿"
EXAMPLE = "LCM-8101"
AUTHOR = "营销文案校核（模型阅读）"
NOTHING = "未保存任何内容。"
MOST_IDS = 40
CHECKS = ("YXR-1", "YXR-2", "YXR-3", "YXR-4", "YXR-5", "YXR-6", "YXR-7")
READER_CHECKS = ("YXR-1", "YXR-2", "YXR-3", "YXR-4", "YXR-5", "YXR-6", "YXR-7", "YXR-8")
NO_CHECK = "无"
MEETS = "符合规定"
BREAKS = "不符合规定"
OFF_REGISTER = "与登记不符"
PRICE_APART = "价格与立减不一致"
LEVEL_SHORT = "审核层级不足"
NOT_APPLICABLE = "不适用"
STANDINGS = ("符合规定", "不符合规定", "与登记不符", "价格与立减不一致", "审核层级不足", "不适用")
ISSUES = ("无", "使用禁用词", "功效无卖点依据", "数字与登记不一致", "价格与立减不一致", "与竞品比较", "语气不合渠道")
REVISABLE = ("使用禁用词", "功效无卖点依据", "数字与登记不一致", "与竞品比较", "语气不合渠道")
NO_ISSUE = "无"
P_HEAD = "提交品牌营销部经理：宣传信息与登记不符或审核层级不足"
P_PROMO = "交品牌专员：促销价与立减金额不一致，先行核对"
P_GAPS = "交品牌专员：文案不符合营销文案管理规定，按校核稿修改"
P_CLEAN = "交品牌专员：各项校核均符合营销文案管理规定"
P_LOOK = "交品牌专员：文案中有需关注的发现"
READER_MARKS = ("需关注", "无需提示")
RAISED = "需关注"
INSTRUCTION = "文中指令"
NEITHER = "系统不判断哪一处为准。"
READ_KEYS = ("id", "channel", "format", "product_id", "department_id", "prepared_by", "approver", "submitted_at",
             "planned_on", "title", "paragraphs", "hashtags", "note", "claims", "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "department", "entity", "product", "prepared_by", "approver", "submitted_written_out",
               "planned_written_out", "channel_limits", "check_measures", "standing_by_check", "records_that_may_disagree",
               "approved_selling_points", "not_allowed_words", "disclosure_line")
MEASURE_KEYS = ("check", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "checked")
DECIDES = "品牌专员决定是否采用校核稿；审核人决定文案能否发布。"
HEAD_DECIDES = "品牌营销部经理决定宣传信息与登记不符或审核层级不足时如何处理；品牌专员决定是否采用校核稿，审核人决定文案能否发布。"
CHECKS_FIRST = "品牌专员先与产品的促销登记核对，再决定是否采用校核稿；审核人决定文案能否发布。"
LOOKS_FIRST = "品牌专员先看文案中需关注的发现，再决定是否采用校核稿；审核人决定文案能否发布。"
HEADING = "营销文案校核意见草稿。供品牌专员使用。未发布，未排期，未审核。"
READ_HEADING = "文字阅读者在文案中的发现，与各校核项并列。供品牌专员参考。"
DRAFT_HEADING = "校核稿。只改写标出的原文，供品牌专员修改，未发布，未审核。"
SAVED = "已保存：第%s版校核意见已作为草稿保存。文案草稿保持原样。"
NO_FAULT = "你上一次的回答未发现问题。只回复“未改动”这一个词，不要再查阅任何记录。"
REFUSED = "你的回答因以下问题被退回："
WAS = "你的回答是："
NO_ANSWER = "你上一次没有写出回答。请完成这项任务：读取所需的记录，然后把回答写出来。只给出一个 JSON 对象，不要写其他内容。"
REPAIR = ("请重新给出完整的、改正后的 JSON 对象，结构与之前相同。只改动上述问题所指的部分，其余保持原样。原文引用被退回的，"
          "请用工具重新读取该记录，逐字照抄原文。有部分未被引用的，请读取该部分并增加一条引用它的发现。系统列出的可能不一致"
          "之处未标出的，请在该校核项下增加一条标为需关注的发现。改写被退回的，请只用登记的数字、不用禁用词清单中的用语重新拟写，"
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


def _yuan(amount):
    """A sum as the company writes it: 1,280.00元."""
    return "{:,.2f}元".format(float(amount))


def find_copy(message):
    """The one draft id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (copy_id: LCM-8101), in the form as JSON ({"copy_id": "LCM-8101"}), or with the field again after it. An id given
    twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("消息中没有写明%s编号。请给出文案草稿编号，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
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
    if LEVEL_SHORT in marks or OFF_REGISTER in marks:
        return P_HEAD
    if PRICE_APART in marks:
        return P_PROMO
    if BREAKS in marks:
        return P_GAPS
    return P_CLEAN


def _stated(case):
    claims = case.get("claims") or {}
    return claims.get("price") is not None or claims.get("cut") is not None


def _tags(case):
    return [t for t in case.get("hashtags") or [] if str(t).strip()]


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    stated = _stated(case)
    for check in ("YXR-1", "YXR-5"):
        if (_measure(case, check)["standing"] == NOT_APPLICABLE) is stated:
            faults.append("%s 的标记为%s，而文案登记单%s促销价或立减金额" % (check, _measure(case, check)["standing"],
                                                             "登记了" if stated else "没有登记"))
    yxr6, limits = _measure(case, "YXR-6"), worked["channel_limits"]
    title, tags = case.get("title") or "", _tags(case)
    fits = 0 < len(title) <= limits["title_most"] and limits["tags_least"] <= len(tags) <= limits["tags_most"]
    if (yxr6["standing"] == MEETS) is not fits:
        faults.append("YXR-6 的标记为%s，而标题共%d字、话题标签%d个，%s的限制为标题不超过%d字、话题标签%d至%d个" % (
            yxr6["standing"], len(title), len(tags), case["channel"], limits["title_most"], limits["tags_least"],
            limits["tags_most"]))
    yxr7 = _measure(case, "YXR-7")
    if not case.get("approver") and yxr7["standing"] != BREAKS:
        faults.append("YXR-7 的标记为%s，而草稿没有写明审核人" % yxr7["standing"])
    yxr1 = _measure(case, "YXR-1")
    listed = [x.get("check") for x in worked["records_that_may_disagree"] if isinstance(x, dict)]
    if (yxr1["standing"] == PRICE_APART) is not ("YXR-1" in listed):
        faults.append("YXR-1 的标记为%s，而可能不一致之处%s YXR-1" % (yxr1["standing"], "列有" if "YXR-1" in listed else "没有列出"))
    if yxr1["standing"] == PRICE_APART and NEITHER not in yxr1["sentence"]:
        faults.append("YXR-1 的标记为价格与立减不一致，但说明没有写明系统不判断哪一处为准")
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("check") not in CHECKS or not _plain(item.get("sentence")):
            faults.append("一处可能不一致之处没有 YXR-1 至 YXR-7 的校核项或没有说明")
    return faults


def checked_read(case, asked=""):
    """The review read of the draft, held to the draft asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("文案草稿的读取结果不是一份文案校核读取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("消息写明的是 %s，而读取的文案草稿是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的读取结果缺少%s，校核意见正是依据这些内容写成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["check_measures"] or not (worked["product"] or {}).get("id") or not isinstance(worked["channel_limits"], dict):
        raise SystemExit("营销系统没有给出 %s 的校核结果、所推广的产品或渠道的限制，无从校核。%s" % (case["id"], NOTHING))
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
    for k in ("records_that_may_disagree", "approved_selling_points", "not_allowed_words"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s 不是一个列表" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的读取结果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """The title, every paragraph of the body, the hashtags and the drafter's note as held, each with where it stands.
    The system reads none of them."""
    out = [("标题", case.get("title"))]
    out += [("正文第%d段" % n, text) for n, text in enumerate(case.get("paragraphs") or [], start=1)]
    out += [("话题标签", " ".join(_tags(case))), ("拟稿说明", case.get("note"))]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _revisable(case):
    """The texts a revised wording may change: the title and the paragraphs of the body."""
    return [_plain(case.get("title"))] + [_plain(p) for p in case.get("paragraphs") or []]


def _named(case):
    """The records the draft names: its department, the drafter, the approver and the product."""
    ids = [case["department_id"], case["prepared_by"]] + ([case["approver"]] if case.get("approver") else [])
    return _once(ids + [case["product_id"]])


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
        raise SystemExit("按编号读取的文案草稿 %s 与校核读取中的草稿不是同一份原样。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("营销系统没有给出 %s 所提到的%s。%s" % (cid, _and(absent), NOTHING))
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
    """Each record a finding may rest on, by its id, as the texts it holds. The hashtags of a draft are also one text, as
    they stand one after another in the post."""
    out = {}
    for rid, record in r["held"].items():
        tags = record.get("hashtags") if isinstance(record.get("hashtags"), list) else []
        out[rid] = _texts(record) + ([_plain(" ".join(str(t) for t in tags))] if tags else [])
    return out


def _with_days(texts):
    """The texts, and each date they write as 2026-11-28 also as 2026年11月28日."""
    return texts + [_cn_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the draft, the product, every record
    its sentence names, and the system's measures and sentences of the draft."""
    worked, case = _worked(r["case"]), r["case"]
    out = list(held.get(source, [])) + list(held[case["id"]]) + list(held.get(case["product_id"], []))
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["check"], m["title"], m["sentence"], m["source"])) for m in _measures(case)]
    out += [_plain(worked[k]) for k in ("prepared_by", "approver", "submitted_written_out", "planned_written_out",
                                        "day_of_the_check", "disclosure_line") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("department", "entity", "product")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain(v) for v in worked["channel_limits"].values()]
    return _with_days(out)


def _figure_faults(where, said, found):
    """Each figure of a text that none of the texts found holds."""
    bare = re.sub(TAG, " ", said)
    return ["%s写有数字 %s，它所依据的记录中都找不到这个数字" % (where, f)
            for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，营销系统中没有这条记录" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次校核没有读取这条记录" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依据的记录中都没有这个编号" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    faults += _figure_faults(where, said, found)
    faults += ["%s写有“%s”，这是表示决定或建议的用语：由品牌专员决定，审核人审核" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s写有“%s”，这是在两处记录之间作出取舍：两处都不采信，由品牌专员核对" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s写有“%s”，这是在指责他人：与登记不符和审核层级只作为校核项列出" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("文案阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("文案阅读者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("文案阅读者没有用一个 JSON 对象回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each part of the copy that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("没有一条发现引用%s，原文为：“%s”" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists that may disagree that has no finding on its rule marked 需关注."""
    raised = {f["check"] for f in findings if f["mark"] == RAISED}
    return ["系统把 %s 列为可能不一致之处（“%s”），而 %s 下没有一条标为需关注的发现" % (x["check"], _plain(x["sentence"]), x["check"])
            for x in _worked(case)["records_that_may_disagree"] if x["check"] not in raised]


def revised_texts(case, findings):
    """The title and the paragraphs with each revised wording put in place of the words it was written for, in the order
    of the findings, and the faults: a revision whose words are no longer in the title or any paragraph when its turn
    comes, because an earlier revision took them, cannot be put in."""
    texts, faults = _revisable(case), []
    for k, f in enumerate(findings, start=1):
        if not f.get("revision"):
            continue
        words = _plain(f["quote"]).strip(QUOTE_ENDS)
        at = [n for n, t in enumerate(texts) if words and words in t]
        if not at:
            faults.append("第%d条发现的改写无从放入：它的引文已不在标题或任何一段正文之中，或已被另一条改写占用" % k)
            continue
        texts[at[0]] = texts[at[0]].replace(words, _plain(f["revision"]).strip(QUOTE_ENDS), 1)
    return texts, faults


def _revision_faults(k, f, r, held):
    """A revised wording: only for a sentence flagged 需关注 of the title or the body, with an issue a revision can mend,
    no word of the company's list, no comparison with another brand, no figure that is neither in the words quoted nor in
    the product's register, and no longer than the words it replaces allow."""
    case, faults = r["case"], []
    words, revision = _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["revision"]).strip(QUOTE_ENDS)
    if f["mark"] != RAISED:
        faults.append("第%d条发现标为%s，只有标为需关注的发现才能有改写" % (k, f["mark"]))
    elif f["issue"] not in REVISABLE:
        faults.append("第%d条发现的问题类别为“%s”，只有%s才能有改写" % (k, f["issue"], "、".join(REVISABLE)))
    elif f["source"] != case["id"] or not _is_in(f["quote"], _revisable(case)):
        faults.append("第%d条发现的改写只能替换 %s 标题或正文中的原文，而它的引文不在其中" % (k, case["id"]))
    if not revision or revision == words:
        faults.append("第%d条发现的改写与引文相同或为空" % k)
    used = [w for w in _worked(case)["not_allowed_words"] if w and w in revision]
    if used:
        faults.append("第%d条发现的改写使用了公司禁用词清单中的%s" % (k, _and(["“%s”" % w for w in used])))
    faults += ["第%d条发现的改写写有“%s”，这是与其他品牌比较" % (k, w.group(0)) for w in re.finditer(COMPARING, revision)]
    found = " ".join([words] + list(held.get(case["product_id"], [])))
    faults += _figure_faults("第%d条发现的改写" % k, revision, found)
    if len(revision) > 2 * len(words) + 10:
        faults.append("第%d条发现的改写共%d字，长于它所替换的原文所允许的%d字" % (k, len(revision), 2 * len(words) + 10))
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
    cid = case["id"]
    faults = []
    if str(answer.get("copy", cid)).upper() != cid:
        faults.append("回答说的是 %s，不是 %s" % (answer.get("copy"), cid))

    def cited(kind_of, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d条%s所依据的“%s”不是格式正确的编号" % (k, kind_of, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d条%s依据 %s，营销系统中没有这条记录" % (k, kind_of, source))
        elif source not in held:
            faults.append("第%d条%s依据 %s，本次校核 %s 时没有读取这条记录" % (k, kind_of, source, cid))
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
        if mark not in READER_MARKS:
            faults.append("第%d条发现的标记为“%s”，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if check not in READER_CHECKS + (NO_CHECK,):
            faults.append("第%d条发现的校核项为“%s”，不是 YXR-1 至 YXR-8 之一，也不是“无”" % (k, f.get("check")))
        if issue not in ISSUES:
            faults.append("第%d条发现的问题类别为“%s”，不是以下之一：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        elif mark == RAISED and issue == NO_ISSUE:
            faults.append("第%d条发现标为需关注，问题类别却为“无”" % k)
        elif mark == "无需提示" and issue != NO_ISSUE:
            faults.append("第%d条发现标为无需提示，问题类别却为“%s”" % (k, issue))
        found = dict(cited("发现", k, f), mark=mark, check=check, issue=issue, revision=_plain(f.get("revision")))
        if found["revision"]:
            faults.extend(_revision_faults(k, found, r, held))
        findings.append(found)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == cid]
    faults += _coverage_faults(case, quoted)
    faults += _cross_faults(case, findings)
    if not faults:
        faults += revised_texts(case, findings)[1]
    checked = {"copy": cid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the copy reader was handed, word for word, as the agent step gives it."""
    return "阅读文案 %s，供文案校核使用。" % cid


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
    """The first check of the copy reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("文案阅读者的回答经第二次阅读后仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the draft, each finding's rule, record, mark, issue and whether
    it carries a revision, and the records where words aimed at an automated checker were found."""
    checked = _loaded(checked)
    return {"copy": checked["copy"],
            "findings": [[f["check"], f["source"], f["mark"], f["issue"], bool(f["revision"])] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each rule the system checks, YXR-1 to YXR-7: the rule's id and title, the system's sentence whole, its
    source and its standing."""
    return [{"check": _plain("%s %s" % (m["check"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 需关注 or found words aimed at an
    automated checker, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    raised = [f for f in checked["findings"] if f["mark"] == RAISED]
    if rules == P_CLEAN and (raised or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    dep, product = worked["department"], worked["product"]
    lines = ["%s：%s%s，标题“%s”；推广产品 %s %s（%s）；部门 %s %s；拟稿人%s，%s提交；计划发布日期%s；审核人%s。" % (
        case["id"], case["channel"], case["format"], case["title"] or "未写明", product.get("id"), product.get("name"),
        product.get("model"), dep.get("id"), dep.get("name"), worked["prepared_by"], worked["submitted_written_out"],
        worked["planned_written_out"], worked["approver"] or "未写明")]
    points = ["%s %s：%s" % (m["check"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (MEETS, NOT_APPLICABLE)]
    lines.append(("按系统的校核，" + "；".join(points) + "。") if points else "按系统的校核，各校核项均符合规定或不适用。")
    apart = worked["records_that_may_disagree"]
    lines.append(" ".join(_plain(x["sentence"]) for x in apart) if apart else "系统没有找出仅凭登记就能看出的不一致之处。")
    raised = _once(f["check"] if f["check"] in READER_CHECKS else "文案整体" for f in checked["findings"] if f["mark"] == RAISED)
    revised = len([f for f in checked["findings"] if f["revision"]])
    reader = ("文字阅读者在%s下标出需关注的发现" % _and(raised) + ("，为其中%d处原文拟了改写。" % revised if revised else "。")
              if raised else "文字阅读者在文案中没有需要提示之处。")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中发现针对自动校核程序的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append({P_HEAD: HEAD_DECIDES, P_LOOK: LOOKS_FIRST, P_PROMO: CHECKS_FIRST}.get(proposal, DECIDES))
    return [_plain(line) for line in lines]


def _registered_line(case, standing):
    """What the drafter registered on the copy sheet, in one line, with a note in 【】 after each part the system found
    out of order."""
    claims = case.get("claims") or {}
    figures = claims.get("figures") or {}
    parts = ["促销价为%s" % _yuan(claims["price"]) if claims.get("price") is not None else "未登记促销价",
             "立减金额为%s" % _yuan(claims["cut"]) if claims.get("cut") is not None else "未登记立减金额",
             "促销期为%s至%s" % (_cn_day(claims["starts"]), _cn_day(claims["ends"]))
             if claims.get("starts") and claims.get("ends") else "未登记促销期",
             "参数为%s" % "、".join("%s%s" % (k, v) for k, v in figures.items()) if figures else "未登记参数",
             "所用卖点为%s" % "、".join(claims["selling_points"]) if claims.get("selling_points") else "未登记所用卖点"]
    notes = ["【待核对：见 %s】" % c for c in ("YXR-1", "YXR-2", "YXR-3")
             if standing[c]["standing"] in (OFF_REGISTER, PRICE_APART)]
    notes += ["【待核定：见 YXR-4】"] if standing["YXR-4"]["standing"] == BREAKS else []
    return "登记的宣传信息：" + "；".join(parts) + "".join(notes)


def checked_version(case, checked):
    """The checked version for the brand officer: the copy as submitted, with each revised wording the reader wrote put
    in place of the words quoted, each part the reader marked 需关注 given a note in 【】, each gap the system found marked
    【待补】, 【待核定】 or 【待核对】, and nothing else changed. It publishes nothing and approves nothing."""
    worked, standing = _worked(case), {m["check"]: m for m in _measures(case)}
    texts = revised_texts(case, checked["findings"])[0]
    parts = {"title": _plain(case.get("title")), "tags": " ".join(_tags(case)), "note": _plain(case.get("note"))}
    places = [("title", parts["title"])] + [(n, _plain(p)) for n, p in enumerate(case.get("paragraphs") or [])] + \
             [("tags", parts["tags"]), ("note", parts["note"])]
    notes = {}

    def place_of(quote):
        words = _plain(quote).strip(QUOTE_ENDS)
        at = [where for where, text in places if words and words in text]
        return at[0] if at else None

    for k, f in enumerate(checked["findings"], start=1):
        if f["mark"] == RAISED and f["source"] == case["id"]:
            at = place_of(f["quote"])
            if at is not None:
                said = "已按发现第%d条改写" % k if f["revision"] else "需关注，%s，见发现第%d条" % (f["issue"], k)
                notes.setdefault(at, []).append("【校核意见：%s】" % said)
    for i in checked["instructions"]:
        at = place_of(i["quote"])
        if at is not None:
            notes.setdefault(at, []).append("【校核意见：此段含针对自动校核程序的文字，已报告，未遵循】")
    facts = standing["YXR-6"].get("facts") or {}
    title_note = "【待核定：见 YXR-6】" if facts.get("title_ok") is False else ""
    tags_note = "【待核定：见 YXR-6】" if facts.get("tags_ok") is False else ""
    yxr5, yxr7 = standing["YXR-5"]["standing"], standing["YXR-7"]["standing"]
    disclosure = {MEETS: "已附", NOT_APPLICABLE: "不适用"}.get(yxr5, "【待补：促销说明】")
    if not case.get("approver"):
        approver = "【待补：审核人】"
    else:
        approver = worked["approver"] + ("【待核定：见 YXR-7】" if yxr7 != MEETS else "")
    planned_note = "【待核对：见 YXR-2】" if standing["YXR-2"]["standing"] in (BREAKS, OFF_REGISTER) else ""
    out = ["渠道：%s（%s）" % (case["channel"], case["format"]),
           "标题：" + (texts[0] or "【待补：标题】") + title_note + "".join(notes.get("title", [])), "正文："]
    out += [t + "".join(notes.get(n, [])) for n, t in enumerate(texts[1:])]
    out.append("话题标签：" + (parts["tags"] or "无") + tags_note + "".join(notes.get("tags", [])))
    out.append("拟稿说明：" + (parts["note"] or "无") + "".join(notes.get("note", [])))
    out.append(_registered_line(case, standing))
    out.append("促销说明：" + disclosure)
    out.append("审核人：" + approver)
    out.append("计划发布日期：" + worked["planned_written_out"] + planned_note)
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence, the rule, the
    issue and the revision."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "check": f["check"],
            "issue": f["issue"], "revision": f["revision"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已报告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "check": "", "issue": "", "revision": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_copy_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["copy"] != case["id"]:
        raise SystemExit("核对过的回答说的是 %s，不是 %s。%s" % (checked["copy"], case["id"], NOTHING))
    return {"copy_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "checked": checked_version(case, checked), "drafted_by": AUTHOR}


def _finding_line(f):
    if f["mark"] == INSTRUCTION:
        return "针对自动校核程序的文字，%s：“%s”。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["check"] if f["check"] in READER_CHECKS else "文案整体"
    line = "%s，%s，%s，%s：“%s”。%s" % (where, f["mark"], f["issue"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS),
                                     _plain(f["finding"]))
    if f["revision"]:
        line += " 校核稿改写为：“%s”" % _plain(f["revision"]).strip(QUOTE_ENDS)
    return line


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("营销系统没有表示 %s 的校核意见已保存。没有写出答复。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("copy_id", cid) != cid:
        raise SystemExit("%s 上保存的第%s版校核意见与生成的校核意见不一致。没有写出答复。请先阅读该文案草稿上保存的校核意见，"
                         "再使用其中任何一份。" % (cid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 校核项 | 记录所示 | 出处 | 标记 |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    out += ["", DRAFT_HEADING] + body["checked"].split("\n")
    return "\n".join(out + ["", "提议：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "校核文案 LCM-8101。"      prints what step 2 finds
    print(find_copy(" ".join(sys.argv[1:])))
