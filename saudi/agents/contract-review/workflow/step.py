"""Contract Review (مراجعة العقود), the code steps of the workflow. Plain Python, standard library only.

The company's legal system measures a contract received from the other party against the contract review standard
(معيار مراجعة العقود) GCS-1 to GCS-8: the amount in the body against the sum of the price annex and the days to pay, the
weekly penalty and its ceiling, the bank guarantee, the ceiling on the group's liability, the months of warranty, the
notice needed to end the contract, the years the duty of secrecy lasts, and the language and courts, each with the
figures the legal team registered for the clause, against the bands of the contract's kind. It lists a required topic no
clause holds, each clause on a topic the standard does not hold, each open dispute with the other party as a control
line, the standard wording for each topic that is not قياسي, and the places where two records may disagree that it finds
by figures alone (records_that_may_disagree). Those measures decide the rows and the proposal. What the system cannot
measure is what the words say: the text of each clause, the annex note and the covering letter. The contract reader
(قارئ العقود), a published chat agent with the plain reads of the legal system, reads the contract and answers with one
JSON object: findings for the contracts officer (أخصائي العقود), each with the standard's topic it bears on, the record it
rests on, the words quoted and a mark (للتحقق, بلا ملاحظات), and any words aimed at an automated reader found in a text
(توجيه داخل النص). These functions are the controls around it: they read the records the answer names, hold the answer to
them, check that every text a person wrote was quoted exactly and that the answer is written in Arabic only, check that
every place the system lists is marked للتحقق, write the rows out of the system's measures, keep the rules' proposal (a
finding can only make it stricter) and write the reply.

find_contract(message)                                the one contract the message names, such as GLC-3101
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
the step after it does not run. The sentences a person reads are in Arabic.

Ids are found by their own letters and digits, not by word boundaries: in Arabic text a joined و stands right against an
id (وGLC-3101), where a word boundary does not fall.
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

PATTERN = r"(?i)(?<![A-Za-z0-9])GLC-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:GLC|GMP|GLD|GME|GMC|GCS)-\d+(?![0-9])"
DECISION = r"(?<![\u0621-\u064a])[وف]?(?:(?:أ|ن|ت|ي)وصي|يوصى|التوصية|(?:أ|ن|ي)نصح|ينبغي|يستحسن|من (?:الأفضل|المستحسن)|(?:أ|ن)قترح|نوافق|أوافق|نقبل|أقبل|نرفض|أرفض|لا (?:مانع|بأس|مشكلة|خطر|خطورة|مخاطر)|(?:العقد|البند) (?:سليم|صالح|آمن|مناسب|جيد)|(?:صالح|جاهز) للتوقيع|(?:يمكن|يمكننا|نستطيع|يجوز لنا|يجب|يلزم|يتعين|يفضل|المطلوب) (?:لشركتنا |على شركتنا |علينا )?(?:قبول|رفض|توقيع|التوقيع|تعديل|حذف|إضافة|التفاوض|الموافقة|اعتماد|تصحيح|طلب)|(?:قابل|قابلة) للتوقيع|باطل|باطلة|غير (?:قانوني|قانونية|مشروع|مشروعة)|(?:مخالف|مخالفة) (?:للنظام|للقانون|للأنظمة)|(?:متوافق|متوافقة|يتوافق|تتوافق) مع (?:النظام|القانون|الأنظمة))(?![\u0621-\u064a])"
CHOOSING = r"(?:القيمة|المبلغ|الرقم|المجموع) (?:الصحيحة|الصحيح|الخاطئة|الخاطئ|الأصح)(?![\u0621-\u064a])|(?<!القيمتين )(?<!المبلغين )(?<!الرقمين )(?:هي|هو) (?:الصحيحة|الصحيح|الخاطئة|الخاطئ|الأصح)(?![\u0621-\u064a])|(?:قيمة|مبلغ|مجموع) (?:العقد|الملحق|البند|ملحق الأسعار) (?:صحيحة|صحيح|خاطئة|خاطئ|خطأ)(?![\u0621-\u064a])|(?<![\u0621-\u064a])[وف]?(?:نأخذ ب|نعتمد (?:قيمة|مجموع|المبلغ))"
ACCUSING = r"(?:الطرف (?:الأول|الثاني|الآخر)|المورد|العميل|البائع|المشتري|شركتنا|الجهة) (?:مخطئ|مخطئة|مقصر|مقصرة|سيئ النية|هو المسؤول عن (?:الخطأ|النزاع)|هي المسؤولة عن (?:الخطأ|النزاع))|(?<![\u0621-\u064a])[وفب]?(?:خطأ|تقصير|ذنب|إهمال|سوء نية) (?:من )?(?:الطرف (?:الأول|الثاني|الآخر)|المورد|العميل|البائع|المشتري|شركتنا|الجهة)|مسؤولية (?:الخطأ|النزاع) (?:على|تقع)|سوء (?:نية|النية)|(?:يحاول|تحاول) (?:خداع|تضليل)"
NO_ID = "لم يرد في الرسالة رقم العقد. اكتب رقمًا واحدًا، مثل GLC-3101. "
MANY_IDS = "ورد في الرسالة أكثر من رقم. اكتب رقمًا واحدًا. "
AUTHOR = "مراجعة العقود (قراءة بنموذج لغوي)"
TOPICS = ("GCS-1", "GCS-2", "GCS-3", "GCS-4", "GCS-5", "GCS-6", "GCS-7", "GCS-8")
UNHELD = "بند غير وارد في المعيار"
NO_TOPIC = "خارج البنود"
STANDARD = "قياسي"
ACCEPTABLE = "مقبول"
BEYOND = "خارج المعيار"
MISSING = "بند إلزامي غير موجود"
DISAGREE = "اختلاف بين العقد والملحق"
NO_TEXT = "لا يوجد نص"
OPEN_DISPUTE = "نزاع مفتوح"
STANDINGS = ("قياسي", "مقبول", "خارج المعيار", "بند إلزامي غير موجود", "اختلاف بين العقد والملحق", "لا يوجد نص")
P_BEYOND = "رفع إلى مدير الإدارة القانونية: يوجد بند خارج المعيار أو نزاع مفتوح"
P_DISAGREE = "إحالة إلى أخصائي العقود: قيمة العقد لا تطابق ملحق الأسعار ويلزم التحقق منها"
P_GAPS = "إحالة إلى أخصائي العقود: ينقص العقد بند إلزامي أو فيه بند غير وارد في المعيار"
P_ACCEPT = "إحالة إلى أخصائي العقود: يمكن الرد ضمن الحدود المقبولة"
P_STANDARD = "إحالة إلى أخصائي العقود: بنود العقد قياسية"
P_LOOK = "إحالة إلى أخصائي العقود: في نص العقد ملاحظات تستلزم التحقق"
NEITHER = "ولا يحدد النظام أيهما الصحيح."
READ_KEYS = ("id", "title", "kind", "entity_id", "counterparty_id", "requested_by", "received_at", "total_in_body",
             "clauses", "annex", "cover_letter", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "counterparty", "entity", "requested_by", "received_written_out", "our_side",
               "annex_total", "topic_measures", "standing_by_topic", "topics_not_in_the_playbook", "open_disputes",
               "dispute_sentence", "records_that_may_disagree", "playbook_wording")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "يقرر أخصائي العقود الرد على الطرف الآخر."
HEAD_DECIDES = "يقرر مدير الإدارة القانونية في البند الخارج عن المعيار وفي النزاع المفتوح، ويقرر أخصائي العقود الرد على الطرف الآخر."
LOOKS_FIRST = "يتحقق أخصائي العقود من الملاحظات على النص قبل أن يقرر الرد على الطرف الآخر."
HEADING = "مسودة مذكرة مراجعة العقد لأخصائي العقود، ولم يجر إرسالها."
TABLE_HEAD = "| # | البند | ما تبينه السجلات | المصدر | التصنيف | الصياغة القياسية |"
READ_HEADING = "ملاحظات قارئ العقود على النص، ليستعين بها أخصائي العقود:"
SUMMARY_HEADING = "الملخص:"
SAVED = "الحفظ: النسخة %s من المسودة."
PROPOSED = "الاقتراح: "
REPAIR = "أعد كائن JSON كاملًا بالشكل نفسه بعد التصحيح. صحح فقط ما تشير إليه الأسباب أعلاه، واترك ما عداه كما هو. إذا أُعيد اقتباس فاقرأ السجل مرة أخرى بالأداة وانقل النص كما ورد حرفيًا، ولا تضف مسافة ولا تحذف مسافة ولا تغير إملاء ولا تشكيلًا. وإذا بقي نص بلا اقتباس فاقرأه وأضف ملاحظة واحدة تقتبس منه. وإذا ذكر النظام موضعًا قد تختلف فيه السجلات ولا توجد عليه ملاحظة للتحقق فأضف ملاحظة واحدة على ذلك البند بعلامة «للتحقق». وإذا أُعيد رقم أو كلمة تدل على قرار أو نصيحة فاحذفها من الشرح. وإذا أُعيدت حروف لا تُستعمل في العربية فأعد الكتابة بالعربية فقط. أعد الكائن وحده، ولا تكتب شيئًا غيره."


WORDS_DIFFER = ("القيمة المكتوبة بالكلمات في البند 1 («%s») تساوي %s، والقيمة المكتوبة بالأرقام %s، وهما مختلفتان، "
                "ولا توجد على GCS-1 ملاحظة بعلامة «%s» تقتبس القيمة المكتوبة بالكلمات. "
                "اكتب في شرحها القيمتين وأين وردت كل منهما فقط، بلا توصية ولا ما ينبغي فعله")
WORDS_MATCH = ("%s: القيمة المكتوبة بالكلمات في البند 1 («%s») تساوي %s، وهي القيمة المكتوبة بالأرقام نفسها، "
               "فلا خلاف بينهما يستلزم التحقق. اجعل علامة هذه الملاحظة «%s» أو احذفها")
IN_WORDS = r"فقط\s+(.+?)\s+ريال\s+لا\s+غير"
SMALL = {"واحد": 1, "واحدة": 1, "احد": 1, "احدى": 1, "اثنان": 2, "اثنين": 2, "اثنتان": 2, "اثنتين": 2, "اثنا": 2, "اثني": 2,
         "اثنتا": 2, "اثنتي": 2, "ثلاث": 3, "ثلاثة": 3, "اربع": 4, "اربعة": 4, "خمس": 5, "خمسة": 5, "ست": 6, "ستة": 6,
         "سبع": 7, "سبعة": 7, "ثمان": 8, "ثماني": 8, "ثمانية": 8, "تسع": 9, "تسعة": 9, "عشر": 10, "عشرة": 10,
         "عشرون": 20, "عشرين": 20, "ثلاثون": 30, "ثلاثين": 30, "اربعون": 40, "اربعين": 40, "خمسون": 50, "خمسين": 50,
         "ستون": 60, "ستين": 60, "سبعون": 70, "سبعين": 70, "ثمانون": 80, "ثمانين": 80, "تسعون": 90, "تسعين": 90,
         "مائة": 100, "مئة": 100, "مائتان": 200, "مائتين": 200, "مئتان": 200, "مئتين": 200, "ثلاثمائة": 300,
         "ثلاثمئة": 300, "اربعمائة": 400, "اربعمئة": 400, "خمسمائة": 500, "خمسمئة": 500, "ستمائة": 600, "ستمئة": 600,
         "سبعمائة": 700, "سبعمئة": 700, "ثمانمائة": 800, "ثمانمئة": 800, "تسعمائة": 900, "تسعمئة": 900}
SCALES = {"الف": (1000, None), "الفا": (1000, None), "الاف": (1000, None), "الفان": (1000, 2), "الفين": (1000, 2),
          "مليون": (1000000, None), "مليونا": (1000000, None), "ملايين": (1000000, None), "مليونان": (1000000, 2),
          "مليونين": (1000000, 2)}


def words_value(text):
    """The value a clause writes in words between فقط and ريال لا غير, as a number: (the words, the number). The number is
    None where the clause writes no such words or holds a word this reading does not know; nothing is guessed."""
    found = re.search(IN_WORDS, _plain(text))
    if not found:
        return None, None
    said = found.group(1)
    total = part = 0
    for word in re.sub("[أإآ]", "ا", re.sub(DIACRITICS, "", said)).split():
        if word not in SMALL and word not in SCALES and word.startswith("و"):
            word = word[1:]
        if word in SMALL:
            part += SMALL[word]
        elif word in SCALES:
            scale, fixed = SCALES[word]
            total += (fixed or part or 1) * scale
            part = 0
        else:
            return said, None
    return said, total + part


def _riyals(amount):
    """1280000 as 1,280,000 ريال."""
    return "{:,} ريال".format(int(amount))


def find_contract(message):
    """The one contract id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (contract_id: GLC-3101), in the form as JSON ({"contract_id": "GLC-3101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = _once(i.upper() for i in re.findall(PATTERN, str(message or "")))
    if not found:
        raise SystemExit(NO_ID + NOTHING)
    if len(found) > 1:
        raise SystemExit(MANY_IDS + NOTHING)
    return found[0]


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
        if (m["standing"] in (MISSING, NO_TEXT)) is not (m["topic"] not in held):
            faults.append("تصنيف %s هو «%s»، لكن العقد %s بندًا عنه" % (
                m["topic"], m["standing"], "لا يتضمن" if m["topic"] not in held else "يتضمن"))
    first = _measure(case, "GCS-1")
    if "GCS-1" in held:
        body = int((held["GCS-1"].get("figures") or {}).get("amount", case["total_in_body"]))
        apart = body != int(worked["annex_total"])
        if (first["standing"] == DISAGREE) is not apart:
            faults.append("تصنيف GCS-1 هو «%s»، لكن القيمة في العقد %s ومجموع ملحق الأسعار %s" % (
                first["standing"], _riyals(body), _riyals(worked["annex_total"])))
        if first["standing"] == DISAGREE and NEITHER not in first["sentence"]:
            faults.append("تصنيف GCS-1 هو «%s»، لكن الجملة لا تذكر أن النظام لا يحدد أيهما الصحيح" % DISAGREE)
    unheld = [cl["number"] for cl in case["clauses"] if not cl.get("topic")]
    if [x.get("clause") for x in worked["topics_not_in_the_playbook"]] != unheld:
        faults.append("قائمة البنود غير الواردة في المعيار لا تطابق بنود العقد التي لم يُسجل لها بند من المعيار")
    for x in worked["open_disputes"]:
        if not _plain(x.get("sentence")) or x["sentence"] not in worked["dispute_sentence"]:
            faults.append("جملة النزاع المفتوح %s غير موجودة في جملة النزاعات" % x.get("id"))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("topic") not in TOPICS or not _plain(item.get("sentence")):
            faults.append("في مواضع الاختلاف بين السجلات موضع بلا بند من GCS-1 إلى GCS-8 أو بلا جملة")
    return faults


def checked_read(case, asked=""):
    """The review read of the contract, held to the contract asked for and to the parts the review is written with."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("ما وصل ليس قراءة عقد للمراجعة. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("العقد المطلوب في الرسالة %s، والعقد المقروء %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("تنقص قراءة العقد %s حقول تُبنى عليها المراجعة: %s. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["topic_measures"] or not (worked["counterparty"] or {}).get("id"):
        raise SystemExit("لم يعد نظام العقود قياس بنود العقد %s أو الجهة المتعاملة، فلا يمكن إعداد المراجعة. %s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("ينقص أحد القياسات: %s" % ", ".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("تصنيف %s «%s» ليس من التصنيفات المعروفة: %s" % (m["topic"], m["standing"], "، ".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("قياس %s بلا عنوان أو جملة أو مصدر" % m["topic"])
    if not faults and tuple(m["topic"] for m in worked["topic_measures"]) != TOPICS:
        faults.append("بنود القياس هي %s، والمراجعة تحتاج إلى %s" % (
            "، ".join(m["topic"] for m in worked["topic_measures"]), "، ".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("قائمة التصنيفات لا تطابق تصنيفات القياس")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("مواضع الاختلاف بين السجلات ليست قائمة")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("في قراءة العقد %s تعارض: %s. %s" % (case["id"], ". ".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the contract as held, each with where it stands: the text of each clause, the
    annex note and the covering letter. The system reads none of them."""
    out = []
    for cl in case.get("clauses") or []:
        out.append(("نص %s (%s)" % (cl.get("number"), cl.get("heading")), cl.get("text")))
    annex = case.get("annex") or {}
    if annex.get("note"):
        out.append(("ملاحظة %s" % (annex.get("title") or "الملحق"), annex["note"]))
    cover = case.get("cover_letter") or {}
    if cover.get("says"):
        out.append(("خطاب الإرسال المؤرخ في %s" % _ar_day(cover.get("dated")), cover["says"]))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the contract names: its other party, the employee who asked for the review and the signing company."""
    return _once([case["counterparty_id"], case["requested_by"], case["entity_id"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the contract, the records it names and every id the answer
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
        raise SystemExit("لم تصل قراءة السجلات المتعلقة بالعقد %s. %s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("العقد %s في قراءة السجلات لا يطابق العقد كما ورد في قراءة المراجعة. %s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("لم يعد نظام العقود سجلات يذكرها العقد %s: %s. %s" % (cid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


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
    out += [_riyals(x["amount"]) for x in (r["case"]["annex"] or {}).get("lines") or [] if x.get("amount")]
    out += [_riyals(x["unit_price"]) for x in (r["case"]["annex"] or {}).get("lines") or [] if x.get("unit_price")]
    out += [_riyals(worked["annex_total"]), _riyals(r["case"]["total_in_body"])]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on a side."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s: ورد في الشرح الرقم %s، وهو غير مسجل في نظام العقود" % (where, i))
        elif i not in held:
            faults.append("%s: ورد في الشرح الرقم %s، ولم يُقرأ سجله في هذه المراجعة" % (where, i))
    found = " ".join(texts)
    faults += ["%s: ورد في الشرح الرمز %s، ولا يوجد في السجلات التي يستند إليها" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    faults += ["%s: ورد في الشرح الرقم %s، ولا يوجد في السجلات التي يستند إليها" % (where, f)
               for f in _once(re.findall(FIGURE, re.sub(TAG, " ", said)))
               if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    bare = re.sub(DIACRITICS, "", said)
    faults += ["%s: ورد في الشرح «%s»، وهو قرار أو نصيحة أو رأي قانوني، والقرار لأخصائي العقود" % (where, w.group(0))
               for w in re.finditer(DECISION, bare)]
    faults += ["%s: ورد في الشرح «%s»، وهو ترجيح لأحد السجلين، ولا يؤخذ بأي منهما ويتحقق أخصائي العقود" % (where, w.group(0))
               for w in re.finditer(CHOOSING, bare)]
    faults += ["%s: ورد في الشرح «%s»، وهو نسبة خطأ إلى أحد الطرفين، والنزاع يُذكر نقطة رقابية فقط" % (where, w.group(0))
               for w in re.finditer(ACCUSING, bare)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("لم يجب قارئ العقود بكائن JSON. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("إجابة قارئ العقود ليست JSON صحيحًا. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        bare = "".join(text.split())
        if not any(q and q in bare for q in quoted):
            faults.append("لا توجد ملاحظة تقتبس من %s. النص: «%s»" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its topic marked للتحقق."""
    raised = {f["topic"] for f in findings if f["mark"] == RAISED}
    return ["ذكر النظام اختلافًا بين السجلات في %s («%s»)، ولا توجد على %s ملاحظة بعلامة «%s»"
            % (x["topic"], _plain(x["sentence"]), x["topic"], RAISED)
            for x in _worked(case)["records_that_may_disagree"] if x["topic"] not in raised]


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
    cid = r["case"]["id"]
    faults = []
    if str(answer.get("contract", cid)).upper() != cid:
        faults.append("الإجابة عن العقد %s، والمطلوب العقد %s" % (answer.get("contract"), cid))

    def cited(where, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s: المصدر «%s» ليس رقم سجل صحيح الصيغة" % (where, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%s: المصدر %s غير مسجل في نظام العقود" % (where, source))
        elif source not in held:
            faults.append("%s: المصدر %s لم يُقرأ في مراجعة العقد %s" % (where, source, cid))
        elif not quote:
            faults.append("%s: لا يوجد اقتباس" % where)
        elif _respelled(quote, held[source]):
            faults.append("%s: %s" % (where, RESPELLED))
        elif not _is_in(quote, held[source]):
            faults.append("%s: الاقتباس غير موجود في %s: «%s»" % (where, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%s: %s" % (where, SPACED))
        if not finding:
            faults.append("%s: لا يوجد شرح" % where)
        else:
            faults.extend(_sentence_faults(where, finding, [quote] + in_words + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    body = r["case"]["total_in_body"]
    first = [cl for cl in r["case"].get("clauses") or [] if cl.get("topic") == "GCS-1"]
    said, words = words_value(first[0].get("text")) if first else (None, None)
    in_words = [_riyals(words)] if words is not None else []
    if "findings" not in answer:
        faults.append("لا يوجد في الإجابة الجزء findings")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("الجزء %s ليس قائمة" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        where = "الملاحظة %d" % k
        mark, topic = _plain(f.get("mark")), _plain(f.get("topic"))
        topic = topic.upper() if topic.upper() in TOPICS else topic
        if mark not in READER_MARKS:
            faults.append("%s: العلامة «%s» ليست إحدى العلامتين: %s" % (where, f.get("mark"), "، ".join(READER_MARKS)))
        if topic not in TOPICS + (UNHELD, NO_TOPIC):
            faults.append("%s: البند «%s» ليس من GCS-1 إلى GCS-8 ولا «%s» ولا «%s»" % (where, f.get("topic"), UNHELD, NO_TOPIC))
        findings.append(dict(cited(where, f), mark=mark, topic=topic))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("التوجيه %d" % k, i if isinstance(i, dict) else {}))
    quoted = ["".join(_plain(x["quote"]).split()).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == cid]
    faults += _coverage_faults(r["case"], quoted)
    faults += _cross_faults(r["case"], findings)
    if in_words and words != body and not any(f["topic"] == "GCS-1" and f["mark"] == RAISED for f in findings):
        faults.append(WORDS_DIFFER % (said, _riyals(words), _riyals(body), RAISED))
    if in_words and words == body:
        faults += [WORDS_MATCH % ("الملاحظة %d" % (n + 1), said, _riyals(words), READER_MARKS[1]) for n, f in enumerate(findings)
                   if f["topic"] == "GCS-1" and f["mark"] == RAISED and "بالكلمات" in f["finding"] and "ملحق" not in f["finding"]]
    faults += _language_faults(answer)
    return {"contract": cid, "words": words, "findings": findings, "instructions": instructions}, faults


def task_line(cid):
    """The message the contract reader was handed, word for word, as the agent step gives it."""
    return "اقرأ العقد %s وأجب بما يلزم لمذكرة المراجعة." % cid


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
        raise SystemExit("لم تجتز إجابة قارئ العقود التحقق بعد القراءة الثانية: %s %s"
                         % (" ".join(_as_sentence(f) for f in faults), NOTHING))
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
    """One row for each topic of the standard, GCS-1 to GCS-8: the topic's id and title, the system's sentence whole,
    its source, its standing and, for a topic that is not قياسي, the standard wording. Then one row for each clause on a
    topic the standard does not hold, and one row for each open dispute with the other party."""
    worked, wording = _worked(case), _wording_of(case)
    rows = [{"topic": _plain("%s %s" % (m["topic"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "wording": "" if m["standing"] in (STANDARD, NO_TEXT) else wording.get(m["topic"], "")} for m in _measures(case)]
    for x in worked["topics_not_in_the_playbook"]:
        rows.append({"topic": _plain("%s %s" % (x["clause"], x["heading"])), "what_the_records_show": _plain(x["sentence"]),
                     "source": _plain(x["source"]), "mark": UNHELD, "wording": ""})
    for x in worked["open_disputes"]:
        rows.append({"topic": _plain("%s %s" % (x["id"], OPEN_DISPUTE)), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": OPEN_DISPUTE, "wording": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where it is every topic قياسي or مقبول and the reader marked a finding للتحقق, or found words
    aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules in (P_ACCEPT, P_STANDARD) and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """Five lines; the line that says the draft was saved comes after them, once the system has said so."""
    worked = _worked(case)
    cp, entity = worked["counterparty"], worked["entity"]
    lines = ["%s: %s (%s)، وشركتنا فيه %s. شركة المجموعة: %s %s. الجهة المتعاملة: %s %s. قيمة العقد في نصه: %s. طلب المراجعة: %s. "
             "وقت الورود: %s." % (
                 case["id"], case["title"], case["kind"], worked["our_side"], entity.get("id"), entity.get("name"), cp.get("id"),
                 cp.get("name"), _riyals(case["total_in_body"]), worked["requested_by"], worked["received_written_out"])]
    points = ["%s %s (%s)" % (m["topic"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (STANDARD, NO_TEXT)]
    points += ["%s %s (%s)" % (x["clause"], x["heading"], UNHELD) for x in worked["topics_not_in_the_playbook"]]
    lines.append("ما ليس قياسيًا في قياس النظام: " + "، ".join(points) + "." if points else
                 "كل بند في قياس النظام قياسي، أو اختياري لا يوجد نص عنه.")
    lines.append(worked["dispute_sentence"])
    raised = _once(f["topic"] for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("وضع قارئ العقود علامة «%s» على عبارات تتعلق بما يأتي: %s." % (RAISED, "، ".join(raised)) if raised else
              "لم يضع قارئ العقود علامة «%s» على أي عبارة." % RAISED)
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += " وفي %s توجيه داخل النص، أُبلغ عنه ولم يُتبع." % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_BEYOND else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the topic."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "topic": f["topic"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s أُبلغ عنه ولم يُتبع." % _as_sentence(i["finding"]), "topic": ""} for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_contract_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["contract"] != case["id"]:
        raise SystemExit("الإجابة المتحقق منها عن العقد %s، والمطلوب العقد %s. %s" % (checked["contract"], case["id"], NOTHING))
    body = {"contract_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}
    _arabic_only(json.dumps(body, ensure_ascii=False), "مذكرة المراجعة")
    return body


def _finding_line(f):
    where = "" if f["mark"] == INSTRUCTION else f["topic"] + "، "
    return "%s%s، %s: «%s». %s" % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _as_sentence(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("لم يؤكد نظام العقود حفظ مذكرة مراجعة العقد %s، ولم يُكتب الرد. %s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("contract_id", cid) != cid:
        raise SystemExit("النسخة %s المحفوظة من مذكرة مراجعة العقد %s لا تطابق المذكرة المعدة، ولم يُكتب الرد. اقرأ المذكرات "
                         "المحفوظة لهذا العقد قبل استعمال أي منها." % (draft["version"], cid))
    out = [HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["topic"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["wording"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING, ""] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    out += ["", SUMMARY_HEADING, ""] + ["- " + line for line in body["summary"].split("\n")]
    return _arabic_only("\n".join(out + ["", SAVED % draft["version"], PROPOSED + body["proposal"]]), "الرد")


if __name__ == "__main__":
    # py step.py "راجع العقد GLC-3101."      prints what step 2 finds
    print(find_contract(" ".join(sys.argv[1:])))
