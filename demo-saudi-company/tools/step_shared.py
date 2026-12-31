"""The block every workflow/step.py of the saudi pack begins with, pasted unchanged after the imports.

The checks a reply of a model step goes through are the same in every workflow of the pack: the marks a reader may give,
the sentences the second reading is sent with, how a quote is found in a record, how a date and a count are written,
and the characters an Arabic text does not hold. A builder pastes everything below the imports into step.py, right after
its own imports and before its own constants, and changes none of it; tests/test_workflow_steps.py holds every copy to
this file. To change the block, change it here, paste it again into every step.py and run tools/make_workflow_files.py.

Every function here is used by every workflow of the pack, so each lands in a Code step; counted alone may stay unused
where a workflow writes no count of its own. The service never runs this file.

    _is_in(words, texts)       a quote is in a record when a text of it holds the words, end marks and spaces left out
    _spaced(words, texts)      a quote that is in a record only once its spaces are left out (fault SPACED)
    _respelled(words, texts)   a quote that is in a record only once its diacritics, tatweel and letter forms are put
                               aside (fault RESPELLED)
    _not_arabic(text)          the characters of a text no Arabic text of the company holds
    _language_faults(answer)   one fault sentence for each field of an answer that holds such a character
    _arabic_only(text, what)   stops the run when text the code built holds such a character
    _ar_day(iso)               2026-11-28 as 28 نوفمبر 2026
    counted(n, noun)           1 يوم واحد, 3 أيام, 18 يومًا
    chosen_ids(...)            the ids to read for the answer the rest of the graph uses
"""
import json
import re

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
