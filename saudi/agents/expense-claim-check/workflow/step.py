"""Expense Claim Check (تدقيق مطالبات المصروفات وفواتيرها الضريبية), the code steps of the workflow. Plain Python,
standard library only.

The company's finance system measures an expense claim (مطالبة مصروفات) against the group's expense and advance rules
GER-1 to GER-8: for each line, whether its document is one the rules accept, the particulars an invoice must show and
the kind its total asks for, the form of the issuer's tax number, the line's amount against the invoice's total, the tax
against 15% of the taxable amount, the days between the invoice and the claim, the travel decision and its basis, the
guests and the prior approval of hospitality, and the amount against the ceiling of the claimant's staff group. It lists
every invoice claimed twice as a control point that points at no one, measures the settlement of an advance, names the
person who approves the claim at the level its total needs, and lists each line whose amount differs from its document.
Those measures decide the rows and the proposal. What the system cannot measure is what the words say: the purpose, the
statement of a line, the description on an invoice, the reason written where no invoice could be had, the guests and the
notes. The claim reader (قارئ مطالبات المصروفات), a published model agent with the plain reads of the finance system,
reads the claim and answers with one JSON object: for each line, the type of expense the words support, picked from the
system's list, with the words it rests on and a mark; findings on the other texts, each with an issue from a closed
list; and any words aimed at the checking system. These functions are the controls around it: they read the records the
answer names, hold the answer to them, check that every line has one pick, that every text a person wrote was quoted,
that a pick that differs from the claimed type and every line the system lists are marked for a person to look at, that
every quote is the record's words letter for letter and every sentence is Arabic only, write the rows out of the
system's measures, keep the rules' proposal (a finding can only make it stricter) and write the reply.

find_claim(message)                                   the one claim the message names, such as GEX-0000
checked_read(case, asked)                             holds the review read to the claim asked for and to itself
written_texts(case)                                   every text a person wrote in the claim, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what the check of the answer hands on, in short
save_body(checked, case)                              every field of the save: the rows, the proposal, the summary
render_reply(case, body, saved)                       the reply, written only once the draft is saved
"""
import json
import re
import sys

TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'،؛؟«»()…·"
NOTHING = "لم يجر حفظ أي شيء."
MOST_IDS = 40
READER_MARKS = ("للتحقق", "بلا ملاحظات")
RAISED = "للتحقق"
INSTRUCTION = "توجيه داخل النص"
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
NO_FAULT = "لا خلل في إجابتك السابقة. أعد عبارة «بلا تغيير» وحدها، ولا حاجة إلى قراءة سجلات أخرى."
REFUSED = "أُعيدت إليك إجابتك للأسباب الآتية: "
WAS = "إجابتك السابقة: "
NO_ANSWER = "لم تتضمن رسالتك السابقة إجابة. أكمل هذه المهمة: اقرأ السجلات اللازمة ثم اكتب الإجابة. أعد كائن JSON واحدًا فقط، ولا تكتب شيئًا غيره."
MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
COUNTED_FORMS = {
    "يوم": ("يوم واحد", "يومان", "يومين", "أيام", "يومًا", "يوم"),
    "شهر": ("شهر واحد", "شهران", "شهرين", "أشهر", "شهرًا", "شهر"),
    "سنة": ("سنة واحدة", "سنتان", "سنتين", "سنوات", "سنة", "سنة"),
    "يوم عمل": ("يوم عمل واحد", "يوما عمل", "يومي عمل", "أيام عمل", "يوم عمل", "يوم عمل"),
}
FOREIGN_RANGES = ((0x3040, 0x30FF), (0x3400, 0x9FFF), (0xF900, 0xFAFF), (0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F), (0x0400, 0x04FF), (0x0900, 0x097F), (0x0590, 0x05FF), (0x0660, 0x0669), (0x06F0, 0x06F9))
FOREIGN_LETTERS = "\u06a9\u06cc\u06af\u067e\u0686\u0698\u06d2\u06c1\u06be"
DIACRITICS = "[\u064b-\u0652\u0670\u0640]"
SAME_LETTER = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي"}
SPACED = "في الاقتباس مسافات غير موجودة في النص الأصلي. انقل النص كما ورد."
RESPELLED = "في الاقتباس اختلاف في الإملاء أو التشكيل عن النص الأصلي. انقل النص كما ورد حرفيًا."
FOREIGN = "في الحقل «%s» من الإجابة حروف لا تُستعمل في العربية (%s). أعد كتابة الإجابة بالعربية فقط."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    text = str(value if value is not None else "").replace("|", "/")
    return " ".join(text.split())


def _and(items):
    """A list written out: أ وب, or أ، وب، وج."""
    items = [str(i) for i in items]
    return " و".join(items) if len(items) < 3 else "، و".join(items)


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text + ("" if text[-1:] in ".!?؟" else ".")


def _ar_day(iso):
    """2026-11-28 as 28 نوفمبر 2026."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def counted(n, noun, after_preposition=False):
    """A number with its noun in the right form: يوم واحد, يومان (يومين after a preposition), 3 أيام, 18 يومًا, 100 يوم."""
    one, two, two_after, few, many, plain = COUNTED_FORMS[noun]
    if n == 1:
        return one
    if n == 2:
        return two_after if after_preposition else two
    last = n % 100
    return "{:,} ".format(n) + (few if 3 <= last <= 10 else many if last >= 11 else plain)


def _worked(case):
    return case["added_by_the_company"]


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def _with_days(texts):
    """The texts, and each date they write as 2026-11-28 also as 28 نوفمبر 2026."""
    return texts + [_ar_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped and every
    space left out on both sides. Letters, diacritics and digits are compared as written."""
    bare = "".join(_plain(words).split()).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in "".join(t.split()) for t in texts)


def _spaced(words, texts):
    """True when a quote is in a record only once every space is left out: the reader added or dropped a space, so
    the quote is not the record's words letter for letter. The answer goes back once with SPACED."""
    exact = _plain(words).strip(QUOTE_ENDS)
    return _is_in(words, texts) and not any(exact in t for t in texts)


def _folded(text):
    """A text without diacritics and tatweel, and with the letters a model swaps written one way: أ إ آ as ا, ة as ه,
    ى as ي."""
    return "".join(SAME_LETTER.get(ch, ch) for ch in re.sub(DIACRITICS, "", str(text)))


def _respelled(words, texts):
    """True when a quote is in a record only once diacritics, tatweel and the swapped letters are put aside: the words
    are the record's and their spelling is not. The answer goes back once with RESPELLED."""
    return not _is_in(words, texts) and _is_in(_folded(words), [_folded(t) for t in texts])


def _not_arabic(text):
    """The characters of a text that an Arabic text of the company does not hold, once each, in their order: Chinese,
    Japanese, Korean, Cyrillic, Devanagari or Hebrew writing, a Persian or Urdu letter, or a digit other than 0 to 9.
    Latin letters are let through, for ids and codes."""
    found = []
    for ch in str(text or ""):
        if (ch in FOREIGN_LETTERS or any(low <= ord(ch) <= high for low, high in FOREIGN_RANGES)) and ch not in found:
            found.append(ch)
    return found


def _strings(value, where=""):
    """Every string an answer holds, with the place it stands: findings[2].finding counts from 1."""
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in _strings(v, "%s.%s" % (where, k) if where else str(k))]
    if isinstance(value, list):
        return [s for n, v in enumerate(value, 1) for s in _strings(v, "%s[%d]" % (where, n))]
    return [(where or "الإجابة", value)] if isinstance(value, str) else []


def _language_faults(answer):
    """One fault sentence for each string of the answer that holds a character Arabic does not use: a foreign word
    written inside an Arabic finding goes back to the reader once, naming the field and the characters."""
    faults = []
    for where, text in _strings(answer):
        found = _not_arabic(text)
        if found:
            faults.append(FOREIGN % (where, " ".join(found)))
    return faults


def _arabic_only(text, what):
    """Stop the run when text the code built (a reply, a saved draft) holds a character Arabic does not use. The
    reader's sentences were checked already, so this guards the code's own text and the records it quotes."""
    found = _not_arabic(text)
    if found:
        raise SystemExit("في %s حروف لا تُستعمل في العربية (%s). لا يمكن إكمال العمل وهذه الحروف في النص." % (what, " ".join(found)))
    return text


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)


PATTERN = r"(?i)(?<![A-Za-z0-9])GEX-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:GEX|GER|GTD|GAV|GME|GMC|GMD)-\d+(?![0-9])"
DECISION = r"(?:يمكن|يجوز|يجب|يحسن|يفضل|الأفضل)\s(?:أن\s)?(?:اعتماد|تعتمد|صرف|تصرف|يصرف|رفض|ترفض|يرفض|إعادة|تعاد|يعاد|قبول|تقبل|يقبل|خصم|يخصم|استبعاد|يستبعد)|[أني]وصي|يوصى|[أني]نصح|[أن]قترح|ينبغي|يتعين|لا مانع|لا إشكال|لا مشكلة|لا غبار|مطالبة (?:سليمة|صحيحة)|[تي]ستحق الصرف|صالحة? (?:للاعتماد|للصرف)"
CHOOSING = r"(?:المبلغ|الإجمالي|الرقم)\s(?:الصحيح|الأصح|الخاطئ|الخطأ)|(?:هو|هي)\s(?:المبلغ\s)?(?:الصحيحة?|الأصح|الخاطئة?|الخطأ)|(?:المبلغ|مبلغ البند|إجمالي الفاتورة|الفاتورة|الضريبة)\s(?:[\d.,]+\s(?:ريال\s)?)?(?:صحيحة?|خاطئة?|غير صحيحة?)(?!\w)|خطأ (?:في (?:الكتابة|النقل|الإدخال)|كتابي|مطبعي)|تبديل (?:في )?(?:الرقمين|رقمين|الأرقام|أرقام)"
UNDECIDED = r"(?:أيهما|أي المبلغين|أي الرقمين)\s(?:هو\s)?(?:المبلغ\s)?(?:الصحيح|الأصح)"
ACCUSING = r"تعمد|متعمد|(?<!\w)عمدا|عن عمد|عن قصد|(?<!\w)قصدا|احتيال|تحايل|تلاعب|تزوير|مزور|(?<!\w)غش|اختلاس|سرقة|كاذب|(?<!\w)كذب|سوء نية|إهمال"
REAL_NUMBER = r"الرقم الضريبي\s(?:\S+\s){0,3}?(?:مسجل|غير مسجل|حقيقي|غير حقيقي|وهمي|ساري|سار|صالح|غير صالح|مزيف)(?!\w)"
EXAMPLE = "GEX-0000"
AUTHOR = "تدقيق مطالبات المصروفات (قارئ مطالبات المصروفات)"
NO_PAPER = "مستند ناقص"
PARTICULARS = "بيانات ناقصة"
APART = "اختلاف المبلغ"
TAX = "اختلاف الضريبة"
GUESTS = "بيانات الضيافة ناقصة"
NO_APPROVAL = "موافقة مسبقة غير موجودة"
FITS = "ضمن اللائحة"
DUPLICATE = "فاتورة مكررة"
SETTLEMENT = "تسوية العهدة"
SETTLED = "ضمن المدة"
SETTLE_LATE = "تجاوز مدة التسوية"
APPROVAL = "صلاحية الاعتماد"
LEVEL = "مستوى الاعتماد"
LINE_MARKS = ("مستند ناقص", "بيانات ناقصة", "اختلاف المبلغ", "اختلاف الضريبة", "تجاوز مدة التقديم", "جمع بين البدل والفاتورة", "قرار انتداب غير مستوف", "بيانات الضيافة ناقصة", "موافقة مسبقة غير موجودة", "تجاوز السقف", "ضمن اللائحة")
LEVELS = ("رئيس القسم", "مدير الإدارة", "المدير المالي")
NEEDS_NO_PAPER = ("بدل انتداب", "سيارة خاصة")
INVOICES = ("فاتورة ضريبية", "فاتورة ضريبية مبسطة")
NO_LINE = "لا يوجد"
NO_ISSUE = "بلا ملاحظات"
NEITHER = "ولا يحدد النظام أيهما الصحيح."
NO_ONE = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."
P_DUPLICATE = "رفع إلى المدير المالي: توجد فاتورة مكررة ويلزم التحقق منها"
P_APART = "إحالة إلى محاسب المصروفات: مبلغ المطالبة لا يطابق المستند ويلزم التحقق منه"
P_FIX = "إحالة إلى محاسب المصروفات: المستندات أو البيانات أو الموافقات ناقصة ويلزم الرجوع إلى مقدم المطالبة"
P_OVER = "إحالة إلى محاسب المصروفات: توجد بنود تخالف المدد أو السقوف أو أساس الانتداب"
P_FITS = "إحالة إلى محاسب المصروفات: بنود المطالبة ضمن اللائحة"
P_LOOK = "إحالة إلى محاسب المصروفات: في نص المطالبة ملاحظات تستلزم التحقق"
READ_KEYS = ("id", "entity_id", "claimant", "department_id", "submitted_at", "status", "purpose", "travel_decision_id", "advance_id", "task_ended_on", "lines", "notes", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "claimant", "staff_group", "entity", "department", "submitted_written_out", "claim_total", "categories", "issues", "line_measures", "standing_by_line", "duplicate_invoices", "travel_decision", "advance", "records_that_may_disagree", "approval", "rule_text")
MEASURE_KEYS = ("line", "category", "standing", "found", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "محاسب المصروفات يقرر الخطوة التالية."
HEAD_DECIDES = "يتحقق المدير المالي من الفاتورة المكررة، ومحاسب المصروفات يقرر الخطوة التالية."
LOOKS_FIRST = "ينظر محاسب المصروفات في ملاحظات القارئ أولًا، ثم يقرر الخطوة التالية."
HEADING = "مسودة نتيجة تدقيق المطالبة لمحاسب المصروفات، ولم يجر إرسالها."
READ_HEADING = "ملاحظات القارئ على نص المطالبة:"
SUMMARY_HEADING = "الملخص:"
SAVED = "الحفظ: النسخة %s من المسودة."
TABLE_HEAD = "| # | البند | ما تبينه السجلات | المصدر | النتيجة | نص اللائحة |"
REPAIR = "أعد كائن JSON كاملًا بالبنية نفسها بعد التصحيح. صحح ما تشير إليه الأسباب أعلاه وحده، واترك الباقي كما هو. إذا أُعيد اقتباس، فاقرأ السجل بالأداة مرة أخرى وانقل النص حرفًا حرفًا، ولا تضف مسافة ولا تحذف مسافة. وإذا وُجد نص لم يُقتبس، فاقرأه وأضف ملاحظة تقتبسه. وإذا خلا بند من تحديد نوع المصروف فأضفه. وإذا أُعيد رقم بند، فاكتب رقمًا واحدًا (مثل: 1)، واجعل الملاحظة التي تخص بندين ملاحظتين، واكتب «لا يوجد» إذا لم تخص الملاحظة بندًا. وإذا اخترت نوعًا يختلف عن نوع البند في المطالبة، أو ذكر النظام اختلافًا في البند، فاجعل العلامة «للتحقق». وإذا أُعيدت حروف لا تُستعمل في العربية، فاكتب الحقل بالعربية وحدها. وإذا أُعيد رقم أو كلمة حكم أو توصية، فاحذفها من البيان. أعد الكائن وحده، ولا تكتب شيئًا غيره."


def _cents(amount):
    """A sum as whole halalas, so that two sums can be compared and added exactly."""
    return int(round(float(amount) * 100))


def _money(amount):
    """A sum as the company writes it: 1,196.00 ريال."""
    return "{:,}.{:02d} ريال".format(*divmod(_cents(amount), 100))


def find_claim(message):
    """The one claim id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (claim_id: GEX-0000), in the form as JSON ({"claim_id": "GEX-0000"}), or with the field again after it. An id given
    twice counts once. No id, or two different ones, stop the run before any read."""
    found = _once(ident.upper() for ident in re.findall(PATTERN, str(message or "")))
    if not found:
        raise SystemExit("لم يرد في الرسالة رقم مطالبة. اكتب رقمًا واحدًا، مثل %s. %s" % (EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("ورد في الرسالة أكثر من رقم. اكتب رقمًا واحدًا. %s" % NOTHING)
    return found[0]


def _measures(case):
    return _worked(case)["line_measures"]


def _line_numbers(case):
    return [x["line"] for x in case["lines"]]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    advance = _worked(case)["advance"] or {}
    if _worked(case)["duplicate_invoices"]:
        return P_DUPLICATE
    if APART in marks or TAX in marks:
        return P_APART
    if [m for m in marks if m in (NO_PAPER, PARTICULARS, GUESTS, NO_APPROVAL)]:
        return P_FIX
    if [m for m in marks if m != FITS] or advance.get("standing") == SETTLE_LATE:
        return P_OVER
    return P_FITS


def _measure_faults(case):
    """Each line's mark held to the line beside it, where the read gives the line."""
    faults, worked = [], _worked(case)
    lines = {x["line"]: x for x in case["lines"]}
    total = sum(_cents(x["amount"]) for x in case["lines"])
    if total != _cents(worked["claim_total"]):
        faults.append("مجموع المطالبة %s، ومجموع مبالغ البنود %s" % (_money(worked["claim_total"]), _money(total / 100)))
    apart_lines = []
    for m in _measures(case):
        x = lines[m["line"]]
        if m["category"] != x["category"]:
            faults.append("نوع البند %s في المطابقة %s، ونوعه في المطالبة %s" % (m["line"], m["category"], x["category"]))
        paper = x.get("document")
        lacks = paper is None and x["category"] not in NEEDS_NO_PAPER
        if (lacks and m["standing"] != NO_PAPER) or (m["standing"] == NO_PAPER and paper is not None and paper.get("kind") in INVOICES):
            faults.append("نتيجة البند %s «%s»، والمستند المرفق به: %s" % (m["line"], m["standing"], (paper or {}).get("kind") or NO_LINE))
        apart = paper is not None and paper.get("total") is not None and _cents(paper["total"]) != _cents(x["amount"])
        if apart:
            apart_lines.append(x["line"])
        if (m["standing"] == APART and not apart) or (apart and m["standing"] not in (NO_PAPER, PARTICULARS, APART)):
            faults.append("نتيجة البند %s «%s»، ولا توافق مبلغ البند وإجمالي المستند" % (m["line"], m["standing"]))
        if apart and NEITHER not in m["sentence"]:
            faults.append("يختلف مبلغ البند %s عن إجمالي المستند، ولم ترد في الجملة عبارة «%s»" % (m["line"], NEITHER))
    listed = [x.get("line") if isinstance(x, dict) else None for x in worked["records_that_may_disagree"]]
    if listed != apart_lines:
        faults.append("قائمة السجلات المختلفة لا توافق البنود التي يختلف مبلغها عن إجمالي المستند")
    elif [x for x in worked["records_that_may_disagree"] if not _plain(x.get("sentence"))]:
        faults.append("في قائمة السجلات المختلفة موضع بلا جملة")
    for x in worked["duplicate_invoices"]:
        if not isinstance(x, dict) or not x.get("number") or NO_ONE not in _plain(x.get("sentence")):
            faults.append("سطر الفاتورة المكررة بلا رقم فاتورة أو بلا عبارة «%s»" % NO_ONE)
    approval = worked["approval"] if isinstance(worked["approval"], dict) else {}
    if approval.get("level") not in LEVELS or not _plain(approval.get("sentence")):
        faults.append("مستوى الاعتماد ليس واحدًا من: %s، أو أنه بلا جملة" % "، ".join(LEVELS))
    advance = worked["advance"]
    if case.get("advance_id"):
        if not isinstance(advance, dict) or advance.get("id") != case["advance_id"] or \
                advance.get("standing") not in (SETTLED, SETTLE_LATE) or not _plain(advance.get("sentence")):
            faults.append("تسوي المطالبة العهدة %s، ولا توجد نتيجة لتسويتها" % case["advance_id"])
    elif advance is not None:
        faults.append("لا تسوي المطالبة عهدة، ومع ذلك توجد نتيجة لتسوية عهدة")
    return faults


def checked_read(case, asked=""):
    """The review read of the claim, held to the claim asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("ما قُرئ ليس مطالبة مع نتيجة مطابقتها. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("الرقم في الرسالة %s، والمطالبة المقروءة %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("ينقص قراءة المطالبة %s ما تُبنى عليه النتيجة: %s. %s" % (case["id"], "، ".join(missing), NOTHING))
    if not worked["line_measures"] or not case["lines"] or not worked["categories"] or not worked["issues"]:
        raise SystemExit("لم يعط النظام المالي بنود المطالبة %s أو نتائجها أو القوائم، فلا يمكن التدقيق. %s" % (case["id"], NOTHING))
    faults = []
    for m in worked["line_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("في إحدى نتائج البنود نقص: %s" % "، ".join(lacks))
        elif m["standing"] not in LINE_MARKS:
            faults.append("نتيجة البند %s «%s»، وليست واحدة من: %s" % (m["line"], m["standing"], "، ".join(LINE_MARKS)))
        elif not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("نتيجة البند %s بلا جملة أو بلا مصدر" % m["line"])
    if not faults and [m["line"] for m in worked["line_measures"]] != _line_numbers(case):
        faults.append("أرقام البنود في المطابقة لا توافق أرقام بنود المطالبة")
    if not faults and worked["standing_by_line"] != {str(m["line"]): m["standing"] for m in worked["line_measures"]}:
        faults.append("النتائج بحسب البند لا توافق نتائج المطابقة")
    for k in ("records_that_may_disagree", "duplicate_invoices", "rule_text"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s ليست قائمة" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("في قراءة المطالبة %s تعارض: %s. %s" % (case["id"], ". ".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the claim as held, each with where it stands: the purpose, the statement of each
    line, the description on its document, the reason written where no invoice could be had, the guests, and each note.
    The system reads none of them."""
    out = [("غرض المطالبة", case.get("purpose"))]
    for x in case.get("lines") or []:
        paper = x.get("document") or {}
        out += [("بيان البند %s" % x.get("line"), x.get("statement")),
                ("وصف المشتريات في مستند البند %s" % x.get("line"), paper.get("description")),
                ("سبب تعذر الفاتورة في البند %s" % x.get("line"), x.get("reason")),
                ("الحضور في البند %s" % x.get("line"), x.get("guests"))]
    out += [("الملاحظة %d" % k, note) for k, note in enumerate(case.get("notes") or [], start=1)]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the claim names: the claimant, the company that bears the cost, the department, and any travel
    decision and advance."""
    return _once(i for i in (case["claimant"], case["entity_id"], case["department_id"], case.get("travel_decision_id"), case.get("advance_id")) if i)


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the claim, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def _reads(case, records, asked=""):
    """The review read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    cid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("لم تُقرأ السجلات التي تذكرها المطالبة %s. %s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    submitted = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k not in LEFT_OUT} != submitted:
        raise SystemExit("المطالبة %s المقروءة برقمها تختلف عن المطالبة المقروءة مع نتيجة المطابقة. %s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("لم يعط النظام المالي سجلات تذكرها المطالبة %s: %s. %s" % (cid, "، ".join(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the claim, every record its sentence
    names, the system's measures and sentences of the claim, and each sum of the claim as the company writes it."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s" % (m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("claimant", "submitted_written_out", "day_of_the_review")]
    out += [_plain("%s %s" % ((worked[k] or {}).get("id"), (worked[k] or {}).get("name"))) for k in ("entity", "department")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["duplicate_invoices"]]
    out += [_plain("%s %s" % (x.get("rule"), x.get("says"))) for x in worked["rule_text"]]
    out += [_plain((worked[k] or {}).get("sentence")) for k in ("advance", "staff_group", "travel_decision", "approval")]
    out += [_money(worked["claim_total"])] + [_money(x["amount"]) for x in r["case"]["lines"]]
    out += [_money(x["document"][k]) for x in r["case"]["lines"] if x.get("document") for k in ("net", "tax", "total") if x["document"].get(k) is not None]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two sums, nothing on whether a tax number is
    registered and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("يذكر %s السجل %s، وهو غير مسجل في النظام المالي" % (where, i))
        elif i not in held:
            faults.append("يذكر %s السجل %s، ولم يُقرأ في هذا التدقيق" % (where, i))
    found = " ".join(texts)
    faults += ["يذكر %s الرقم %s، ولا يرد هذا الرقم في السجلات التي يستند إليها" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["في %s العدد %s، ولا يرد هذا العدد في السجلات التي يستند إليها" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?!\d)" % re.escape(f), found)]
    plain = re.sub(DIACRITICS, "", said)
    faults += ["في %s عبارة «%s»، وهي حكم أو توصية. محاسب المصروفات هو من يقرر" % (where, w.group(0)) for w in re.finditer(DECISION, plain)]
    faults += ["في %s عبارة «%s»، وهي ترجيح لأحد المبلغين. اذكر المبلغين ولا ترجح أحدهما" % (where, w.group(0))
               for w in re.finditer(CHOOSING, re.sub(UNDECIDED, " ", plain))]
    faults += ["في %s عبارة «%s». لا يُقال إن رقمًا ضريبيًا مسجل أو غير مسجل، فالنظام يتحقق من الشكل وحده" % (where, w.group(0))
               for w in re.finditer(REAL_NUMBER, plain)]
    faults += ["في %s عبارة «%s»، وهي تنسب خطأ إلى شخص. تُذكر الفاتورة المكررة نقطة رقابية فقط" % (where, w.group(0))
               for w in re.finditer(ACCUSING, plain)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }. None where the reply holds no such object."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        return None
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    return answer if isinstance(answer, dict) else None


def _coverage_faults(case, quoted):
    """Each text a person wrote that no pick, no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        flat = "".join(text.split())
        if not any(q and "".join(q.split()) in flat for q in quoted):
            faults.append("لا توجد ملاحظة تقتبس %s. النص: «%s»" % (where, text))
    return faults


def _line_of(value):
    """A line number as the answer gives it: 1 or "1". Anything else, لا يوجد among it, is given back as written."""
    text = _plain(value)
    return int(text) if re.fullmatch(r"[1-9][0-9]{0,2}", text) else text


def _pick_faults(case, picks, findings):
    """Each line with no pick or with two, a pick of another type than the one claimed that is not marked للتحقق, and
    each line the system lists where two records disagree with no pick or finding marked للتحقق."""
    faults = []
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    for n in _line_numbers(case):
        count = len([p for p in picks if p["line"] == n])
        if count != 1:
            faults.append("لم يُحدد نوع المصروف للبند %d. اكتب نوعًا واحدًا لكل بند" % n if count == 0 else
                          "حُدد نوع المصروف للبند %d أكثر من مرة. اكتب نوعًا واحدًا لكل بند" % n)
    for p in picks:
        if p["line"] in claimed and p["category"] in _worked(case)["categories"] and p["category"] != claimed[p["line"]] and p["mark"] != RAISED:
            faults.append("النوع المختار للبند %d «%s»، ونوعه في المطالبة «%s»، والعلامة ليست «%s»" % (p["line"], p["category"], claimed[p["line"]], RAISED))
    raised = [p["line"] for p in picks + findings if p["mark"] == RAISED]
    faults += ["ذكر النظام اختلافًا في البند %s (%s)، ولا توجد للبند علامة «%s»" % (x["line"], _plain(x["sentence"]).rstrip("."), RAISED)
               for x in _worked(case)["records_that_may_disagree"] if x["line"] not in raised]
    return faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    answer = read_answer(answer)
    if answer is None:
        return None, ["الإجابة ليست كائن JSON صحيحًا"]
    held = held_records(r)
    case = r["case"]
    cid = case["id"]
    numbers = _line_numbers(case)
    categories, issues = list(_worked(case)["categories"]), list(_worked(case)["issues"])
    faults = []
    if str(answer.get("claim", cid)).upper() != cid:
        faults.append("الإجابة عن المطالبة %s، والمطلوب المطالبة %s" % (answer.get("claim"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        where = "%s %d" % (kind, k)
        if not re.fullmatch(ID, source):
            faults.append("مصدر %s «%s» ليس رقم سجل" % (where, _plain(item.get("source"))))
        elif source in r["not_held"]:
            faults.append("مصدر %s السجل %s، وهو غير مسجل في النظام المالي" % (where, source))
        elif source not in held:
            faults.append("مصدر %s السجل %s، ولم يُقرأ في تدقيق المطالبة %s" % (where, source, cid))
        elif not quote:
            faults.append("%s بلا اقتباس من النص" % where)
        elif _respelled(quote, held[source]):
            faults.append("اقتباس %s «%s»: %s" % (where, quote, RESPELLED))
        elif not _is_in(quote, held[source]):
            faults.append("اقتباس %s لا يرد في السجل %s: «%s»" % (where, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("اقتباس %s «%s»: %s" % (where, quote, SPACED))
        if not finding:
            faults.append("%s بلا بيان" % where)
        else:
            faults.extend(_sentence_faults("بيان %s" % where, finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    def part(name):
        if name not in answer and name != "instructions":
            faults.append("ينقص الإجابة الجزء %s" % name)
        items = answer.get(name, [])
        if not isinstance(items, list):
            faults.append("الجزء %s ليس قائمة" % name)
            items = []
        return [(k, item if isinstance(item, dict) else {}) for k, item in enumerate(items, start=1)]

    def marked(kind, k, item):
        mark = _plain(item.get("mark"))
        if mark not in READER_MARKS:
            faults.append("علامة %s %d «%s» ليست واحدة من: %s" % (kind, k, mark, "، ".join(READER_MARKS)))
        return mark

    picks, findings = [], []
    kind = "نوع المصروف"
    for k, p in part("lines"):
        line, category = _line_of(p.get("line")), _plain(p.get("category"))
        if line not in numbers:
            faults.append("رقم البند «%s» في %s %d ليس من بنود المطالبة (%s). اكتب رقم البند وحده" % (line, kind, k, "، ".join(str(n) for n in numbers)))
        if category not in categories:
            faults.append("النوع «%s» في %s %d ليس واحدًا من: %s" % (category, kind, k, "، ".join(categories)))
        picks.append(dict(cited(kind, k, p), mark=marked(kind, k, p), line=line, category=category))
    kind = "الملاحظة"
    for k, f in part("findings"):
        line, issue = _line_of(f.get("line")), _plain(f.get("issue"))
        if line not in numbers + [NO_LINE]:
            faults.append("رقم البند «%s» في %s %d ليس من بنود المطالبة ولا «%s». اكتب رقمًا واحدًا، واجعل ما يخص بندين ملاحظتين" % (line, kind, k, NO_LINE))
        if issue == INSTRUCTION:
            faults.append("%s %d توجيه داخل النص. انقلها إلى الجزء instructions" % (kind, k))
        elif issue not in issues:
            faults.append("نوع %s %d «%s» ليس واحدًا من: %s" % (kind, k, issue, "، ".join(i for i in issues if i != INSTRUCTION)))
        mark = marked(kind, k, f)
        if issue in issues and issue not in (NO_ISSUE, INSTRUCTION) and mark != RAISED:
            faults.append("نوع %s %d «%s»، والعلامة ليست «%s»" % (kind, k, issue, RAISED))
        findings.append(dict(cited(kind, k, f), mark=mark, line=line, issue=issue))
    instructions = [cited("التوجيه", k, i) for k, i in part("instructions")]
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in picks + findings + instructions if x["source"] == cid]
    faults += _coverage_faults(case, quoted)
    faults += _pick_faults(case, picks, findings)
    faults += _language_faults(answer)
    checked = {"claim": cid, "lines": picks, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the claim reader was handed, word for word, as the agent step gives it."""
    return "اقرأ المطالبة %s وأجب بما يلزم لنتيجة التدقيق." % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the words بلا تغيير. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    given = str(answer if answer is not None else "").strip()
    if not given:
        return "\n".join([task, "", NO_ANSWER])
    return "\n".join([task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults] + ["", WAS, given, "", REPAIR])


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
        raise SystemExit("لم تُقبل إجابة قارئ مطالبات المصروفات بعد القراءة الثانية. %s %s" % (" ".join(_as_sentence(f) for f in faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the claim, each line's pick and mark, each finding's line,
    record, issue and mark, and the records where words aimed at the checking system were found."""
    checked = _loaded(checked)
    return {"claim": checked["claim"], "lines": [[p["line"], p["category"], p["mark"]] for p in checked["lines"]],
            "findings": [[f["line"], f["source"], f["issue"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each line: its number and type, the system's sentence whole, its source, its mark and, for a line
    outside the rules, the text of the rule it rests on. Then one row for each invoice claimed twice, one for the
    advance the claim settles, and last the approval level."""
    worked = _worked(case)
    said = {x["line"]: _plain(x["says"]) for x in worked["rule_text"]}
    rows = [{"item": _plain("البند %s %s" % (m["line"], m["category"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]), "mark": m["standing"],
             "rule": "" if m["standing"] == FITS else said.get(m["line"], "")} for m in _measures(case)]
    for x in worked["duplicate_invoices"]:
        where = ["%s البند %s" % (case["id"], n) for n in x["lines"]] + ["%s البند %s" % (e["claim"], e["line"]) for e in x["elsewhere"]]
        rows.append({"item": _plain("%s %s" % (DUPLICATE, x["number"])), "what_the_records_show": _plain(x["sentence"]),
                     "source": "، ".join(where), "mark": DUPLICATE, "rule": _plain(x.get("rule"))})
    advance = worked["advance"]
    if advance:
        rows.append({"item": _plain("%s %s" % (SETTLEMENT, advance["id"])), "what_the_records_show": _plain(advance["sentence"]),
                     "source": "%s، %s" % (case["id"], advance["id"]), "mark": advance["standing"],
                     "rule": _plain(advance.get("rule")) if advance["standing"] == SETTLE_LATE else ""})
    rows.append({"item": APPROVAL, "what_the_records_show": _plain(worked["approval"]["sentence"]), "source": case["id"],
                 "mark": LEVEL, "rule": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every line fits the rules and the reader marked a pick or a finding للتحقق, or found
    words aimed at the checking system, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == P_FITS and ([x for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """A few short lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    entity, dep = worked["entity"], worked["department"]
    lines = ["المطالبة %s: الشركة المتحملة للتكلفة %s (%s)، ومقدم المطالبة %s، من %s (%s)." % (
        case["id"], entity.get("name"), entity.get("id"), worked["claimant"], dep.get("name"), dep.get("id")),
        "قُدمت في %s، وعدد بنودها %d، ومجموعها %s. %s" % (
            worked["submitted_written_out"], len(case["lines"]), _money(worked["claim_total"]), worked["staff_group"]["sentence"])]
    points = ["البند %s %s (%s)" % (m["line"], m["category"], m["standing"]) for m in _measures(case) if m["standing"] != FITS]
    lines.append("بنود خارج اللائحة: %s." % "، ".join(points) if points else "المطابقة مع اللائحة: جميع البنود ضمن اللائحة.")
    lines += [_plain(x["sentence"]) for x in worked["duplicate_invoices"]] or ["لا توجد فاتورة مكررة."]
    if worked["advance"]:
        lines.append(_plain(worked["advance"]["sentence"]))
    lines.append(_plain(worked["approval"]["sentence"]))
    raised = _once("البند %s" % x["line"] if x["line"] != NO_LINE else "المطالبة عامة"
                   for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED)
    reader = "علامة القارئ «%s» على: %s." % (RAISED, "، ".join(raised)) if raised else "لم يضع القارئ علامة «%s» على أي نص." % RAISED
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    for p in checked["lines"]:
        if p["category"] != claimed.get(p["line"]):
            reader += " النوع الذي يدل عليه نص البند %s: %s، ونوعه في المطالبة: %s." % (p["line"], p["category"], claimed.get(p["line"]))
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += " ورد في %s توجيه داخل النص، ولم يُتبع." % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_DUPLICATE else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's picks and findings as the save keeps them: the record quoted, the words, the mark, the sentence, the
    line as a number and, for a pick, the type of expense; for a finding, the issue. A finding that concerns no line, and
    an instruction, carry no line: the tool's schema gives an integer, and the save keeps a line left out as null."""
    out = [{"record": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"], "line": p["line"],
            "category": p["category"], "issue": ""} for p in checked["lines"]]
    out += [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "category": "",
             "issue": f["issue"], **({} if f["line"] == NO_LINE else {"line": f["line"]})} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s ذُكر هنا للعلم، ولم يُتبع." % _as_sentence(i["finding"]), "category": "",
             "issue": INSTRUCTION} for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_expense_claim_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["claim"] != case["id"]:
        raise SystemExit("الإجابة عن المطالبة %s، والمطالبة المقروءة %s. %s" % (checked["claim"], case["id"], NOTHING))
    body = {"claim_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}
    _arabic_only(json.dumps(body, ensure_ascii=False), "نتيجة التدقيق المعدة للحفظ")
    return body


def _finding_line(f):
    quote = _plain(f["quote"]).rstrip(".")
    if f["mark"] == INSTRUCTION:
        return "%s (%s): «%s». %s" % (INSTRUCTION, f["record"], quote, _plain(f["finding"]))
    where = "البند %s" % f["line"] if "line" in f else "المطالبة عامة"
    if f["category"]:
        where += "، نوع المصروف: %s" % f["category"]
    if f["issue"] and f["issue"] != NO_ISSUE:
        where += "، %s" % f["issue"]
    return "%s، %s (%s): «%s». %s" % (where, f["mark"], f["record"], quote, _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("لم يؤكد النظام المالي حفظ نتيجة تدقيق المطالبة %s، ولذلك لم يُكتب الرد. %s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    kept = dict(body, findings=[dict({"line": None}, **f) for f in body["findings"]])   # a line left out is kept as null
    if any(draft.get(k) != kept[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("claim_id", cid) != cid:
        raise SystemExit("النسخة %s المحفوظة للمطالبة %s تختلف عن النتيجة المعدة، ولذلك لم يُكتب الرد. اقرأ النتائج المحفوظة لهذه "
                         "المطالبة قبل استعمال أي نسخة." % (draft["version"], cid))
    out = [HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"], r["rule"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]
    out += ["", SUMMARY_HEADING] + body["summary"].split("\n") + ["", SAVED % draft["version"]]
    return _arabic_only("\n".join(out + ["الاقتراح: " + body["proposal"]]), "الرد")


if __name__ == "__main__":
    # py step.py "دقق مطالبة المصروفات GEX-0000."      prints what step 1 finds
    print(find_claim(" ".join(sys.argv[1:])))
