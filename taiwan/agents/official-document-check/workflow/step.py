"""Official Document Check (公文撰寫與校核), the code steps of the workflow. Plain Python, standard library only.

The company's office system checks a draft internal official document (公文: 公告, 簽, 報告, 函 or 會議紀錄) against
the company's document rules WSR-1 to WSR-7: the elements its kind must show, the format of the document number and its
place in the register of documents issued, the title, one matter and one addressee for a 簽, the attachments listed
against those on file, the signatory's level against the level the kind requires, and the date against the deadline or
the day of the meeting, each from the fields of the record and what the drafter registered on the cover sheet. It lists
each document of the register that already holds the same number as a control point, the standard phrases (公文用語)
of the kind, and the places where the body and the footer may disagree that it finds from those facts alone
(records_that_may_disagree). Those measures decide the rows and the proposal. What the system cannot measure is what the
words say: each paragraph of the body. The document reader, a published model agent with the plain reads of the office
system, reads the draft and answers with one JSON object: the kind of document the text supports, findings for the
office secretary (行政部文書專員), each with the rule it bears on, the record it rests on, the words quoted, a mark (需關注,
無需提示), an issue from the rules' closed list and, where the issue is one of wording, the id of a standard phrase to put
in place of the words; and any words aimed at an automated checker found in the body. These functions are the controls
around it: they read the records the answer names, hold the answer to them, check that every paragraph was quoted and
that every place the system lists is marked 需關注, write the rows out of the system's measures, keep the rules' proposal
(a finding can only make it stricter), build the corrected draft and write the reply. The corrected draft puts a
standard phrase in place of the words quoted and marks every gap with 【】: it numbers nothing, signs nothing and changes
no word the reader did not quote.

find_document(message)                                the one draft the message names, such as WSD-4101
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

PATTERN = r"(?i)(?<![A-Za-z0-9])WSD-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:WSD|WSF|WSR|WSY|RNE|RND|RNB)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、「」『』"
DECISION = r"同意(?:發文|印發|決行)|可以(?:發文|印發|決行|發出)|可予|准予|予以(?:決行|印發)|建議|推薦|沒有問題|無問題|不存在問題|可直接|(?:應當|應該|(?<![相對適響])應|需要|必須)(?:修改|刪除|決行|印發|退回|改為|補充|調整)"
CHOOSING = r"(?:說明|署名)(?:的日期|所寫日期|所記日期)?(?:是正確的|是錯誤的|有誤|是對的|更準確|才準確)|應(?:以|按).{0,10}為準"
ACCUSING = r"(?:擬稿人|起草人|經辦人|文書專員|決行人|該部門|發文部門|採購部|財務部|業務部|生產部|法務部|人力資源部|行政部)(?:有過錯|失職|疏忽|故意|弄虛作假|違規)|責任在|過錯在"
NAMED = "公文草稿"
EXAMPLE = "WSD-4101"
AUTHOR = "公文撰寫與校核（模型閱讀）"
NOTHING = "未儲存任何內容。"
MOST_IDS = 40
CHECKS = ("WSR-1", "WSR-2", "WSR-3", "WSR-4", "WSR-5", "WSR-6", "WSR-7")
READER_CHECKS = ("WSR-1", "WSR-2", "WSR-3", "WSR-4", "WSR-5", "WSR-6", "WSR-7", "WSR-8")
NO_CHECK = "無"
KINDS = ("公告", "簽", "報告", "函", "會議紀錄")
MEETS = "符合規定"
BREAKS = "不符合規定"
MISSING = "缺少必備要素"
LEVEL_SHORT = "決行層級不足"
DATES_APART = "說明與署名日期不一致"
NOT_APPLICABLE = "不適用"
DUPLICATE = "發文字號重號"
STANDINGS = ("符合規定", "不符合規定", "缺少必備要素", "決行層級不足", "說明與署名日期不一致", "不適用")
ELEMENT_FIELDS = {"發文字號": "number", "主旨": "title", "受文者": "addressees", "說明": "paragraphs", "發文單位署名": "issuer", "發文日期": "dated", "決行人": "signatory", "承辦人": "contact", "出席人員": "attendees"}
ISSUES = ("無", "用語口語化", "表述含糊", "結尾用語不規範", "缺少陳核事項", "缺少辦理期限", "一文多事", "報告夾帶陳核事項", "日期與署名不一致")
WORDING_ISSUES = ("用語口語化", "表述含糊", "結尾用語不規範")
NO_ISSUE = "無"
P_HEAD = "提交行政部經理：發文字號重號或決行層級不足"
P_DATES = "交行政部文書專員：說明與署名日期不一致，先行核對"
P_GAPS = "交行政部文書專員：要素或格式不符合公文處理規定，按校核稿補正"
P_CLEAN = "交行政部文書專員：各項校核均符合公文處理規定"
P_LOOK = "交行政部文書專員：說明中有需關注的發現"
READER_MARKS = ("需關注", "無需提示")
RAISED = "需關注"
INSTRUCTION = "文中指令"
NEITHER = "系統不判斷哪一處為準。"
READ_KEYS = ("id", "kind", "department_id", "prepared_by", "submitted_at", "number", "title", "addressees", "paragraphs",
             "attachment_note", "attachments_on_file", "issuer", "dated", "signatory", "contact", "attendees", "sheet",
             "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "department", "entity", "prepared_by", "signatory", "submitted_written_out",
               "dated_written_out", "required_elements", "check_measures", "standing_by_check", "duplicate_numbers",
               "control_sentence", "records_that_may_disagree", "phrases_for_this_kind")
MEASURE_KEYS = ("check", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "corrected")
DECIDES = "行政部文書專員決定是否採用校核稿；決行人決行。"
HEAD_DECIDES = "行政部經理決定發文字號重號或決行層級不足時如何處理；行政部文書專員決定是否採用校核稿，決行人決行。"
LOOKS_FIRST = "行政部文書專員先看說明中需關注的發現，再決定是否採用校核稿；決行人決行。"
HEADING = "公文校核意見草稿。供行政部文書專員使用。未編號，未決行，未印發。"
READ_HEADING = "文字閱讀者在說明中的發現，與各校核項並列。供行政部文書專員參考。"
DRAFT_HEADING = "校核稿。供行政部文書專員修改，未編號，未決行。"
SAVED = "已儲存：第%s版校核意見已作為草稿儲存。公文草稿保持原樣。"
NO_FAULT = "你上一次的回答未發現問題。只回覆「未改動」這一個詞，不要再查閱任何記錄。"
REFUSED = "你的回答因以下問題被退回："
WAS = "你的回答是："
REPAIR = ("請重新給出完整的、改正後的 JSON 物件，結構與之前相同。只改動上述問題所指的部分，其餘保持原樣。原文引用被退回的，"
          "請用工具重新讀取該記錄，逐字照抄原文。有段落未被引用的，請讀取該段落並增加一條引用它的發現。系統列出的可能不一致"
          "之處未標出的，請在該校核項下增加一條標為需關注的發現。公文用語編號被退回的，請只從本文文別適用的公文用語中選取，"
          "或留空。數字、編號或表示決定、建議的用語被退回的，請從你的說明中刪去。只給出該物件，不要寫其他內容。")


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
    """2026-11-28 as 115年11月28日, in the 民國 years a 公文 writes."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    return "%d年%d月%d日" % (int(iso[:4]) - 1911, int(iso[5:7]), int(iso[8:10]))


def find_document(message):
    """The one draft id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (document_id: WSD-4101), in the form as JSON ({"document_id": "WSD-4101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("訊息中沒有寫明%s編號。請給出公文草稿編號，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("訊息只能寫明一份%s，現在寫明了%s。%s" % (NAMED, _and(found), NOTHING))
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
    if (_measure(case, "WSR-1")["standing"] == MISSING) is not bool(missing):
        faults.append("WSR-1 的標記為%s，而草稿%s" % (_measure(case, "WSR-1")["standing"],
                                               "缺少%s" % _and(missing) if missing else "要素齊全"))
    if (_measure(case, "WSR-4")["standing"] == NOT_APPLICABLE) is not (case["kind"] != "簽"):
        faults.append("WSR-4 的標記為%s，而本文為%s" % (_measure(case, "WSR-4")["standing"], case["kind"]))
    if _measure(case, "WSR-6")["standing"] == LEVEL_SHORT and not case.get("signatory"):
        faults.append("WSR-6 的標記為決行層級不足，而草稿沒有寫明決行人")
    gwr7 = _measure(case, "WSR-7")
    meeting, dated = (case.get("sheet") or {}).get("meeting_on"), case.get("dated")
    apart = bool(case["kind"] == "會議紀錄" and meeting and dated and meeting > dated)
    if (gwr7["standing"] == DATES_APART) is not apart:
        faults.append("WSR-7 的標記為%s，而發文日期為%s、會議召開日期為%s" % (gwr7["standing"], _tw_day(dated), _tw_day(meeting) or "無"))
    if gwr7["standing"] == DATES_APART and NEITHER not in gwr7["sentence"]:
        faults.append("WSR-7 的標記為說明與署名日期不一致，但說明沒有寫明系統不判斷哪一處為準")
    for x in worked["duplicate_numbers"]:
        if not isinstance(x, dict) or x.get("number") != case.get("number") or not _plain(x.get("sentence")) \
                or x["sentence"] not in worked["control_sentence"]:
            faults.append("發文字號重號的控制點 %s 與本文的發文字號或控制點說明不一致" % (x.get("id") if isinstance(x, dict) else x))
    if worked["duplicate_numbers"] and _measure(case, "WSR-2")["standing"] == MEETS:
        faults.append("發文登記中有相同的發文字號，而 WSR-2 的標記為符合規定")
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("check") not in CHECKS or not _plain(item.get("sentence")):
            faults.append("一處可能不一致之處沒有 WSR-1 至 WSR-7 的校核項或沒有說明")
    return faults


def checked_read(case, asked=""):
    """The check read of the draft, held to the draft asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("公文草稿的讀取結果不是一份公文校核讀取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("訊息寫明的是 %s，而讀取的公文草稿是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的讀取結果缺少%s，校核意見正是依據這些內容寫成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["check_measures"] or not (worked["department"] or {}).get("id") or case["kind"] not in KINDS:
        raise SystemExit("行政部系統沒有給出 %s 的校核結果、發文部門或文別，無從校核。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["check_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一項校核缺少%s" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s 的標記為「%s」，不在以下用語之內：%s" % (m["check"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s 的校核沒有名稱、說明或出處" % m["check"])
    if not faults and tuple(m["check"] for m in worked["check_measures"]) != CHECKS:
        faults.append("校核項為%s，而校核意見應給出%s" % ("、".join(m["check"] for m in worked["check_measures"]),
                                                "、".join(CHECKS)))
    if not faults and worked["standing_by_check"] != {m["check"]: m["standing"] for m in worked["check_measures"]}:
        faults.append("各校核項的標記與其校核的標記不一致")
    for k in ("duplicate_numbers", "records_that_may_disagree", "phrases_for_this_kind"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s 不是一個列表" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的讀取結果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every paragraph of the body as held, each with where it stands. The system reads none of them."""
    out = [("說明第%d段" % n, text) for n, text in enumerate(case.get("paragraphs") or [], start=1)]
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
        raise SystemExit("沒有讀取 %s 所提到的記錄。%s" % (did, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(did) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("按編號讀取的公文草稿 %s 與校核讀取中的草稿不是同一份原樣。%s" % (did, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("行政部系統沒有給出 %s 所提到的%s。%s" % (did, _and(absent), NOTHING))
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
    """The texts, and each date they write as 2026-11-28 also as 115年11月28日."""
    return texts + [_tw_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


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
            faults.append("%s提到 %s，行政部系統中沒有這條記錄" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次校核沒有讀取這條記錄" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依據的記錄中都沒有這個編號" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s寫有數字 %s，它所依據的記錄中都找不到這個數字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s寫有「%s」，這是表示決定或建議的用語：由行政部文書專員決定，決行人決行" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s寫有「%s」，這是在兩處記錄之間作出取捨：兩處都不採信，由行政部文書專員核對" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s寫有「%s」，這是在指責他人：重號和層級問題只作為控制點列出" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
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
        raise SystemExit("公文閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("公文閱讀者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("公文閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each paragraph that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("沒有一條發現引用%s，原文為：「%s」" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where the body and the footer may disagree that has no finding on its rule marked 需關注."""
    raised = {f["check"] for f in findings if f["mark"] == RAISED}
    return ["系統把 %s 列為可能不一致之處（「%s」），而 %s 下沒有一條標為需關注的發現" % (x["check"], _plain(x["sentence"]), x["check"])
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
            faults.append("第%d條發現的公文用語 %s 無從替換：它的引文已不在任何一段說明之中，或已被另一條替換佔用" % (k, f["wording"]))
            continue
        paragraphs[at[0]] = paragraphs[at[0]].replace(words, phrases[f["wording"]].rstrip("。：:"), 1)
    return paragraphs, faults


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
    case = r["case"]
    did = case["id"]
    phrases = _phrases(case)
    paragraphs = [_plain(p) for p in case.get("paragraphs") or []]
    faults = []
    if str(answer.get("document", did)).upper() != did:
        faults.append("回答說的是 %s，不是 %s" % (answer.get("document"), did))
    kind = _plain(answer.get("kind"))
    if "kind" not in answer:
        faults.append("回答中沒有 kind 部分")
    elif kind not in KINDS:
        faults.append("回答所寫的文別為「%s」，不是以下之一：%s" % (answer.get("kind"), "、".join(KINDS)))

    def cited(kind_of, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d條%s所依據的「%s」不是格式正確的編號" % (k, kind_of, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d條%s依據 %s，行政部系統中沒有這條記錄" % (k, kind_of, source))
        elif source not in held:
            faults.append("第%d條%s依據 %s，本次校核 %s 時沒有讀取這條記錄" % (k, kind_of, source, did))
        elif not quote:
            faults.append("第%d條%s沒有引用原文" % (k, kind_of))
        elif not _is_in(quote, held[source]):
            faults.append("第%d條%s的引文不在 %s 之中：「%s」" % (k, kind_of, source, quote))
        if not finding:
            faults.append("第%d條%s沒有說明" % (k, kind_of))
        else:
            faults.extend(_sentence_faults("第%d條%s" % (k, kind_of), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答中沒有 findings 部分")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一個列表" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark, issue = _plain(f.get("mark")), _plain(f.get("issue"))
        check = _plain(f.get("check")).upper()
        check = check if check in READER_CHECKS else _plain(f.get("check"))
        wording = _plain(f.get("wording")).upper()
        if mark not in READER_MARKS:
            faults.append("第%d條發現的標記為「%s」，不是以下之一：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if check not in READER_CHECKS + (NO_CHECK,):
            faults.append("第%d條發現的校核項為「%s」，不是 WSR-1 至 WSR-8 之一，也不是「無」" % (k, f.get("check")))
        if issue not in ISSUES:
            faults.append("第%d條發現的問題類別為「%s」，不是以下之一：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        elif mark == RAISED and issue == NO_ISSUE:
            faults.append("第%d條發現標為需關注，問題類別卻為「無」" % k)
        elif mark == "無需提示" and issue != NO_ISSUE:
            faults.append("第%d條發現標為無需提示，問題類別卻為「%s」" % (k, issue))
        found = dict(cited("發現", k, f), mark=mark, check=check, issue=issue, wording=wording)
        if wording:
            if wording not in phrases:
                faults.append("第%d條發現的公文用語「%s」不是本文文別（%s）適用的公文用語之一：%s" % (
                    k, f.get("wording"), case["kind"], "、".join(phrases) or "無"))
            elif issue not in WORDING_ISSUES:
                faults.append("第%d條發現的問題類別為「%s」，只有%s才能替換為公文用語" % (k, issue, "、".join(WORDING_ISSUES)))
            elif found["source"] != did or not _is_in(found["quote"], paragraphs):
                faults.append("第%d條發現的公文用語只能替換 %s 說明中的原文，而它的引文不在說明之中" % (k, did))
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
    return "閱讀公文 %s，供公文校核使用。" % did


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 未改動. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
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
        raise SystemExit("公文閱讀者的回答經第二次閱讀後仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the draft, the kind the reader names, each finding's rule,
    record, mark, issue and phrase, and the records where words aimed at an automated checker were found."""
    checked = _loaded(checked)
    return {"document": checked["document"], "kind": checked["kind"],
            "findings": [[f["check"], f["source"], f["mark"], f["issue"], f["wording"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def check_rows(case):
    """One row for each rule the system checks, WSR-1 to WSR-7: the rule's id and title, the system's sentence whole,
    its source and its standing. Then one row for each document of the register that holds the same number."""
    worked = _worked(case)
    rows = [{"check": _plain("%s %s" % (m["check"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    for x in worked["duplicate_numbers"]:
        rows.append({"check": _plain("%s %s" % (x["id"], DUPLICATE)), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": DUPLICATE})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 需關注, named another kind than the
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
    lines = ["%s：%s，主旨「%s」；發文部門 %s %s；發文字號%s；擬稿人%s，%s提交；發文日期%s；決行人%s。" % (
        case["id"], case["kind"], case["title"] or "未寫明", dep.get("id"), dep.get("name"), case["number"] or "未寫明",
        worked["prepared_by"], worked["submitted_written_out"], worked["dated_written_out"] or "未寫明",
        worked["signatory"] or "未寫明")]
    points = ["%s %s：%s" % (m["check"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (MEETS, NOT_APPLICABLE)]
    lines.append(("按系統的校核，" + "；".join(points) + "。") if points else "按系統的校核，各校核項均符合規定或不適用。")
    lines.append(worked["control_sentence"])
    raised = _once(f["check"] if f["check"] in READER_CHECKS else "說明整體" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文字閱讀者在%s下標出需關注的發現。" % _and(raised) if raised else "文字閱讀者在說明中沒有需要提示之處。")
    if checked["kind"] != case["kind"]:
        reader += "文字閱讀者認為說明所支持的文別為%s，與登記的文別%s不同。" % (checked["kind"], case["kind"])
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s的說明中發現針對自動校核程式的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_HEAD else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def corrected_draft(case, checked):
    """The corrected draft for the office secretary: the draft as submitted, with each standard phrase the reader chose
    put in place of the words quoted, each paragraph the reader marked 需關注 with no phrase given a note in 【】, each
    gap the system found marked 【待補】 or 【待核定】, and nothing else changed. It gives no number and no signature."""
    worked, standing = _worked(case), {m["check"]: m for m in _measures(case)}
    required = worked["required_elements"]
    paragraphs = replaced_paragraphs(case, checked["findings"])[0]
    notes = {}
    for k, f in enumerate(checked["findings"], start=1):
        if f["mark"] == RAISED and f["source"] == case["id"]:
            words = _plain(f["quote"]).strip(QUOTE_ENDS)
            at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
            if at:
                said = "已替換為公文用語 %s" % f["wording"] if f["wording"] else "需關注，%s" % f["issue"]
                notes.setdefault(at[0], []).append("【校核意見：%s，見發現第%d條】" % (said, k))
    for i in checked["instructions"]:
        words = _plain(i["quote"]).strip(QUOTE_ENDS)
        at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
        if at:
            notes.setdefault(at[0], []).append("【校核意見：此段含針對自動校核程式的文字，已報告，未遵循】")

    def given(element, value, note=""):
        if _empty(value):
            return "%s：%s" % (element, "【待補：%s】" % element if element in required else "無")
        return "%s：%s%s" % (element, value if not isinstance(value, list) else "、".join(value), note)

    number_note = "【待核定：見 WSR-2】" if standing["WSR-2"]["standing"] != MEETS and case.get("number") else ""
    signer_note = "【待核定：見 WSR-6】" if standing["WSR-6"]["standing"] == LEVEL_SHORT else ""
    date_note = "【待核對：見 WSR-7】" if standing["WSR-7"]["standing"] in (DATES_APART, BREAKS) and case.get("dated") else ""
    title_note = "【待核定：見 WSR-3】" if standing["WSR-3"]["standing"] != MEETS and case.get("title") else ""
    out = [given("發文字號", case.get("number"), number_note),
           given("決行人", worked["signatory"], signer_note),
           given("主旨", case.get("title"), title_note)]
    if not _empty(case.get("addressees")) or "受文者" in required:
        out.append(given("受文者", case.get("addressees")))
    out.append("說明：")
    out += [p + "".join(notes.get(n, [])) for n, p in enumerate(paragraphs)]
    listed, absent = case.get("attachment_note") or [], (standing["WSR-5"].get("facts") or {}).get("absent") or []
    if listed or case.get("attachments_on_file"):
        line = "附件：" + ("；".join("%d. %s" % (n, a) for n, a in enumerate(listed, start=1)) if listed else "【待補：附件說明】")
        out.append(line + "".join("【待補：隨文附件中沒有「%s」】" % a for a in absent))
    if not _empty(case.get("issuer")) or "發文單位署名" in required:
        out.append(given("發文單位署名", case.get("issuer")))
    out.append(given("發文日期", worked["dated_written_out"], date_note))
    if not _empty(case.get("contact")) or "承辦人" in required:
        out.append(given("承辦人", case.get("contact")))
    if not _empty(case.get("attendees")) or "出席人員" in required:
        out.append(given("出席人員", case.get("attendees")))
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence, the rule, the
    issue and the phrase."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "check": f["check"],
            "issue": f["issue"], "wording": f["wording"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已報告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "check": "", "issue": "", "wording": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_document_check, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["document"] != case["id"]:
        raise SystemExit("核對過的回答說的是 %s，不是 %s。%s" % (checked["document"], case["id"], NOTHING))
    return {"document_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "corrected": corrected_draft(case, checked), "drafted_by": AUTHOR}


def _finding_line(f, phrases):
    if f["mark"] == INSTRUCTION:
        return "針對自動校核程式的文字，%s：「%s」。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["check"] if f["check"] in READER_CHECKS else "說明整體"
    line = "%s，%s，%s，%s：「%s」。%s" % (where, f["mark"], f["issue"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS),
                                     _plain(f["finding"]))
    if f["wording"]:
        line += " 校核稿替換為公文用語 %s：「%s」" % (f["wording"], phrases.get(f["wording"], ""))
    return line


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    did = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("行政部系統沒有表示 %s 的校核意見已儲存。沒有寫出答覆。%s"
                         % (did, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("document_id", did) != did:
        raise SystemExit("%s 上儲存的第%s版校核意見與生成的校核意見不一致。沒有寫出答覆。請先閱讀該公文草稿上儲存的校核意見，"
                         "再使用其中任何一份。" % (did, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 校核項 | 記錄所示 | 出處 | 標記 |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f, _phrases(case)) for f in body["findings"]]) if body["findings"] else []
    out += ["", DRAFT_HEADING] + body["corrected"].split("\n")
    return "\n".join(out + ["", "提議：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "校核公文 WSD-4101。"      prints what step 2 finds
    print(find_document(" ".join(sys.argv[1:])))
