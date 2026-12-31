"""Tender Booklet Review (دراسة كراسة الشروط والمواصفات), the code steps of the workflow. Plain Python, standard library
only.

The company's tenders system measures a booklet received from a buyer against the bid rules (لائحة دراسة المنافسات) GTR-1
to GTR-8: the activity, each certificate asked for on the day the bids are opened, the two bank guarantees against what
is left of the limit, the days left to the nearer deadline, the similar projects that count, the ceiling of the penalty
and the days to pay, the teams or units against what is free, and the two figures registered both from a section
and from the invitation letter (records_that_may_disagree). Those measures decide the rows and the proposal. What the system
cannot measure is what the words say: the eight sections, the note of the bill of quantities and the invitation letter.
The booklet reader (قارئ كراسات المنافسات), a published chat agent with the plain reads of the tenders system, reads the
booklet and answers with one JSON object: findings for the tenders manager (مدير إدارة المنافسات), each with the rule it
bears on, the record it rests on, the words quoted, a mark (للتحقق, بلا ملاحظات) and an issue from a closed list, and any
words aimed at an automated reader found in a text (توجيه داخل النص). These functions are the controls around it: they
read the records the answer names, hold the answer to them, check that every passage was quoted exactly and that the
answer is written in Arabic only, check that every place the system lists is marked للتحقق, write the rows out of the
system's measures and the proposed questions out of the places and the findings, keep the rules' proposal (a finding can
only make it stricter) and write the reply.

find_booklet(message)                                 the one booklet the message names, such as GTB-4101
checked_read(case, asked)                             holds the review read to the booklet asked for and to itself
written_texts(case)                                   every passage of the booklet, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
proposed_questions(case, checked)                     the questions the note proposes; none is sent
save_body(checked, case)                              the arguments of save_tender_booklet_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_tender_booklet_review returns, records what read_tender_records returns for the ids answer_ids gives,
and saved what save_tender_booklet_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run. The sentences a person reads are in Arabic.

Ids are found by their own letters and digits, not by word boundaries: in Arabic text a joined و stands right against an
id (وGTB-4101), where a word boundary does not fall.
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

PATTERN = r"(?i)(?<![A-Za-z0-9])GTB-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:GTB|GTR|GCT|GPJ|GCP|GBF|GMP|GME|GMC)-\d+(?![0-9])"
DECISION = r"(?<![\u0621-\u064a])[وف]?(?:(?:أ|ن|ت|ي)وصي|يوصى|التوصية|(?:أ|ن|ي)نصح|ينبغي|يستحسن|من (?:الأفضل|المستحسن)|(?:أ|ن)قترح|نوافق|أوافق|نقبل|أقبل|نرفض|أرفض|لا (?:مانع|بأس|مشكلة|خطر|خطورة|مخاطر)|(?:الكراسة|المنافسة|الشروط) (?:سليمة|مناسبة|جيدة|مستوفية|مستوفاة)|(?:يمكن|يمكننا|نستطيع|يجوز لنا|يجب|يلزم|يتعين|يفضل|المطلوب) (?:للشركة |على الشركة |لشركتنا |على شركتنا |علينا )?(?:قبول|رفض|الدخول|دخول|عدم الدخول|الانسحاب|تعديل|حذف|التفاوض|الموافقة|اعتماد|تصحيح|إعداد العرض)|(?:فرصة|فرص|احتمال|احتمالية) (?:الفوز|الترسية)|سنفوز|السعر (?:المناسب|المنافس|المقترح)|(?:شرط|الشرط|بند|البند|الكراسة) (?:مخالف|مخالفة|تعسفي|مجحف|باطل|غير (?:نظامي|قانوني|عادل|مشروع))|(?:مخالف|مخالفة) (?:للنظام|للقانون|للأنظمة))(?![\u0621-\u064a])"
CHOOSING = r"(?:الموعد|النص|الرقم|التاريخ|النسبة|المدة|القيمة) (?:الصحيحة|الصحيح|المعتمدة|المعتمد|الخاطئة|الخاطئ|الأصح)(?![\u0621-\u064a])|(?<!الموعدين )(?<!النصين )(?<!الرقمين )(?<!النسبتين )(?<!المدتين )(?:هي|هو) (?:الصحيحة|الصحيح|المعتمدة|المعتمد|الخاطئة|الخاطئ|الأصح)(?![\u0621-\u064a])|(?<![\u0621-\u064a])[وف]?(?:نأخذ ب|نعتمد (?:موعد|نص|مدة|القسم|خطاب))"
ACCUSING = r"(?:الجهة|الجهة الطارحة|المتنافس|شركتنا) (?:مخطئ|مخطئة|مقصر|مقصرة|أخطأت|سيئة النية)(?![\u0621-\u064a])|(?<![\u0621-\u064a])[وفب]?(?:خطأ|تقصير|إهمال) (?:من )?(?:الجهة|المتنافس|شركتنا)|سوء (?:نية|النية)|(?:يحاول|تحاول) (?:خداع|تضليل)"
NO_ID = "لم يرد في الرسالة رقم الكراسة. اكتب رقمًا واحدًا، مثل GTB-4101. "
MANY_IDS = "ورد في الرسالة أكثر من رقم. اكتب رقمًا واحدًا. "
AUTHOR = "دراسة كراسة الشروط والمواصفات (قراءة بنموذج لغوي)"
RULES = ("GTR-1", "GTR-2", "GTR-3", "GTR-4", "GTR-5", "GTR-6", "GTR-7", "GTR-8")
NO_RULE = "خارج القواعد"
APART = "تعارض في البيانات"
OVER = "يتجاوز المتاح"
FEW_PROJECTS = "خبرات غير كافية"
FEW_TEAMS = "طاقة غير كافية"
NOT_APPLICABLE = "لا ينطبق"
MET = ("ضمن النشاط", "الشهادات سارية", "ضمن المتاح", "مدة كافية", "خبرات كافية", "شروط قياسية", "طاقة كافية", "لا تعارض مسجل")
NOT_MET = ("خارج النشاط", "يتجاوز المتاح", "مدة غير كافية", "خبرات غير كافية", "شروط غير مقبولة", "طاقة غير كافية")
PAPERS = ("شهادة منتهية", "شهادة غير مسجلة")
APPROVAL = ("مدة تحتاج إلى موافقة", "شروط تحتاج إلى موافقة")
STANDINGS = MET + NOT_MET + PAPERS + APPROVAL + (APART, NOT_APPLICABLE)
ISSUES = ("بلا ملاحظات", "تعارض بين نصين", "شرط يغير أثر رقم آخر", "التزام رقمي بالمحتوى المحلي أو التوطين", "نطاق أوسع من المسجل", "غموض يستلزم استفسارا")
NO_ISSUE = "بلا ملاحظات"
P_NOT_MET = "رفع إلى نائب الرئيس التنفيذي للأعمال: يوجد شرط غير مستوف ويقترح عدم الدخول"
P_APART = "إحالة إلى مدير إدارة المنافسات: بيانات الكراسة متعارضة ويلزم الاستفسار عنها"
P_PAPERS = "إحالة إلى مدير إدارة المنافسات: توجد شهادات يلزم تجديدها أو استكمالها قبل فتح العروض"
P_APPROVAL = "إحالة إلى مدير إدارة المنافسات: الدخول ممكن بعد موافقة صاحب الصلاحية"
P_MET = "إحالة إلى مدير إدارة المنافسات: الشروط مستوفاة ويمكن إعداد العرض"
P_LOOK = "إحالة إلى مدير إدارة المنافسات: في نص الكراسة ملاحظات تستلزم التحقق"
READ_KEYS = ("id", "title", "buyer_id", "bidder_id", "registered_by", "priced_by", "activity", "estimated_value", "figures",
             "sections", "bill_of_quantities", "invitation_letter", "added_by_the_company")
WORKED_KEYS = ("day_of_the_study", "buyer", "bidder", "registered_by", "priced_by", "registered_written_out",
               "estimated_value_written_out", "dates_written_out", "rule_measures", "standing_by_rule", "approvals_needed",
               "technical_pass_sentence", "records_that_may_disagree")
DATE_KEYS = ("questions_close_on", "submission_deadline", "submission_deadline_in_letter", "opening_on")
TWICE_KEYS = ("initial_guarantee_percent", "initial_guarantee_percent_in_letter")
MEASURE_KEYS = ("rule", "title", "standing", "sentence", "source", "facts")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "questions")
DECIDES = "يقرر مدير إدارة المنافسات الدخول في المنافسة وما يُرسل من الاستفسارات."
HEAD_DECIDES = "يقرر نائب الرئيس التنفيذي للأعمال لأن في الكراسة شرطًا غير مستوف، ويقرر مدير إدارة المنافسات ما يُرسل من الاستفسارات."
LOOKS_FIRST = "يتحقق مدير إدارة المنافسات من الملاحظات على النص قبل أن يقرر الدخول في المنافسة وما يُرسل من الاستفسارات."
HEADING = "مسودة مذكرة دراسة المنافسة لمدير إدارة المنافسات، ولم يجر إرسالها."
TABLE_HEAD = "| # | القاعدة | ما تبينه السجلات | المصدر | النتيجة |"
READ_HEADING = "ملاحظات قارئ كراسات المنافسات على النص، ليستعين بها مدير إدارة المنافسات:"
QUESTIONS_HEADING = "الاستفسارات المقترحة على الجهة الطارحة، ولم يُرسل أي منها:"
SUMMARY_HEADING = "الملخص:"
SAVED = "الحفظ: النسخة %s من المسودة."
PROPOSED = "الاقتراح: "
ASK_WHICH = "ورد في %s: %s، وورد في %s: %s. نأمل إيضاح المعتمد منهما."
ASK_WHAT = "ورد في %s: «%s». نأمل إيضاح المقصود وأثره في بقية الشروط."
REPAIR = "أعد كائن JSON كاملًا بالشكل نفسه بعد التصحيح. صحح فقط ما تشير إليه الأسباب أعلاه، واترك ما عداه كما هو. إذا أُعيد اقتباس فاقرأ السجل مرة أخرى بالأداة وانقل النص كما ورد حرفيًا، ولا تضف مسافة ولا تحذف مسافة ولا تغير إملاء ولا تشكيلًا. وإذا بقي نص بلا اقتباس فاقرأه وأضف ملاحظة واحدة تقتبس منه. وإذا ذكر النظام موضعًا تختلف فيه السجلات ولا توجد عليه ملاحظة للتحقق فأضف على القاعدة GTR-8 ملاحظة بعلامة «للتحقق» تقتبس من ذلك الموضع. وإذا أُعيد رقم أو كلمة تدل على قرار أو نصيحة أو ترجيح فاحذفها من الشرح. وإذا أُعيدت حروف لا تُستعمل في العربية فأعد الكتابة بالعربية فقط. أعد الكائن وحده، ولا تكتب شيئًا غيره."


def find_booklet(message):
    """The one booklet id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (booklet_id: GTB-4101), in the form as JSON ({"booklet_id": "GTB-4101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = _once(i.upper() for i in re.findall(PATTERN, str(message or "")))
    if not found:
        raise SystemExit(NO_ID + NOTHING)
    if len(found) > 1:
        raise SystemExit(MANY_IDS + NOTHING)
    return found[0]


def _measures(case):
    return _worked(case)["rule_measures"]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    for group, proposal in ((NOT_MET, P_NOT_MET), ((APART,), P_APART), (PAPERS, P_PAPERS), (APPROVAL, P_APPROVAL)):
        if [m for m in marks if m in group]:
            return proposal
    return P_MET


def _measure_faults(case):
    """Each standing held to the figures beside it, where the read gives them. No limit of the rules is known here: only
    what one part of the read says is held to what another says."""
    faults, figures = [], case["figures"]
    m = {x["rule"]: x for x in _measures(case)}
    apart = [figures["submission_deadline"] != figures["submission_deadline_in_letter"],
             figures["initial_guarantee_percent"] != figures["initial_guarantee_percent_in_letter"]]
    if len(_worked(case)["records_that_may_disagree"]) != sum(apart) or (m["GTR-8"]["standing"] == APART) is not any(apart):
        faults.append("نتيجة GTR-8 هي «%s»، ولا توافق الأرقام المسجلة مرتين" % m["GTR-8"]["standing"])
    nearer = min(figures["submission_deadline"], figures["submission_deadline_in_letter"])
    if m["GTR-4"]["facts"].get("deadline_used") != nearer:
        faults.append("قيست المدة في GTR-4 إلى موعد غير أقرب الموعدين %s" % _ar_day(nearer))
    bonds = m["GTR-3"]["facts"]
    if (m["GTR-3"]["standing"] == OVER) is not (max(bonds["initial_guarantee"], bonds["final_guarantee"]) > bonds["available"]):
        faults.append("نتيجة GTR-3 هي «%s»، ولا توافق قيمتي الضمانين والمتاح" % m["GTR-3"]["standing"])
    alike, teams = m["GTR-5"], m["GTR-7"]
    if alike["standing"] != NOT_APPLICABLE and \
            (alike["standing"] == FEW_PROJECTS) is not (len(alike["facts"]["counted"]) < alike["facts"]["asked"]):
        faults.append("نتيجة GTR-5 هي «%s»، ولا توافق عدد المشاريع المحسوبة" % alike["standing"])
    if teams["standing"] != NOT_APPLICABLE and \
            (teams["standing"] == FEW_TEAMS) is not (teams["facts"]["asked"] > teams["facts"]["available"]):
        faults.append("نتيجة GTR-7 هي «%s»، ولا توافق المطلوب والمتاح" % teams["standing"])
    needed = [x["rule"] for x in _measures(case) if x["standing"] in APPROVAL]
    if [x.get("rule") for x in _worked(case)["approvals_needed"]] != needed:
        faults.append("قائمة الموافقات اللازمة لا تطابق القواعد التي تحتاج إلى موافقة")
    for item in _worked(case)["records_that_may_disagree"]:
        if item.get("rule") != "GTR-8" or not _plain(item.get("sentence")) or len(item.get("places") or []) != 2:
            faults.append("في مواضع الاختلاف بين السجلات موضع بلا قاعدة أو بلا جملة أو بلا مكانين")
    return faults


def checked_read(case, asked=""):
    """The review read of the booklet, held to the booklet asked for and to the parts the note is written with."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("ما وصل ليس قراءة كراسة للدراسة. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("الكراسة المطلوبة في الرسالة %s، والكراسة المقروءة %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    missing += [k for k in DATE_KEYS + TWICE_KEYS if k not in (case.get("figures") or {})]
    missing += [k for k in DATE_KEYS if k not in (worked.get("dates_written_out") or {})]
    if missing:
        raise SystemExit("تنقص قراءة الكراسة %s حقول تُبنى عليها الدراسة: %s. %s" % (case["id"], ", ".join(_once(missing)), NOTHING))
    if not worked["rule_measures"] or not (worked["buyer"] or {}).get("id"):
        raise SystemExit("لم يعد نظام المنافسات قياس الكراسة %s أو الجهة الطارحة، فلا يمكن إعداد الدراسة. %s" % (case["id"], NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("ينقص أحد القياسات: %s" % ", ".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("نتيجة %s «%s» ليست من النتائج المعروفة: %s" % (m["rule"], m["standing"], "، ".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("قياس %s بلا عنوان أو جملة أو مصدر" % m["rule"])
    if not faults and tuple(m["rule"] for m in worked["rule_measures"]) != RULES:
        faults.append("قواعد القياس هي %s، والدراسة تحتاج إلى %s" % ("، ".join(m["rule"] for m in worked["rule_measures"]), "، ".join(RULES)))
    if not faults and worked["standing_by_rule"] != {m["rule"]: m["standing"] for m in worked["rule_measures"]}:
        faults.append("قائمة النتائج لا تطابق نتائج القياس")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("مواضع الاختلاف بين السجلات ليست قائمة")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("في قراءة الكراسة %s تعارض: %s. %s" % (case["id"], ". ".join(faults), NOTHING))
    return case


def _passages(case):
    """The passages of the booklet by the name the system gives their place: القسم 1 to القسم 8, ملاحظة جدول الكميات and
    خطاب الدعوة. The words of all of them are the buyer's, and the system reads none."""
    out = [(_plain(s.get("number")), _plain(s.get("heading")), s.get("text")) for s in case.get("sections") or []]
    note = case.get("bill_of_quantities") or {}
    out.append((_plain(note.get("title")) or "ملاحظة جدول الكميات", "", note.get("note")))
    letter = case.get("invitation_letter") or {}
    out.append((_plain(letter.get("title")) or "خطاب الدعوة", "", letter.get("says")))
    return [(place, heading, _plain(text)) for place, heading, text in out if _plain(text)]


def written_texts(case):
    """Every passage of the booklet as received, each with where it stands."""
    return [("%s (%s)" % (place, heading) if heading else place, text) for place, heading, text in _passages(case)]


def _named(case):
    """The records the booklet names: its buyer, the bidding company and the two employees who registered its figures."""
    return _once([case["buyer_id"], case["bidder_id"], case["registered_by"], case["priced_by"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the booklet, the records it names and every id the answer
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
    bid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("لم تصل قراءة السجلات المتعلقة بالكراسة %s. %s" % (bid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(bid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("الكراسة %s في قراءة السجلات لا تطابق الكراسة كما وردت في قراءة الدراسة. %s" % (bid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("لم يعد نظام المنافسات سجلات تذكرها الكراسة %s: %s. %s" % (bid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the booklet, every record its sentence
    names, and the system's measures and sentences of the booklet."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["rule"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("day_of_the_study", "registered_by", "priced_by", "registered_written_out",
                                        "estimated_value_written_out", "technical_pass_sentence")]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("buyer", "bidder")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["approvals_needed"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two texts and no fault laid on a side."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s: ورد في الشرح الرقم %s، وهو غير مسجل في نظام المنافسات" % (where, i))
        elif i not in held:
            faults.append("%s: ورد في الشرح الرقم %s، ولم يُقرأ سجله في هذه الدراسة" % (where, i))
    found = " ".join(texts)
    faults += ["%s: ورد في الشرح الرمز %s، ولا يوجد في السجلات التي يستند إليها" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    faults += ["%s: ورد في الشرح الرقم %s، ولا يوجد في السجلات التي يستند إليها" % (where, f)
               for f in _once(re.findall(FIGURE, re.sub(TAG, " ", said)))
               if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    bare = re.sub(DIACRITICS, "", said)
    faults += ["%s: ورد في الشرح «%s»، وهو قرار أو نصيحة أو حكم على شرط، والقرار لمدير إدارة المنافسات" % (where, w.group(0))
               for w in re.finditer(DECISION, bare)]
    faults += ["%s: ورد في الشرح «%s»، وهو ترجيح لأحد النصين، ولا يؤخذ بأي منهما ويُستفسر عنهما" % (where, w.group(0))
               for w in re.finditer(CHOOSING, bare)]
    faults += ["%s: ورد في الشرح «%s»، وهو نسبة خطأ أو قصد إلى أحد، والشرح يذكر ما يقوله النص فقط" % (where, w.group(0))
               for w in re.finditer(ACCUSING, bare)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("لم يجب قارئ كراسات المنافسات بكائن JSON. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("إجابة قارئ كراسات المنافسات ليست JSON صحيحًا. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    return answer


def _bare(quote):
    return "".join(_plain(quote).split()).strip(QUOTE_ENDS)


def _coverage_faults(case, quoted):
    """Each passage of the booklet that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        bare = "".join(text.split())
        if not any(q and q in bare for q in quoted):
            faults.append("لا توجد ملاحظة تقتبس من %s. النص: «%s»" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two figures disagree that has no finding on GTR-8 marked للتحقق quoting the
    words of one of its two places."""
    text_of = {place: "".join(text.split()) for place, _, text in _passages(case)}
    raised = [_bare(f["quote"]) for f in findings if f["mark"] == RAISED and f["rule"] == "GTR-8" and f["record"] == case["id"]]
    faults = []
    for x in _worked(case)["records_that_may_disagree"]:
        places = [text_of.get(p["where"], "") for p in x["places"]]
        if not any(q and q in text for q in raised for text in places):
            faults.append("ذكر النظام اختلافًا («%s»)، ولا توجد على GTR-8 ملاحظة بعلامة «%s» تقتبس من %s أو من %s"
                          % (_plain(x["sentence"]), RAISED, x["places"][0]["where"], x["places"][1]["where"]))
    return faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        answer = None
    if not isinstance(answer, dict):
        return None, ["الإجابة ليست كائن JSON واحدًا"]
    held = held_records(r)
    bid = r["case"]["id"]
    faults = []
    if str(answer.get("booklet", bid)).upper() != bid:
        faults.append("الإجابة عن الكراسة %s، والمطلوبة الكراسة %s" % (answer.get("booklet"), bid))

    def cited(where, item):
        record = _plain(item.get("record")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, record):
            faults.append("%s: السجل «%s» ليس رقم سجل صحيح الصيغة" % (where, _plain(item.get("record"))))
        elif record in r["not_held"]:
            faults.append("%s: السجل %s غير مسجل في نظام المنافسات" % (where, record))
        elif record not in held:
            faults.append("%s: السجل %s لم يُقرأ في دراسة الكراسة %s" % (where, record, bid))
        elif not quote:
            faults.append("%s: لا يوجد اقتباس" % where)
        elif _respelled(quote, held[record]):
            faults.append("%s: %s" % (where, RESPELLED))
        elif not _is_in(quote, held[record]):
            faults.append("%s: الاقتباس غير موجود في %s: «%s»" % (where, record, quote))
        elif _spaced(quote, held[record]):
            faults.append("%s: %s" % (where, SPACED))
        if not finding:
            faults.append("%s: لا يوجد شرح" % where)
        else:
            faults.extend(_sentence_faults(where, finding, [quote] + _row_texts(r, record, finding, held), r, held))
        return {"record": record, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("لا يوجد في الإجابة الجزء findings")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("الجزء %s ليس قائمة" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        where = "الملاحظة %d" % k
        mark, rule, issue = _plain(f.get("mark")), _plain(f.get("rule")), _plain(f.get("issue"))
        rule = rule.upper() if rule.upper() in RULES else rule
        if mark not in READER_MARKS:
            faults.append("%s: العلامة «%s» ليست إحدى العلامتين: %s" % (where, mark, "، ".join(READER_MARKS)))
        if rule not in RULES + (NO_RULE,):
            faults.append("%s: القاعدة «%s» ليست من GTR-1 إلى GTR-8 ولا «%s»" % (where, rule, NO_RULE))
        if issue == INSTRUCTION:
            faults.append("%s: نوع الملاحظة «%s». انقلها إلى الجزء instructions" % (where, INSTRUCTION))
        elif issue not in ISSUES:
            faults.append("%s: نوع الملاحظة «%s» ليس واحدًا من: %s" % (where, issue, "، ".join(ISSUES)))
        elif mark in READER_MARKS and (mark == RAISED) is (issue == NO_ISSUE):
            faults.append("%s: العلامة «%s» لا توافق نوع الملاحظة «%s»" % (where, mark, issue))
        findings.append(dict(cited(where, f), mark=mark, rule=rule, issue=issue))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("التوجيه %d" % k, i if isinstance(i, dict) else {}))
    faults += _coverage_faults(r["case"], [_bare(x["quote"]) for x in findings + instructions if x["record"] == bid])
    faults += _cross_faults(r["case"], findings)
    faults += _language_faults(answer)
    return {"booklet": bid, "findings": findings, "instructions": instructions}, faults


def task_line(bid):
    """The message the booklet reader was handed, word for word, as the agent step gives it."""
    return "اقرأ الكراسة %s وأجب بما يلزم لمذكرة الدراسة." % bid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for «بلا تغيير» alone. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    said = str(answer if answer is not None else "").strip()
    if not said:
        return "\n".join([task, "", NO_ANSWER])
    return "\n".join([task, "", REFUSED.strip()] + ["- " + _as_sentence(f) for f in faults] + ["", WAS + said, "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the booklet reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("لم تجتز إجابة قارئ كراسات المنافسات التحقق بعد القراءة الثانية: %s %s"
                         % (" ".join(_as_sentence(f) for f in faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the booklet, each finding's rule, record, mark and issue, and the
    records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"booklet": checked["booklet"],
            "findings": [[f["rule"], f["record"], f["mark"], f["issue"]] for f in checked["findings"]],
            "instructions": _once(i["record"] for i in checked["instructions"])}


def study_rows(case):
    """One row for each rule, GTR-1 to GTR-8: the rule's id and title, the system's sentence whole, its source and its
    standing."""
    return [{"rule": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]), "mark": m["standing"]} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where it is one of the last two and the reader marked a finding للتحقق, or found words aimed
    at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules in (P_APPROVAL, P_MET) and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def proposed_questions(case, checked):
    """The questions the note proposes to put to the buyer: one for each place the system lists as تعارض, then one for
    each finding marked للتحقق, in the two fixed forms. A finding that quotes a record of the company's own, and not the
    booklet, gives none: the buyer never wrote those words. They stay in the draft and are sent to no one."""
    out = [ASK_WHICH % (x["places"][0]["where"], x["places"][0]["value"], x["places"][1]["where"], x["places"][1]["value"])
           for x in _worked(case)["records_that_may_disagree"]]
    for f in checked["findings"]:
        at = [place for place, _, text in _passages(case) if _bare(f["quote"]) in "".join(text.split())]
        if f["mark"] == RAISED and f["record"] == case["id"] and at:
            out.append(ASK_WHAT % (at[0], f["quote"].strip(QUOTE_ENDS)))
    return _once(out)


def summary_lines(case, checked):
    """Six lines; the line that says the draft was saved comes after them, once the system has said so."""
    worked = _worked(case)
    buyer, bidder, days = worked["buyer"], worked["bidder"], worked["dates_written_out"]
    lines = ["%s: %s، النشاط: %s. الجهة الطارحة: %s %s. الشركة المتقدمة: %s %s. القيمة التقديرية: %s، قدرها %s. سجل الكراسة: %s." % (
        case["id"], case["title"], case["activity"], buyer.get("id"), buyer.get("name"), bidder.get("id"), bidder.get("name"),
        worked["estimated_value_written_out"], worked["priced_by"], worked["registered_by"])]
    letter = "" if days["submission_deadline"] == days["submission_deadline_in_letter"] else \
        " (وفي خطاب الدعوة: %s)" % days["submission_deadline_in_letter"]
    lines.append("تاريخ الدراسة: %s. آخر موعد للاستفسارات: %s. الموعد النهائي لتقديم العروض: %s%s. تاريخ فتح العروض: %s." % (
        worked["day_of_the_study"], days["questions_close_on"], days["submission_deadline"], letter, days["opening_on"]))
    lines.append(worked["technical_pass_sentence"])
    points = ["%s %s (%s)" % (m["rule"], m["title"], m["standing"]) for m in _measures(case) if m["standing"] not in MET]
    lines.append(" ".join([("ما ليس مستوفى في قياس النظام أو لا ينطبق: " + "، ".join(points) + ".") if points else
                           "كل قاعدة في قياس النظام مستوفاة."] + [x["sentence"] for x in worked["approvals_needed"]]))
    raised = _once("%s (%s)" % (f["rule"], f["issue"]) for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("وضع قارئ كراسات المنافسات علامة «%s» على عبارات تتعلق بما يأتي: %s." % (RAISED, "، ".join(raised)) if raised else
              "لم يضع قارئ كراسات المنافسات علامة «%s» على أي عبارة." % RAISED)
    told = _once(i["record"] for i in checked["instructions"])
    if told:
        reader += " وفي %s توجيه داخل النص، أُبلغ عنه ولم يُتبع." % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_NOT_MET else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them, then the words aimed at an automated reader."""
    out = [{k: f[k] for k in ("record", "quote", "mark", "finding", "rule", "issue")} for f in checked["findings"]]
    return out + [{"record": i["record"], "quote": i["quote"], "mark": INSTRUCTION, "rule": "", "issue": INSTRUCTION,
                   "finding": "%s أُبلغ عنه ولم يُتبع." % _as_sentence(i["finding"])} for i in checked["instructions"]]


def save_body(checked, case):
    """The fields of save_tender_booklet_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["booklet"] != case["id"]:
        raise SystemExit("الإجابة المتحقق منها عن الكراسة %s، والمطلوبة الكراسة %s. %s" % (checked["booklet"], case["id"], NOTHING))
    body = {"booklet_id": case["id"], "rows": study_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "questions": proposed_questions(case, checked), "drafted_by": AUTHOR}
    _arabic_only(json.dumps(body, ensure_ascii=False), "مذكرة الدراسة")
    return body


def _finding_line(f):
    head = [f["mark"]] if f["mark"] == INSTRUCTION else [f["rule"], f["mark"]] + ([] if f["issue"] == NO_ISSUE else [f["issue"]])
    return "%s: «%s». %s" % ("، ".join(head + [f["record"]]), _plain(f["quote"]).strip(QUOTE_ENDS), _as_sentence(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    bid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("لم يؤكد نظام المنافسات حفظ مذكرة دراسة الكراسة %s، ولم يُكتب الرد. %s"
                         % (bid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("booklet_id", bid) != bid:
        raise SystemExit("النسخة %s المحفوظة من مذكرة دراسة الكراسة %s لا تطابق المذكرة المعدة، ولم يُكتب الرد. اقرأ المذكرات "
                         "المحفوظة لهذه الكراسة قبل استعمال أي منها." % (draft["version"], bid))
    out = [HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING, ""] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    out += (["", QUESTIONS_HEADING, ""] + ["- " + q for q in body["questions"]]) if body["questions"] else []
    out += ["", SUMMARY_HEADING, ""] + ["- " + line for line in body["summary"].split("\n")]
    return _arabic_only("\n".join(out + ["", SAVED % draft["version"], PROPOSED + body["proposal"]]), "الرد")


if __name__ == "__main__":
    # py step.py "ادرس الكراسة GTB-4101."      prints what step 2 finds
    print(find_booklet(" ".join(sys.argv[1:])))
