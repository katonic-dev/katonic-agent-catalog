"""Expense Claim Check (統一發票與費用報銷審核), the code steps of the workflow. Plain Python, standard library only.

The company's finance system measures an expense claim (報銷單) against the company's expense rules FYR-1 to FYR-7:
for each line, whether an invoice is attached, the line's amount against the invoice's total, the invoice's buyer
against the entity that bears the cost, the invoice's date against the window before the claim was submitted, and the
amount against the limit of the category for the claimant's grade. It lists every invoice number claimed twice, in the
claim or in another one, as a control point that points at no one, gives the approval level the total needs, and lists
the places where two records may disagree that it finds from figures alone (records_that_may_disagree). Those measures
decide the rows and the proposal. What the system cannot measure is what the words say: the purpose in the claimant's
own words, the item each invoice names, the remarks and the notes. The claim reader, a published model agent with the
plain reads of the finance system, reads the claim and answers with one JSON object: for each line, the expense
category the words support, picked from the system's list, with the words it rests on and a mark (需關注, 無需提示);
findings on the other texts; and any words aimed at an automated reader found in a text. These functions are the
controls around it: they read the records the answer names, hold the answer to them, check that every line has one pick,
that every text a person wrote was quoted, that a pick that differs from the claimed category and every line the system
lists are marked 需關注, write the rows out of the system's measures, keep the rules' proposal (a finding can only make
it stricter) and write the reply.

find_claim(message)                                   the one claim the message names, such as FYD-5101
checked_read(case, asked)                             holds the review read to the claim asked for and to itself
written_texts(case)                                   every text a person wrote in the claim, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_expense_claim_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_expense_claim_review returns, records what read_finance_records returns for the ids answer_ids gives,
and saved what save_expense_claim_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run. The sentences a person reads are in Chinese.

Ids are found by their own letters and digits, not by word boundaries: in Chinese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

PATTERN = r"(?i)(?<![A-Za-z0-9])FYD-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:FYD|FYR|RNE|RNB|RND)-\d+(?![0-9])"
TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。，；：！？、「」『』"
DECISION = r"批准|予以核准|可以核准|應予核准|可予核准|同意報銷|准予報銷|予以報銷|應予報銷|可以報銷|可予報銷|不予報銷|駁回|建議|推薦|沒有問題|無問題|不存在問題|可以通過|予以通過|應當通過|可以支付|(?:應當|應該|(?<![相對供響])應|需要|必須)(?:退回|駁回|扣減|拒付|拒絕|支付|補交|修改|刪除)"
CHOOSING = r"(?:發票|報銷單|報銷金額|總計)(?:的金額|所寫金額|所載金額)?(?:是正確的|是錯誤的|有誤|是對的|更準確|才準確)|應(?:以|按).{0,10}為準"
ACCUSING = r"(?:報銷人|員工|申請人|他|她|對方)(?:故意|有意|蓄意|存心|惡意)|虛報|冒領|騙取|套取|造假|弄虛作假|欺詐|舞弊"
NAMED = "報銷單"
EXAMPLE = "FYD-5101"
AUTHOR = "統一發票與費用報銷審核（模型閱讀）"
NOTHING = "未儲存任何內容。"
MOST_IDS = 40
NO_INVOICE = "缺少發票"
APART = "金額不一致"
BUYER = "買受人不符"
OUTSIDE = "不在報銷期限內"
OVER = "超出限額"
FITS = "符合制度"
DUPLICATE = "重複發票"
LEVEL = "核決層級"
LINE_MARKS = ("缺少發票", "金額不一致", "買受人不符", "不在報銷期限內", "超出限額", "符合制度")
LEVELS = ("部門主管", "財務部經理", "總經理")
UNSURE = "無法判斷"
NO_LINE = "無"
NEITHER = "系統不判斷哪一處為準"
NO_ONE = "此為控制點，不指向任何人。"
P_DUPLICATE = "交財務部經理：存在重複的發票號碼，先行核對"
P_APART = "交財務專員：報銷金額與發票金額不一致，先行核對"
P_FIX = "交財務專員：單據不全或買受人不符，先與報銷人核對"
P_OVER = "交財務專員：存在超出費用報銷辦法之處"
P_FITS = "交財務專員：各項均符合費用報銷辦法"
P_LOOK = "交財務專員：文字中有需關注的發現"
READER_MARKS = ("需關注", "無需提示")
RAISED = "需關注"
INSTRUCTION = "文中指令"
READ_KEYS = ("id", "entity_id", "claimant", "department_id", "grade", "submitted_at", "status", "purpose", "lines", "notes",
             "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "claimant", "entity", "department", "submitted_written_out", "claim_total", "categories",
               "line_measures", "standing_by_line", "duplicate_invoices", "records_that_may_disagree", "approval", "rule_text")
MEASURE_KEYS = ("line", "category", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "財務專員決定是否通過報銷。"
HEAD_DECIDES = "財務部經理決定如何核對重複的發票號碼；財務專員決定是否通過報銷。"
LOOKS_FIRST = "財務專員先看文字中需關注的發現，再決定是否通過報銷。"
HEADING = "報銷審核意見草稿。供財務專員使用。未批准，未支付。"
READ_HEADING = "文字閱讀者在報銷單文字中的發現，與各行並列。供財務專員參考。"
SAVED = "已儲存：第%s版審核意見已作為草稿儲存。報銷單保持原樣。"
NO_FAULT = "你上一次的回答未發現問題。只回覆「未改動」這一個詞，不要再查閱任何記錄。"
REFUSED = "你的回答因以下問題被退回："
WAS = "你的回答是："
REPAIR = ("請重新給出完整的、改正後的 JSON 物件，結構與之前相同。只改動上述問題所指的部分，其餘保持原樣。原文引用被退回的，"
          "請用工具重新讀取該記錄，逐字照抄原文。有文字未被引用的，請讀取該文字並增加一條引用它的發現。缺少某一行判斷的，"
          "請為該行增加一項判斷。行號被退回的，請只寫一個行號的數字，例如 1；發現涉及兩行的，請寫成兩條；發現與任何一行都無關的，請寫「無」。"
          "所選類別與申報類別不同、或系統列出的可能不一致之處未標出的，請把該行標為需關注。"
          "數字、編號或表示決定、建議的用語被退回的，請從你的說明中刪去。只給出該物件，不要寫其他內容。")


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


def find_claim(message):
    """The one claim id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (claim_id: FYD-5101), in the form as JSON ({"claim_id": "FYD-5101"}), or with the field again after it. An id given
    twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("訊息中沒有寫明%s編號。請給出報銷單編號，例如 %s。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("訊息只能寫明一份%s，現在寫明了%s。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _measures(case):
    return _worked(case)["line_measures"]


def _line_numbers(case):
    return [x["line"] for x in case["lines"]]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    if _worked(case)["duplicate_invoices"]:
        return P_DUPLICATE
    if APART in marks:
        return P_APART
    if NO_INVOICE in marks or BUYER in marks:
        return P_FIX
    if OUTSIDE in marks or OVER in marks:
        return P_OVER
    return P_FITS


def _measure_faults(case):
    """Each line's mark held to the line beside it, where the read gives the line."""
    faults, worked = [], _worked(case)
    lines = {x["line"]: x for x in case["lines"]}
    total = round(sum(float(x["amount"]) for x in case["lines"]), 2)
    if abs(total - float(worked["claim_total"])) >= 0.005:
        faults.append("報銷總額為%s，而各行金額的合計為%s" % (_twd(worked["claim_total"]), _twd(total)))
    apart_lines = []
    for m in _measures(case):
        x = lines.get(m["line"])
        if x is None:
            faults.append("第%s行有衡量，而報銷單沒有這一行" % m["line"])
            continue
        if m["category"] != x["category"]:
            faults.append("第%s行衡量的類別為%s，而報銷單申報的是%s" % (m["line"], m["category"], x["category"]))
        inv = x.get("invoice")
        if (m["standing"] == NO_INVOICE) is not (inv is None):
            faults.append("第%s行的標記為%s，而這一行%s所附發票" % (m["line"], m["standing"], "沒有" if inv is None else "有"))
        if inv is not None:
            apart = abs(float(inv["total"]) - float(x["amount"])) >= 0.005
            if apart:
                apart_lines.append(x["line"])
            if (m["standing"] == APART) is not apart:
                faults.append("第%s行的標記為%s，而報銷金額為%s、發票總計為%s" % (m["line"], m["standing"], _twd(x["amount"]),
                                                                       _twd(inv["total"])))
            if m["standing"] == APART and NEITHER not in m["sentence"]:
                faults.append("第%s行的標記為金額不一致，但說明沒有寫明系統不判斷哪一處為準" % m["line"])
    listed = [x.get("line") if isinstance(x, dict) else None for x in worked["records_that_may_disagree"]]
    if listed != apart_lines:
        faults.append("可能不一致之處不是報銷金額與發票總計不同的那些行")
    for x in worked["records_that_may_disagree"]:
        if not isinstance(x, dict) or not _plain(x.get("sentence")):
            faults.append("一處可能不一致之處沒有說明")
    for x in worked["duplicate_invoices"]:
        if not isinstance(x, dict) or NO_ONE not in _plain(x.get("sentence")) or not x.get("number"):
            faults.append("一個重複的發票號碼沒有號碼，或說明沒有寫明此為控制點、不指向任何人")
    approval = worked["approval"] if isinstance(worked["approval"], dict) else {}
    if approval.get("level") not in LEVELS or not _plain(approval.get("sentence")):
        faults.append("核決層級不是%s之一，或沒有說明" % "、".join(LEVELS))
    return faults


def checked_read(case, asked=""):
    """The review read of the claim, held to the claim asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("報銷單的讀取結果不是一份報銷審核讀取。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("訊息寫明的是 %s，而讀取的報銷單是 %s。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s 的讀取結果缺少%s，審核意見正是依據這些內容寫成。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["line_measures"] or not case["lines"] or not worked["categories"]:
        raise SystemExit("財務系統沒有給出 %s 的明細、衡量結果或費用類別，無從審核。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["line_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("一項衡量缺少%s" % "、".join(lacks))
        elif m["standing"] not in LINE_MARKS:
            faults.append("第%s行的標記為「%s」，不在以下用語之內：%s" % (m["line"], m["standing"], "、".join(LINE_MARKS)))
        elif not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("第%s行的衡量沒有說明或出處" % m["line"])
    if not faults and [m["line"] for m in worked["line_measures"]] != _line_numbers(case):
        faults.append("衡量的行為%s，而報銷單的行為%s" % ("、".join(str(m["line"]) for m in worked["line_measures"]),
                                               "、".join(str(n) for n in _line_numbers(case))))
    if not faults and worked["standing_by_line"] != {str(m["line"]): m["standing"] for m in worked["line_measures"]}:
        faults.append("各行的標記與其衡量的標記不一致")
    for k in ("records_that_may_disagree", "duplicate_invoices", "rule_text"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s 不是一個列表" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s 的讀取結果自相矛盾：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the claim as held, each with where it stands: the purpose, the item each invoice
    names and its remark, and each note. The system reads none of them."""
    out = [("報銷事由", case.get("purpose"))]
    for x in case.get("lines") or []:
        inv = x.get("invoice") or {}
        if inv:
            out.append(("第%s行所附發票 %s 的品名" % (x.get("line"), inv.get("number")), inv.get("item")))
            if inv.get("remark"):
                out.append(("第%s行所附發票 %s 的備註" % (x.get("line"), inv.get("number")), inv["remark"]))
    for k, note in enumerate(case.get("notes") or [], start=1):
        out.append(("%s的第%d條附註" % (_tw_day(note.get("dated")), k), note.get("says")))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the claim names: the claimant, the entity that bears the cost and the department."""
    return _once([case["claimant"], case["entity_id"], case["department_id"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the claim, the records it names and every id the answer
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
    submitted = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != submitted:
        raise SystemExit("按編號讀取的報銷單 %s 與審核讀取中的報銷單不是同一份原樣。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("財務系統沒有給出 %s 所提到的%s。%s" % (cid, _and(absent), NOTHING))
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
    """The texts a finding may take a figure or a tag from: the record it quotes, the claim, every record its sentence
    names, and the system's measures and sentences of the claim."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("第%s行 %s %s %s" % (m["line"], m["category"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("claimant", "submitted_written_out", "day_of_the_review") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("entity", "department")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["duplicate_invoices"]]
    out += [_plain("%s %s" % (x.get("rule"), x.get("says"))) for x in worked["rule_text"]]
    out += [_plain(worked["approval"].get("sentence")), _twd(worked["claim_total"])]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s提到 %s，財務系統中沒有這條記錄" % (where, i))
        elif i not in held:
            faults.append("%s提到 %s，本次審核沒有讀取這條記錄" % (where, i))
    found = " ".join(texts)
    faults += ["%s提到 %s，它所依據的記錄中都沒有這個編號" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s寫有數字 %s，它所依據的記錄中都找不到這個數字" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%s寫有「%s」，這是表示決定或建議的用語：由財務專員決定" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%s寫有「%s」，這是在兩處記錄之間作出取捨：兩處都不採信，由財務專員核對" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%s寫有「%s」，這是在指責某人：重複的發票號碼只作為控制點列出" % (where, w.group(0))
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
        raise SystemExit("報銷單閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("報銷單閱讀者的回答不是有效的 JSON。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("報銷單閱讀者沒有用一個 JSON 物件回答。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no pick, no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("沒有一條發現引用%s，原文為：「%s」" % (where, text))
    return faults


def _line_of(value):
    """A line number as the answer gives it: 1 or "1". Anything else, 無 among it, is given back as written."""
    text = _plain(value)
    return int(text) if re.fullmatch(r"[1-9][0-9]{0,2}", text) else text


def _pick_faults(case, picks, findings):
    """Each line with no pick or with two, a pick of a category other than the one claimed or of 無法判斷 not marked
    需關注, and each line the system lists where two records may disagree with no pick or finding marked 需關注."""
    faults = []
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    for n in _line_numbers(case):
        count = len([p for p in picks if p["line"] == n])
        if count == 0:
            faults.append("第%d行沒有類別判斷：每一行都要有一項判斷" % n)
        elif count > 1:
            faults.append("第%d行有%d項類別判斷：每一行只有一項" % (n, count))
    for p in picks:
        if p["line"] in claimed and p["category"] in _worked(case)["categories"] + [UNSURE] \
                and p["category"] != claimed[p["line"]] and p["mark"] != RAISED:
            faults.append("第%d行所選類別為%s，與申報的%s不同，卻沒有標為需關注" % (p["line"], p["category"], claimed[p["line"]]))
    raised = {p["line"] for p in picks + findings if p["mark"] == RAISED}
    faults += ["系統把第%s行列為可能不一致之處（「%s」），而第%s行沒有一項標為需關注的判斷或發現" % (x["line"], _plain(x["sentence"]), x["line"])
               for x in _worked(case)["records_that_may_disagree"] if x["line"] not in raised]
    return faults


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
    cid = case["id"]
    numbers = _line_numbers(case)
    categories = list(_worked(case)["categories"])
    faults = []
    if str(answer.get("claim", cid)).upper() != cid:
        faults.append("回答說的是 %s，不是 %s" % (answer.get("claim"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("第%d條%s所依據的「%s」不是格式正確的編號" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("第%d條%s依據 %s，財務系統中沒有這條記錄" % (k, kind, source))
        elif source not in held:
            faults.append("第%d條%s依據 %s，本次審核 %s 時沒有讀取這條記錄" % (k, kind, source, cid))
        elif not quote:
            faults.append("第%d條%s沒有引用原文" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("第%d條%s的引文不在 %s 之中：「%s」" % (k, kind, source, quote))
        if not finding:
            faults.append("第%d條%s沒有說明" % (k, kind))
        else:
            faults.extend(_sentence_faults("第%d條%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    for part in ("lines", "findings"):
        if part not in answer:
            faults.append("回答中沒有 %s 部分" % part)
    for part in ("lines", "findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s 部分不是一個列表" % part)

    def marked(kind, k, item):
        mark = _plain(item.get("mark"))
        if mark not in READER_MARKS:
            faults.append("第%d條%s的標記為「%s」，不是以下之一：%s" % (k, kind, item.get("mark"), "、".join(READER_MARKS)))
        return mark

    picks = []
    for k, p in enumerate(answer.get("lines") if isinstance(answer.get("lines"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        line, category = _line_of(p.get("line")), _plain(p.get("category"))
        if line not in numbers:
            faults.append("第%d條類別判斷的行號為「%s」，報銷單的行為%s" % (k, p.get("line"), "、".join(str(n) for n in numbers)))
        if category not in categories + [UNSURE]:
            faults.append("第%d條類別判斷的類別為「%s」，不是以下之一：%s" % (k, p.get("category"), "、".join(categories + [UNSURE])))
        picks.append(dict(cited("類別判斷", k, p), mark=marked("類別判斷", k, p), line=line, category=category))
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        line = _line_of(f.get("line"))
        if line not in numbers + [NO_LINE]:
            faults.append("第%d條發現的行號為「%s」，不是報銷單的行號，也不是「無」" % (k, f.get("line")))
        findings.append(dict(cited("發現", k, f), mark=marked("發現", k, f), line=line))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中指令", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in picks + findings + instructions if x["source"] == cid]
    faults += _coverage_faults(case, quoted)
    faults += _pick_faults(case, picks, findings)
    checked = {"claim": cid, "lines": picks, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the claim reader was handed, word for word, as the agent step gives it."""
    return "閱讀報銷單 %s，供報銷審核使用。" % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 未改動. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the claim reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("報銷單閱讀者的回答經第二次閱讀後仍被退回：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the claim, each line's pick and mark, each finding's line, record
    and mark, and the records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"claim": checked["claim"], "lines": [[p["line"], p["category"], p["mark"]] for p in checked["lines"]],
            "findings": [[f["line"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each line: its number and category, the system's sentence whole, its source, its mark and, for a line
    that does not fit the rules, the text of the rule it rests on. Then one row for each invoice number claimed twice,
    and last the approval level."""
    worked = _worked(case)
    said = {x["line"]: _plain(x["says"]) for x in worked["rule_text"]}
    rows = [{"item": _plain("第%s行 %s" % (m["line"], m["category"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "rule": "" if m["standing"] == FITS else said.get(m["line"], "")} for m in _measures(case)]
    for x in worked["duplicate_invoices"]:
        where = ["%s 第%s行" % (case["id"], n) for n in x["lines"]] + ["%s 第%s行" % (e["claim"], e["line"]) for e in x["elsewhere"]]
        rows.append({"item": _plain("發票號碼 %s 重複" % x["number"]), "what_the_records_show": _plain(x["sentence"]),
                     "source": "；".join(where), "mark": DUPLICATE, "rule": _plain(x.get("rule"))})
    rows.append({"item": LEVEL, "what_the_records_show": _plain(worked["approval"]["sentence"]), "source": case["id"],
                 "mark": LEVEL, "rule": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every line fits the rules and the reader marked a pick or a finding 需關注, or found
    words aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == P_FITS and ([x for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most six lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    entity, dep = worked["entity"], worked["department"]
    lines = ["%s：費用歸屬公司 %s %s；報銷人%s，%s，%s；%s提交；共%d行，報銷總額%s。" % (
        case["id"], entity.get("id"), entity.get("name"), worked["claimant"], dep.get("name"), case["grade"],
        worked["submitted_written_out"], len(case["lines"]), _twd(worked["claim_total"]))]
    points = ["第%s行（%s）：%s" % (m["line"], m["category"], m["standing"]) for m in _measures(case) if m["standing"] != FITS]
    lines.append(("按系統的衡量，" + "；".join(points) + "。") if points else "按系統的衡量，各行均符合費用報銷辦法。")
    dups = [_plain(x["sentence"]) for x in worked["duplicate_invoices"]]
    lines.append(" ".join(dups) if dups else "沒有與本單其他行或其他報銷單重複的發票號碼。")
    lines.append(_plain(worked["approval"]["sentence"]))
    raised = _once("第%s行" % x["line"] if x["line"] != NO_LINE else "報銷單整體"
                   for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED)
    reader = ("文字閱讀者在%s的文字中標出需關注的發現。" % _and(raised) if raised else "文字閱讀者在報銷單文字中沒有需要提示之處。")
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    for p in checked["lines"]:
        if p["category"] != claimed.get(p["line"]):
            reader += ("文字閱讀者無法從文字判斷第%s行的費用類別。" % p["line"] if p["category"] == UNSURE else
                       "文字閱讀者判斷第%s行的文字支持的類別為%s，與申報的%s不同。" % (p["line"], p["category"], claimed.get(p["line"])))
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "在%s中發現針對自動審核程式的文字，未予遵循。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_DUPLICATE else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's picks and findings as the save keeps them: the record quoted, the words, the mark, the sentence, the
    line as a number and, for a pick, the category. A finding that concerns no line, and an instruction, carry no line:
    the tool's schema gives an integer, and the save keeps a line left out as null."""
    out = [{"record": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"], "line": p["line"],
            "category": p["category"]} for p in checked["lines"]]
    out += [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "category": "",
             **({} if f["line"] == NO_LINE else {"line": f["line"]})} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s已報告，未遵循。" % (i["finding"].rstrip("。.") + "。"), "category": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_expense_claim_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["claim"] != case["id"]:
        raise SystemExit("核對過的回答說的是 %s，不是 %s。%s" % (checked["claim"], case["id"], NOTHING))
    return {"claim_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    quote = _plain(f["quote"]).strip(QUOTE_ENDS)
    if f["mark"] == INSTRUCTION:
        return "針對自動審核程式的文字，%s：「%s」。%s" % (f["record"], quote, _plain(f["finding"]))
    where = "第%s行" % f["line"] if "line" in f else "報銷單整體"
    if f["category"]:
        where += "，判斷類別為%s" % f["category"]
    return "%s，%s，%s：「%s」。%s" % (where, f["mark"], f["record"], quote, _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("財務系統沒有表示 %s 的審核意見已儲存。沒有寫出答覆。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    kept = dict(body, findings=[dict({"line": None}, **f) for f in body["findings"]])   # a line left out is kept as null
    if any(draft.get(k) != kept[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("claim_id", cid) != cid:
        raise SystemExit("%s 上儲存的第%s版審核意見與生成的審核意見不一致。沒有寫出答覆。請先閱讀該報銷單上儲存的審核意見，"
                         "再使用其中任何一份。" % (cid, draft["version"]))
    out = ["摘要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 明細 | 記錄所示 | 出處 | 標記 | 制度規定 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["rule"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return "\n".join(out + ["", "提議：" + body["proposal"]])


if __name__ == "__main__":
    # py step.py "審核報銷單 FYD-5101。"      prints what step 2 finds
    print(find_claim(" ".join(sys.argv[1:])))
