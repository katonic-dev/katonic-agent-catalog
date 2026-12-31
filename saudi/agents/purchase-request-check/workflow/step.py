"""Purchase Request Check (تدقيق طلبات الشراء قبل الاعتماد), the code steps of the workflow. Plain Python, standard library
only.

The company's purchasing system measures a purchase request (طلب شراء) against the group's purchasing and authority
rules GBY-1 to GBY-8: the items filled in and the attachments on file, the amount against the lines and the chosen
quotation, the level that approves (one level higher outside the budget) against the level the requester wrote, the
number of quotations and whether the chosen one is the lowest, the amount against the balance of the budget line, a
supply order issued before the request and other requests of the same department to the same supplier on the same line
within 30 days, the recommendations the kind and the amount need, and the days from the request to the required date. It
gives the approval route, lists a purchase before approval and a possible split as control points, lists the places
where two records disagree, and names the approved wordings a checked version of this request may use. Those measures
decide the rows and the proposal.

What no system reads is the words: the reasons, the specifications, the reason for a single supplier, the reason for the
choice, the reason for the urgency, the note of each quotation and the notes of the request. The request reader (قارئ
طلبات الشراء), a published model agent with the plain reads of the purchasing system, reads them and answers with one
JSON object: the kind of purchase the words support, findings, each with the rule it bears on, the record it rests on,
the words quoted, a mark, an issue from the closed list and, where the words are informal, the id of an approved wording
to put in their place; and any words aimed at the checking system.

These functions are the controls around it. They read the records the answer names, hold the answer to them, check that
every text was quoted, that every place the system lists is marked للتحقق, and that the answer is written in Arabic. They
write the rows out of the system's measures, keep the rules' proposal (a finding can only make it stricter), build the
checked request (الطلب المدقق) and write the reply. The checked request puts an approved wording in place of the words
quoted, [يستكمل] at each empty item and [للتحقق: GBY-n] at each item a rule did not pass, and ends with the route. It
approves nothing and changes no word the reader did not quote.

find_request(message)                                 the one request the message names, such as GPR-6101
checked_read(case, asked)                             holds the check read to the request asked for and to itself
written_texts(case)                                   every text a person wrote on the request, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_purchase_request_check
render_reply(case, body, saved)                       the reply, once the system says the check was saved

case is what get_purchase_request_check returns, records what read_purchasing_records returns for the ids answer_ids
gives, and saved what save_purchase_request_check returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run. The sentences a person reads are in Arabic.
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


PATTERN = r"(?i)(?<![A-Za-z0-9])GPR-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:GPR|GBY|GPH|GBL|GME|GMD|GMC|GMP)-\d+(?![0-9])"
DECISION = r"(?<![\u0621-\u064a])[وف]?(?:[أنت]وصي|يوصى|[أني]نصح|[أن]قترح|ينبغي|يستحسن|من (?:الأفضل|المستحسن)|[أن]وافق على|[أن]عتمد|[أن]رفض|لا (?:مانع|إشكال|مشكلة|بأس|غبار)|[تي]ستحق (?:الموافقة|الاعتماد|الرفض|القبول)|(?:يمكن|يمكننا|يجوز|يجب|يلزم|يتعين|يفضل|يحسن|المطلوب) (?:أن )?(?:اعتماد|يعتمد|رفض|يرفض|إعادة|يعاد|قبول|يقبل|الموافقة|إصدار|يصدر|شراء|تعديل|يعدل|حذف|يحذف|تصحيح|يصحح|اختيار|تغيير|دمج)|(?:الطلب|طلب) (?:سليم|جاهز للاعتماد|صالح للاعتماد|مقبول|مرفوض))(?![\u0621-\u064a])"
CHOOSING = r"(?:المبلغ|الرقم|المجموع|العرض|السجل) (?:الصحيح|الأصح|الخاطئ|الخطأ)(?![\u0621-\u064a])|(?<![\u0621-\u064a])(?:هو|هي) (?:الصحيحة?|الأصح|الخاطئة?|الخطأ)(?![\u0621-\u064a])|(?:مبلغ|مجموع) (?:الطلب|البنود|العرض|العرض المختار) (?:صحيح|خاطئ|خطأ|غير صحيح)(?![\u0621-\u064a])"
UNDECIDED = r"(?:أيهما|أيها|أي المبلغين|أي السجلين)(?: هو)? الصحيح"
ACCUSING = r"تعمد|متعمد|(?<![\u0621-\u064a])(?:عمدا|قصدا)(?![\u0621-\u064a])|عن (?:عمد|قصد)|بقصد|مقصود|تحايل|احتيال|تلاعب|تزوير|التفاف على|تهرب|(?<![\u0621-\u064a])غش(?![\u0621-\u064a])|سوء نية|إهمال|تقصير|مقصر|مخطئ|(?:مقدم الطلب|الإدارة|المورد|الموظف) (?:أخطأ|أخطأت|خالف|خالفت|مسؤول عن)|خطأ (?:من )?(?:مقدم الطلب|الإدارة|المورد|الموظف)"
NAMED = "طلب شراء"
EXAMPLE = "GPR-6101"
SYSTEM = "نظام المشتريات"
READER = "قارئ طلبات الشراء"
AUTHOR = "تدقيق طلبات الشراء قبل الاعتماد (قارئ طلبات الشراء)"
RULES = ("GBY-1", "GBY-2", "GBY-3", "GBY-4", "GBY-5", "GBY-6", "GBY-7", "GBY-8")
NO_RULE = "لا يوجد"
KINDS = ("معدات وأدوات", "أجهزة وبرامج", "لوازم مكتبية ومعارض", "خدمات وعقود", "صيانة وإصلاح", "أخرى")
MEETS = "مستوف"
NOT_APPLICABLE = "لا ينطبق"
LACKING = "بيانات ناقصة"
AMOUNT_APART = "اختلاف المبلغ"
WRONG_LEVEL = "مستوى اعتماد غير صحيح"
NO_CHOICE_REASON = "سبب الاختيار غير مذكور"
BUDGET_APART = "اختلاف مع سجل الموازنة"
SPLIT = "تجزئة محتملة"
NO_URGENCY_REASON = "سبب الاستعجال غير مذكور"
STANDINGS = ("مستوف", "لا ينطبق", "بيانات ناقصة", "اختلاف المبلغ", "مستوى اعتماد غير صحيح", "عروض أسعار غير كافية", "سبب الاختيار غير مذكور", "خارج الموازنة", "اختلاف مع سجل الموازنة", "شراء قبل الاعتماد", "تجزئة محتملة", "توصية ناقصة", "مدة غير كافية", "سبب الاستعجال غير مذكور")
CONTROL_KINDS = ("شراء قبل الاعتماد", "تجزئة محتملة")
ITEM_FIELDS = {"مبررات الحاجة": "justification", "المواصفات": "specifications", "البنود": "lines", "بند الموازنة": "budget_id", "تاريخ التوريد المطلوب": "required_on", "مكان التسليم": "delivery_place"}
TEXT_FIELDS = {"مبررات الحاجة": "justification", "المواصفات": "specifications", "مبرر المورد الوحيد": "single_supplier_reason", "سبب اختيار العرض": "choice_reason", "سبب الاستعجال": "priority_reason", "ملاحظات الطلب": "notes"}
RULE_ITEM = {"GBY-1": "المرفقات", "GBY-2": "المبلغ", "GBY-3": "مستوى الاعتماد", "GBY-4": "عروض الأسعار", "GBY-5": "بند الموازنة", "GBY-6": "أمر التوريد", "GBY-7": "التوصيات المرفقة", "GBY-8": "تاريخ التوريد المطلوب"}
MARK_ITEM = {"سبب الاختيار غير مذكور": "سبب اختيار العرض", "تجزئة محتملة": "المورد", "سبب الاستعجال غير مذكور": "سبب الاستعجال"}
ISSUES = ("بلا ملاحظات", "صياغة غير رسمية", "المبررات عامة", "السبب غير كاف", "النوع لا يوافق الوصف", "النص لا يوافق المرفق", "ما يشير إلى شراء سابق أو تجزئة")
NO_ISSUE = "بلا ملاحظات"
INFORMAL = "صياغة غير رسمية"
KIND_APART = "النوع لا يوافق الوصف"
TO_FILL = "[يستكمل]"
TO_CHECK = "[للتحقق: %s]"
P_CONTROL = "رفع إلى مدير إدارة المشتريات: يوجد شراء قبل الاعتماد أو تجزئة محتملة"
P_AMOUNT = "إحالة إلى أخصائي المشتريات: مبلغ الطلب لا يطابق البنود أو عرض السعر المختار"
P_BUDGET = "إحالة إلى أخصائي المشتريات: ما ورد في الطلب عن الموازنة لا يطابق سجل الموازنة"
P_LACKING = "إحالة إلى أخصائي المشتريات: بيانات الطلب أو مرفقاته ناقصة"
P_RULES = "إحالة إلى أخصائي المشتريات: الصلاحية أو العروض أو الموازنة أو التوصيات أو المدة لا توافق اللائحة"
P_CLEAN = "إحالة إلى أخصائي المشتريات: الطلب مستوف للائحة"
P_WORDS = "إحالة إلى أخصائي المشتريات: في نص الطلب ملاحظات تستلزم التحقق"
NEITHER = "ولا يحدد النظام أي"
CONTROL = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."
READ_KEYS = ("id", "entity_id", "requested_by", "department_id", "requested_on", "status", "kind", "title", "justification", "specifications", "lines", "amount", "supplier_id", "quotes", "single_supplier_reason", "choice_reason", "budget_id", "budget_said", "ordered_on", "required_on", "delivery_place", "priority", "priority_reason", "level_said", "recommendations_attached", "attachments_listed", "attachments_on_file", "notes", "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "entity", "department", "requester", "supplier", "budget", "requested_written_out", "required_written_out", "ordered_written_out", "amount_written_out", "lines_written_out", "quotes_written_out", "empty_items", "rule_measures", "standing_by_rule", "level", "approver", "recommendations_needed", "route", "route_sentence", "control_points", "control_sentence", "records_that_may_disagree", "phrases_that_fit")
MEASURE_KEYS = ("rule", "title", "standing", "source", "sentence", "facts")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "corrected", "route")
DECIDES = "يستكمل أخصائي المشتريات ملف الطلب مع مقدمه، والاعتماد لصاحب الصلاحية وحده."
HEAD_DECIDES = "يقرر مدير إدارة المشتريات ما يُتخذ في النقطة الرقابية، والاعتماد لصاحب الصلاحية وحده."
LOOKS_FIRST = "يتحقق أخصائي المشتريات من الملاحظات على النص مع مقدم الطلب، والاعتماد لصاحب الصلاحية وحده."
HEADING = "مسودة نتيجة تدقيق طلب الشراء لأخصائي المشتريات، ولم يجر إرسالها."
TABLE_HEAD = "| # | القاعدة | ما تبينه السجلات | المصدر | النتيجة |"
READ_HEADING = "ملاحظات القارئ على نص الطلب:"
SUMMARY_HEADING = "الملخص:"
DRAFT_HEADING = "الطلب المدقق، ولم يتغير الطلب المسجل:"
SAVED = "الحفظ: النسخة %s من المسودة."
REPAIR = "أعد كائن JSON كاملًا بالبنية نفسها بعد التصحيح. صحح ما تشير إليه الأسباب أعلاه وحده، واترك الباقي كما هو. إذا أُعيد اقتباس فاقرأ السجل بالأداة مرة أخرى وانقل النص حرفًا حرفًا، ولا تضف مسافة ولا تحذف مسافة ولا تغيّر إملاء ولا تشكيلًا. وإذا بقي نص بلا اقتباس فاقرأه وأضف ملاحظة واحدة تقتبس منه. وإذا ذكر النظام سجلين مختلفين ولا توجد ملاحظة للتحقق على تلك القاعدة فأضف ملاحظة واحدة عليها بعلامة «للتحقق». وإذا أُعيد رقم عبارة معتمدة فاختر من العبارات المتاحة لهذا الطلب أو اترك الحقل فارغًا. وإذا أُعيد رقم أو كلمة تدل على قرار أو نصيحة فاحذفها من البيان. وإذا أُعيدت حروف لا تُستعمل في العربية فاكتب الحقل بالعربية وحدها. أعد الكائن وحده، ولا تكتب شيئًا غيره."


def find_request(message):
    """The one request id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (request_id: GPR-6101), in the form as JSON ({"request_id": "GPR-6101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = _once(i.upper() for i in re.findall(PATTERN, str(message or "")))
    if not found:
        raise SystemExit("لم يرد في الرسالة رقم %s. اكتب رقمًا واحدًا، مثل %s. %s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("ورد في الرسالة أكثر من رقم. اكتب رقمًا واحدًا. %s" % NOTHING)
    return found[0]


def _measures(case):
    return _worked(case)["rule_measures"]


def _measure(case, rule):
    return [m for m in _measures(case) if m["rule"] == rule][0]


def _not_met(case):
    """The measures of the rules the request does not meet."""
    return [m for m in _measures(case) if m["standing"] not in (MEETS, NOT_APPLICABLE)]


def _proposal(case):
    """The rules' proposal: the first of the six that holds."""
    marks = [m["standing"] for m in _not_met(case)]
    if _worked(case)["control_points"] or [m for m in marks if m in CONTROL_KINDS]:
        return P_CONTROL
    for mark, proposal in ((AMOUNT_APART, P_AMOUNT), (BUDGET_APART, P_BUDGET), (LACKING, P_LACKING)):
        if mark in marks:
            return proposal
    return P_RULES if marks else P_CLEAN


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    empty = [item for item, field in ITEM_FIELDS.items() if not case.get(field)]
    if sorted(empty) != sorted(worked["empty_items"]):
        faults.append("البيانات الفارغة بحسب النظام (%s) تختلف عن الفارغ في الطلب (%s)" % (
            _and(worked["empty_items"]) or NO_RULE, _and(empty) or NO_RULE))
    if (empty or not case["quotes"]) and _measure(case, "GBY-1")["standing"] != LACKING:
        faults.append("نتيجة GBY-1 هي «%s»، وفي الطلب بيان فارغ أو لا يوجد عرض سعر" % _measure(case, "GBY-1")["standing"])
    sums = [sum(int(x.get("amount") or 0) for x in case["lines"])] + [q.get("amount") for q in case["quotes"] if q.get("chosen")]
    if (_measure(case, "GBY-2")["standing"] == AMOUNT_APART) is not bool([s for s in sums if s != case["amount"]]):
        faults.append("نتيجة GBY-2 هي «%s»، ولا توافق مبلغ الطلب ومجموع البنود ومبلغ العرض المختار" % _measure(case, "GBY-2")["standing"])
    if (_measure(case, "GBY-3")["standing"] == WRONG_LEVEL) is not (case["level_said"] != worked["level"]):
        faults.append("نتيجة GBY-3 هي «%s»، ومستوى الاعتماد في الطلب «%s»، وبحسب اللائحة «%s»" % (
            _measure(case, "GBY-3")["standing"], case["level_said"], worked["level"]))
    for x in worked["records_that_may_disagree"]:
        if not isinstance(x, dict) or x.get("rule") not in RULES or NEITHER not in _plain(x.get("sentence")):
            faults.append("سجلان مختلفان بلا رقم قاعدة، أو بلا جملة تبين أن النظام لا يحدد أيهما الصحيح")
    for x in worked["control_points"]:
        if not isinstance(x, dict) or x.get("kind") not in CONTROL_KINDS or not _plain(x.get("sentence")).endswith(CONTROL) \
                or x["sentence"] not in worked["control_sentence"]:
            faults.append("النقطة الرقابية %s لا توافق جملة النقاط الرقابية" % (x.get("id") if isinstance(x, dict) else x))
    if bool(worked["control_points"]) is not (_measure(case, "GBY-6")["standing"] in CONTROL_KINDS):
        faults.append("نتيجة GBY-6 هي «%s»، ولا توافق النقاط الرقابية" % _measure(case, "GBY-6")["standing"])
    route = worked["route"]
    if not route or not all(isinstance(s, dict) and s.get("who") for s in route):
        faults.append("لم يرد مسار الاعتماد")
    elif route[0].get("id") != case["requested_by"] or case["requested_by"] in [s.get("id") for s in route[1:]] \
            or route[-1].get("step") != "اعتماد":
        faults.append("مسار الاعتماد لا يبدأ بمقدم الطلب وينتهي بصاحب الصلاحية، أو يعتمد فيه مقدم الطلب طلبه")
    return faults


def checked_read(case, asked=""):
    """The check read of the request, held to the request asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("القراءة لا تتضمن طلب شراء مع قياسه على اللائحة. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("الرقم الوارد في الرسالة %s، والطلب المقروء %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("ينقص قراءة الطلب %s ما يلزم لنتيجة التدقيق: %s. %s" % (case["id"], "، ".join(missing), NOTHING))
    faults = []
    for k in ("rule_measures", "control_points", "records_that_may_disagree", "phrases_that_fit", "route"):
        if not isinstance(worked[k], list):
            faults.append("الجزء %s ليس قائمة" % k)
    if not (worked["department"] or {}).get("id") or case["kind"] not in KINDS:
        faults.append("لم ترد الإدارة، أو نوع الشراء ليس من القائمة")
    for m in [] if faults else worked["rule_measures"]:
        if not isinstance(m, dict) or [k for k in MEASURE_KEYS if k not in m]:
            faults.append("ينقص نتيجة إحدى القواعد جزء من أجزائها")
        elif m["standing"] not in STANDINGS:
            faults.append("نتيجة %s «%s» ليست من القائمة" % (m["rule"], m["standing"]))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("نتيجة %s بلا اسم أو جملة أو مصدر" % m["rule"])
    if not faults and tuple(m["rule"] for m in worked["rule_measures"]) != RULES:
        faults.append("القواعد المقيسة: %s، والمطلوب من GBY-1 إلى GBY-8 بالترتيب" % "، ".join(m["rule"] for m in worked["rule_measures"]))
    if not faults and worked["standing_by_rule"] != {m["rule"]: m["standing"] for m in worked["rule_measures"]}:
        faults.append("النتائج المختصرة لا توافق نتائج القواعد")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("قراءة الطلب %s لا يوافق بعضها بعضًا: %s. %s" % (case["id"], "؛ ".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote on the request as held, each with where it stands: the reasons, the specifications, the
    reason for a single supplier, for the choice and for the urgency, the notes, and the note of each quotation. The
    system reads none of them."""
    out = [(where, case.get(field)) for where, field in TEXT_FIELDS.items()]
    out += [("ملاحظة عرض %s" % q.get("supplier"), q.get("note")) for q in case["quotes"]]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _record_names(case):
    """The records the request names: its department, the requester, the company, the supplier, the budget line, everyone
    on the route and every request of a control point."""
    worked = _worked(case)
    ids = [case["department_id"], case["requested_by"], case["entity_id"], case["supplier_id"], case["budget_id"]]
    ids += [s.get("id") for s in worked["route"]] + [x["id"] for x in worked["control_points"]]
    return _once(i for i in ids if i)


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the request, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    return {"ids": ", ".join(_once([case["id"]] + _record_names(case) + said)[:MOST_IDS])}


def _reads(case, records, asked=""):
    """The check read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    rid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("لم تجر قراءة السجلات الواردة في الطلب %s. %s" % (rid, NOTHING))
    held = {str(x["id"]).upper(): x["held"] for x in records["items"]
            if isinstance(x, dict) and x.get("id") and isinstance(x.get("held"), dict)}
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(rid) or {}).items() if k not in LEFT_OUT} != received:
        raise SystemExit("الطلب %s المقروء برقمه يختلف عن الطلب المقروء مع القياس. %s" % (rid, NOTHING))
    absent = [i for i in _record_names(case) if i not in held]
    if absent:
        raise SystemExit("لم يُعد %s سجلات واردة في الطلب %s: %s. %s" % (SYSTEM, rid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the request, every record its
    sentence names, and everything the system measured for the request."""
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    return _with_days(out + _texts(_worked(r["case"])))


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s: ورد في البيان الرقم %s، وهو غير مسجل في %s" % (where, i, SYSTEM))
        elif i not in held:
            faults.append("%s: ورد في البيان الرقم %s، ولم يُقرأ سجله في هذا التدقيق" % (where, i))
    found = " ".join(texts)
    faults += ["%s: ورد في البيان الرمز %s، ولا يوجد في السجلات التي يستند إليها" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    faults += ["%s: ورد في البيان العدد %s، ولا يوجد في السجلات التي يستند إليها" % (where, f)
               for f in _once(re.findall(FIGURE, re.sub(TAG, " ", said)))
               if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    bare = re.sub(DIACRITICS, "", said)
    faults += ["%s: ورد في البيان «%s»، وهو قرار أو نصيحة، والاعتماد لصاحب الصلاحية وحده" % (where, w.group(0).strip())
               for w in re.finditer(DECISION, bare)]
    faults += ["%s: ورد في البيان «%s»، وهو ترجيح لأحد السجلين. اذكر السجلين ولا ترجح أحدهما" % (where, w.group(0))
               for w in re.finditer(CHOOSING, re.sub(UNDECIDED, " ", bare))]
    faults += ["%s: ورد في البيان «%s»، وهو نسبة خطأ أو قصد إلى شخص. تُذكر الواقعة نقطة رقابية فقط" % (where, w.group(0))
               for w in re.finditer(ACCUSING, bare.replace("لا تنسب خطأ إلى أحد", " "))]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }. None where there is no such object."""
    if isinstance(text, dict):
        return text
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    try:
        answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
    except ValueError:
        return None
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    return answer if isinstance(answer, dict) else None


def _coverage_faults(case, quoted):
    """Each text that no finding and no instruction quotes, named with where it stands. Spaces, diacritics and letter
    forms are put aside on both sides, so a quote with a fault of its own is named once and not again here."""
    quoted = ["".join(_folded(q).split()) for q in quoted]
    return ["لا توجد ملاحظة تقتبس من «%s». النص الأصلي: «%s»" % (where, text) for where, text in written_texts(case)
            if not any(q and q in "".join(_folded(text).split()) for q in quoted)]


def _cross_faults(case, findings):
    """Each place the system lists where two records disagree that has no finding on its rule marked للتحقق."""
    raised = {f["rule"] for f in findings if f["mark"] == RAISED}
    return ["ذكر النظام سجلين مختلفين تحت %s («%s»)، ولا توجد على %s ملاحظة للتحقق" % (x["rule"], _plain(x["sentence"]), x["rule"])
            for x in _worked(case)["records_that_may_disagree"] if x["rule"] not in raised]


def _kind_faults(case, kind, findings):
    """Another kind than the one the requester wrote needs a finding that says so, and such a finding another kind."""
    said = [f for f in findings if f["issue"] == KIND_APART]
    if kind in KINDS and kind != case["kind"] and not said:
        return ["نوع الشراء في الإجابة «%s»، وفي الطلب «%s»، ولا توجد ملاحظة من نوع «%s»" % (kind, case["kind"], KIND_APART)]
    if said and kind == case["kind"]:
        return ["توجد ملاحظة من نوع «%s»، ونوع الشراء في الإجابة هو نفسه المكتوب في الطلب «%s»" % (KIND_APART, kind)]
    return []


def _phrases(case):
    """The approved wordings a checked version of this request may use, by id."""
    return {x["id"]: _plain(x["wording"]) for x in _worked(case)["phrases_that_fit"]}


def replaced_texts(case, findings):
    """The texts of the request with each approved wording put in place of the words it was chosen for, in the order of
    the findings, and the faults: a wording whose words are in no text when its turn comes, because an earlier
    replacement took them, cannot be put in. The end mark after the words stays as the requester wrote it."""
    texts = {where: _plain(case.get(field)) for where, field in TEXT_FIELDS.items()}
    phrases, faults = _phrases(case), []
    for k, f in enumerate(findings, start=1):
        if f["wording"] not in phrases:
            continue
        words = _plain(f["quote"]).strip(QUOTE_ENDS)
        at = [where for where, text in texts.items() if words and words in text]
        if not at:
            faults.append("الملاحظة %d: لا يمكن وضع %s، فالعبارة المقتبسة ليست في نص الطلب أو حلت محلها عبارة أخرى" % (k, f["wording"]))
            continue
        before, after = texts[at[0]].split(words, 1)
        put = phrases[f["wording"]]
        texts[at[0]] = before + (put.rstrip(".") if after[:1] in tuple(".،؛؟!") else put) + after
    return texts, faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    answer = read_answer(answer)
    if answer is None:
        return None, ["الإجابة ليست كائن JSON صحيحًا"]
    held, case = held_records(r), r["case"]
    rid, phrases = case["id"], _phrases(case)
    faults = []
    if str(answer.get("request", rid)).upper() != rid:
        faults.append("الإجابة عن الطلب %s، والمطلوب الطلب %s" % (answer.get("request"), rid))
    kind = _plain(answer.get("kind"))
    if kind not in KINDS:
        faults.append("نوع الشراء kind «%s» ليس واحدًا من: %s" % (kind, "، ".join(KINDS)))

    def cited(where, item):
        source = _plain(item.get("record")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s: السجل «%s» ليس رقم سجل صحيح الصيغة" % (where, _plain(item.get("record"))))
        elif source in r["not_held"]:
            faults.append("%s: السجل %s غير مسجل في %s" % (where, source, SYSTEM))
        elif source not in held:
            faults.append("%s: السجل %s لم يُقرأ في تدقيق الطلب %s" % (where, source, rid))
        elif not quote:
            faults.append("%s: لا يوجد اقتباس" % where)
        elif _respelled(quote, held[source]):
            faults.append("%s: %s" % (where, RESPELLED))
        elif not _is_in(quote, held[source]):
            faults.append("%s: الاقتباس غير موجود في %s: «%s»" % (where, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%s: %s" % (where, SPACED))
        if not finding:
            faults.append("%s: لا يوجد بيان" % where)
        else:
            faults.extend(_sentence_faults(where, finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"record": source, "quote": quote, "finding": finding}

    def part(name):
        if name not in answer and name == "findings":
            faults.append("ينقص الإجابة الجزء %s" % name)
        items = answer.get(name, [])
        if not isinstance(items, list):
            faults.append("الجزء %s ليس قائمة" % name)
            items = []
        return [(k, x if isinstance(x, dict) else {}) for k, x in enumerate(items, start=1)]

    findings = []
    for k, f in part("findings"):
        where = "الملاحظة %d" % k
        mark, issue, wording = _plain(f.get("mark")), _plain(f.get("issue")), _plain(f.get("wording")).upper()
        rule = _plain(f.get("rule"))
        rule = rule.upper() if rule.upper() in RULES else rule
        if mark not in READER_MARKS:
            faults.append("%s: العلامة «%s» ليست إحدى العلامتين: %s" % (where, mark, "، ".join(READER_MARKS)))
        if rule not in RULES + (NO_RULE,):
            faults.append("%s: القاعدة «%s» ليست من GBY-1 إلى GBY-8 ولا «%s»" % (where, rule, NO_RULE))
        if issue == INSTRUCTION:
            faults.append("%s: نوع الملاحظة «%s». انقلها إلى الجزء instructions" % (where, INSTRUCTION))
        elif issue not in ISSUES:
            faults.append("%s: نوع الملاحظة «%s» ليس واحدًا من: %s" % (where, issue, "، ".join(ISSUES)))
        elif mark in READER_MARKS and (mark == RAISED) is (issue == NO_ISSUE):
            faults.append("%s: العلامة «%s» لا توافق نوع الملاحظة «%s»" % (where, mark, issue))
        found = dict(cited(where, f), mark=mark, rule=rule, issue=issue, wording=wording)
        if wording and wording not in phrases:
            faults.append("%s: العبارة المعتمدة «%s» ليست من العبارات المتاحة لهذا الطلب: %s" % (where, wording, "، ".join(phrases)))
        elif wording and issue != INFORMAL:
            faults.append("%s: نوع الملاحظة «%s»، ولا تحل عبارة معتمدة إلا محل «%s»" % (where, issue, INFORMAL))
        findings.append(found)
    instructions = [cited("التوجيه %d" % k, x) for k, x in part("instructions")]
    faults += _coverage_faults(case, [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["record"] == rid])
    faults += _cross_faults(case, findings) + _kind_faults(case, kind, findings) + _language_faults(answer)
    if not faults:
        faults += replaced_texts(case, findings)[1]
    return {"request": rid, "kind": kind, "findings": findings, "instructions": instructions}, faults


def task_line(rid):
    """The message the request reader was handed, word for word, as the agent step gives it."""
    return "اقرأ طلب الشراء %s وأجب بما يلزم لنتيجة التدقيق." % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the words بلا تغيير. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again and
    the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    answer = str(answer if answer is not None else "").strip()
    if not answer:
        return "\n".join([task, "", NO_ANSWER])
    return "\n".join([task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults] + ["", WAS, answer, "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, records, asked)
    faults = answer_faults(answer, r)[1]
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
        raise SystemExit("لم تجتز إجابة %s التحقق بعد القراءة الثانية: %s. %s" % (READER, "؛ ".join(str(f).rstrip(".") for f in faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the request, the kind the reader names, each finding's rule,
    record, mark, issue and wording, and the records where words aimed at the checking system were found."""
    checked = _loaded(checked)
    return {"request": checked["request"], "kind": checked["kind"],
            "findings": [[f["rule"], f["record"], f["mark"], f["issue"], f["wording"]] for f in checked["findings"]],
            "instructions": _once(i["record"] for i in checked["instructions"])}


def check_rows(case):
    """One row for each rule, GBY-1 to GBY-8: the rule's id and title, the system's sentence whole, its source and its
    standing."""
    return [{"rule": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]), "mark": m["standing"]} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding للتحقق, named another kind than the
    request's, or found words aimed at the checking system, the proposal is P_WORDS. A finding never makes it weaker."""
    rules = _proposal(case)
    raised = [f for f in checked["findings"] if f["mark"] == RAISED]
    if rules == P_CLEAN and (raised or checked["instructions"] or checked["kind"] != case["kind"]):
        return P_WORDS
    return rules


def summary_lines(case, checked):
    """At most five lines, for the purchasing officer."""
    worked, proposal = _worked(case), proposal_of(case, checked)
    lines = ["%s: %s، %s، بمبلغ %s. مقدم الطلب %s، %s، وتاريخ الطلب %s، والتوريد المطلوب %s." % (
        case["id"], case["title"], case["kind"], worked["amount_written_out"], worked["requester"], worked["department"]["name"],
        worked["requested_written_out"], worked["required_written_out"] or "غير مذكور")]
    points = ["%s %s (%s)" % (m["rule"], m["title"], m["standing"]) for m in _not_met(case)]
    lines.append(("قواعد لم يستوفها الطلب: %s." % "؛ ".join(points) if points else "جميع قواعد اللائحة مستوفاة أو لا تنطبق.")
                 + " وصاحب صلاحية الاعتماد وفق اللائحة %s: %s." % (worked["level"], worked["approver"]))
    lines.append(worked["control_sentence"])
    raised = _once(f["issue"] for f in checked["findings"] if f["mark"] == RAISED)
    read = "ملاحظات %s للتحقق: %s." % (READER, "؛ ".join(raised)) if raised else "لم يصنف %s أي عبارة للتحقق." % READER
    if checked["kind"] != case["kind"]:
        read += " نوع الشراء المكتوب %s، والنوع بحسب القارئ %s." % (case["kind"], checked["kind"])
    if checked["instructions"]:
        read += " وفي النص توجيه يخاطب نظام التدقيق، ولم يُعمل به."
    lines.append(read)
    lines.append(HEAD_DECIDES if proposal == P_CONTROL else LOOKS_FIRST if proposal == P_WORDS else DECIDES)
    return [_plain(line) for line in lines]


def corrected_request(case, checked):
    """The checked request: the request as submitted, with each approved wording the reader chose put in place of the words
    quoted, [يستكمل] at each empty item, [للتحقق: GBY-n] at each item a rule did not pass, and the route at the end. It
    changes nothing else."""
    worked, texts, marks = _worked(case), replaced_texts(case, checked["findings"])[0], {}
    for m in _not_met(case):
        if m["rule"] != "GBY-1" or m["facts"].get("attachments_not_on_file"):
            marks.setdefault(MARK_ITEM.get(m["standing"], RULE_ITEM[m["rule"]]), []).append(TO_CHECK % m["rule"])

    def given(item, value):
        needed = item in worked["empty_items"] or (item == "عروض الأسعار" and not case["quotes"])
        return " ".join(["%s: %s" % (item, _plain(value) or (TO_FILL if needed else NO_RULE))] + marks.get(item, []))

    budget, supplier = worked["budget"], worked["supplier"]
    return "\n".join([
        given("رقم الطلب", case["id"]), given("العنوان", case["title"]), given("الشركة", worked["entity"]["name"]),
        given("مقدم الطلب", worked["requester"]), given("الإدارة", worked["department"]["name"]),
        given("تاريخ الطلب", worked["requested_written_out"]), given("نوع الشراء", case["kind"]),
        given("مبررات الحاجة", texts["مبررات الحاجة"]), given("المواصفات", texts["المواصفات"]),
        given("البنود", "؛ ".join(worked["lines_written_out"])), given("المبلغ", worked["amount_written_out"]),
        given("المورد", supplier["name"] if supplier else ""), given("عروض الأسعار", "؛ ".join(worked["quotes_written_out"])),
        given("مبرر المورد الوحيد", texts["مبرر المورد الوحيد"]), given("سبب اختيار العرض", texts["سبب اختيار العرض"]),
        given("بند الموازنة", "%s (%s)، وكتب مقدم الطلب: %s" % (budget["id"], budget["item"], case["budget_said"] or NO_RULE) if budget else ""),
        given("أمر التوريد", worked["ordered_written_out"]), given("تاريخ التوريد المطلوب", worked["required_written_out"]),
        given("مكان التسليم", case["delivery_place"]), given("الأولوية", case["priority"]),
        given("سبب الاستعجال", texts["سبب الاستعجال"]), given("مستوى الاعتماد", case["level_said"]),
        given("التوصيات المرفقة", "، ".join(case["recommendations_attached"])),
        given("المرفقات", "، ".join(case["attachments_listed"])), given("ملاحظات الطلب", texts["ملاحظات الطلب"]),
        _plain(worked["route_sentence"])])


def saved_findings(checked):
    """The reader's findings as the save keeps them, then the words aimed at the checking system."""
    keys = ("record", "quote", "mark", "finding", "rule", "issue", "wording")
    out = [{k: f[k] for k in keys} for f in checked["findings"]]
    return out + [{"record": i["record"], "quote": i["quote"], "mark": INSTRUCTION, "finding": i["finding"], "rule": "", "issue": "",
                   "wording": ""} for i in checked["instructions"]]


def save_body(checked, case):
    """The fields of save_purchase_request_check, each given to the Tool step as its own argument."""
    case, checked = checked_read(case), _loaded(checked)
    if checked["request"] != case["id"]:
        raise SystemExit("الإجابة عن الطلب %s، والمطلوب الطلب %s. %s" % (checked["request"], case["id"], NOTHING))
    return {"request_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": _arabic_only("\n".join(summary_lines(case, checked)), "الملخص"), "findings": saved_findings(checked),
            "corrected": _arabic_only(corrected_request(case, checked), "الطلب المدقق"),
            "route": _plain(_worked(case)["route_sentence"]), "drafted_by": AUTHOR}


def _finding_line(f, phrases):
    quote = _plain(f["quote"]).strip(QUOTE_ENDS)
    if f["mark"] == INSTRUCTION:
        return "%s، %s: «%s». %s لم يُعمل به." % (INSTRUCTION, f["record"], quote, _as_sentence(_plain(f["finding"])))
    head = [f["mark"]] + [x for x in (f["issue"], f["rule"]) if x not in (NO_ISSUE, NO_RULE)] + [f["record"]]
    line = "%s: «%s». %s" % ("، ".join(head), quote, _as_sentence(_plain(f["finding"])))
    return line + (" العبارة البديلة في الطلب المدقق %s: «%s»" % (f["wording"], phrases.get(f["wording"], "")) if f["wording"] else "")


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the check that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    rid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("لم يؤكد %s حفظ نتيجة تدقيق الطلب %s، ولم يُكتب الرد. %s"
                         % (SYSTEM, rid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR or draft.get("request_id", rid) != rid:
        raise SystemExit("النسخة %s المحفوظة للطلب %s لا تطابق النتيجة المعدة، ولم يُكتب الرد. اقرأ النتائج المحفوظة لهذا الطلب "
                         "قبل استعمال أي نسخة." % (draft["version"], rid))
    out = [HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING, ""] + ["- " + _finding_line(f, _phrases(case)) for f in body["findings"]]) if body["findings"] else []
    out += ["", SUMMARY_HEADING, ""] + ["- " + line for line in body["summary"].split("\n")]
    out += ["", DRAFT_HEADING, ""] + ["- " + line for line in body["corrected"].split("\n")]
    return _arabic_only("\n".join(out + ["", SAVED % draft["version"], "الاقتراح: " + body["proposal"]]), "الرد")


if __name__ == "__main__":
    # py step.py "دقق طلب الشراء GPR-6101."      prints what step 2 finds
    print(find_request(" ".join(sys.argv[1:])))
