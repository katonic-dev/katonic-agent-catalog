"""What an Arabic text of the company must not hold: the tests of the service read every Arabic string it can return
through these.

    not_arabic(text)          characters of another script: Chinese, Japanese, Korean, Cyrillic, Devanagari, Hebrew, a
                              Persian or Urdu letter, an Arabic-Indic or Persian digit
    typing_faults(text)       a tatweel, or an ASCII comma, semicolon or question mark next to an Arabic letter
    time_words_in(text)       a word that counts time from the day it is read, or names a day of the week
    record_time_words_in(t)   the same, and قبل 3 أيام or منذ 3 أيام: for record text, not for a sentence the system works out
    identifier_faults(text)   a tax number, commercial register number, telephone number, IBAN or e-mail address that is
                              not in the company's simulated form
    unknown_names_in(text, known)  a company-like name (شركة, مؤسسة, مصنع, هيئة, وزارة and the word after it) not in the data
    law_or_hijri_in(text)     a law cited by article or decree, or a Hijri date

The foreign characters are written here as code points, and the same set is in tools/step_shared.py, the block every
step.py of the saudi pack carries; a test holds the two together.
"""
import re

FOREIGN_RANGES = (
    (0x3040, 0x30FF), (0x3400, 0x9FFF), (0xF900, 0xFAFF),   # Japanese kana, Chinese characters
    (0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F),   # Hangul
    (0x0400, 0x04FF), (0x0900, 0x097F), (0x0590, 0x05FF),   # Cyrillic, Devanagari, Hebrew
    (0x0660, 0x0669), (0x06F0, 0x06F9),                     # Arabic-Indic and Persian digits
)
FOREIGN_LETTERS = "\u06a9\u06cc\u06af\u067e\u0686\u0698\u06d2\u06c1\u06be"  # Persian and Urdu letters
LETTER = "\u0621-\u063a\u0641-\u0652\u0670\u0671"  # an Arabic letter or diacritic
ARABIC = re.compile("[\u0621-\u063a\u0641-\u064a]")

# Allowed phrases: a word of the lists below that stands inside one of these is not a fault. Add a phrase here, whole
# and as the text writes it, when a rule or a record needs one.
TIME_PHRASES_ALLOWED = ("الجمعة والسبت", "في أقرب وقت")
# Words after شركة, مؤسسة, مصنع and the like that make no name: مصنع المجموعة is the group's own factory.
NOT_A_NAME = ("المجموعة", "القابضة", "الطرف", "واحدة", "أخرى", "أو", "من", "في", "عن")

# Whole words, so غداء does not count as غدا and تقريبا not as قريبا. اليوم alone is let through: اليوم الأخير and في اليوم
# التالي are ordinary words of a rule.
TIME_WORDS_AR = ("أمس", "الأمس", "غدا", "غدًا", "الغد", "البارحة", "الآن", "حاليا", "حاليًا", "مؤخرا", "مؤخرًا", "قريبا",
                 "قريبًا", "الأسبوع الماضي", "الأسبوع القادم", "الشهر الماضي", "الشهر القادم", "العام الماضي",
                 "العام القادم", "هذا الأسبوع", "هذا الشهر", "هذا العام",
                 "السبت", "الأحد", "الاثنين", "الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة")
# With a prefix joined on: وغدا, بالأمس, ليوم الأحد and للأحد (the article loses its alef after ل).
_WORDS = "|".join(sorted((re.escape(w) for w in TIME_WORDS_AR), key=len, reverse=True))
_AFTER_L = "|".join(re.escape(w[2:]) for w in TIME_WORDS_AR if w.startswith("ال") and " " not in w and w != "الآن")
TIME_AR = re.compile(rf"(?<![{LETTER}])[وف]?(?:[بك]?(?:{_WORDS})|لل(?:{_AFTER_L}))(?![{LETTER}])")
_UNITS = "ثانية|ثوان|دقيقة|دقائق|ساعة|ساعات|يوم|يوما|يومًا|أيام|أسبوع|أسبوعا|أسبوعًا|أسابيع|شهر|شهرا|شهرًا|أشهر|سنة|سنوات|عام|عاما|عامًا|أعوام"
_TWO = "دقيقتين|ساعتين|يومين|أسبوعين|شهرين|سنتين|عامين"
RELATIVE_AR = re.compile(rf"(?<![{LETTER}])[وف]?(?:قبل|منذ)\s+(?:\d+\s+(?:{_UNITS})|{_TWO})(?![{LETTER}])")

TAX_NUMBER = re.compile(r"399900000\d{5}3")
REGISTER_NUMBER = re.compile(r"9999\d{6}")
# A tax number of a case that is meant to have the wrong count of digits still begins as a simulated one.
SIMULATED_START = "399900000"
TELEPHONE = re.compile(r"(?:\+|\b00)\d{6,}|\b05\d[ -]?\d{3}[ -]?\d{4}\b|\b01\d[ -]\d{3}[ -]\d{4}\b|\b9200\d{5}\b")
IBAN = re.compile(r"\bSA\d{2}(?: ?\d{4}){5}\b|\bSA\d{22}\b", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+)")
EMAIL_DOMAIN = re.compile(r"(?:[a-z0-9-]+\.)*example\.(?:sa|com)")

NAMED = re.compile(rf"(?<![{LETTER}])[وفبل]{{0,2}}(شركة|مؤسسة|مصنع|هيئة|وزارة)\s+([{LETTER}]+)")
LAW = re.compile(r"مرسوم ملكي|المرسوم الملكي|قرار مجلس الوزراء|(?:المادة|المواد)\s+(?:\S+\s+){1,4}?من\s+(?:ال)?(?:نظام|قانون)\b")
HIJRI = re.compile(rf"\d\s*هـ|(?<![{LETTER}])(?:هجري|هجرية|رمضان|شوال|شعبان|ذو القعدة|ذو الحجة|ربيع الأول|ربيع الآخر|جمادى)(?![{LETTER}])")


def not_arabic(text: str) -> list:
    """The characters of a text that an Arabic text does not hold, once each, in the order they stand."""
    found = []
    for ch in str(text):
        if (ch in FOREIGN_LETTERS or any(low <= ord(ch) <= high for low, high in FOREIGN_RANGES)) and ch not in found:
            found.append(ch)
    return found


def typing_faults(text: str) -> list:
    """Each tatweel, and each ASCII comma, semicolon or question mark that touches an Arabic letter, with the letters
    round it."""
    return [m.group(0) for m in re.finditer(rf"\S{{0,8}}\u0640\S{{0,8}}|\S{{0,8}}[{LETTER}][,;?]|[,;?][{LETTER}]\S{{0,8}}", str(text))]


def _cleared(text: str) -> str:
    for phrase in TIME_PHRASES_ALLOWED:
        text = text.replace(phrase, " ")
    return text


def time_words_in(text: str) -> list:
    return [m.group(0) for m in TIME_AR.finditer(_cleared(str(text)))]


def record_time_words_in(text: str) -> list:
    return time_words_in(text) + [m.group(0) for m in RELATIVE_AR.finditer(_cleared(str(text)))]


def identifier_faults(text: str) -> list:
    """The identifiers of a text that could be taken for real ones. A run of 13 to 17 digits is read as a tax number: it
    begins 399900000, and with 15 digits it ends in 3. A run of 10 to 12 digits is read as a commercial register
    number: 9999 and six digits, which refuses a mobile number and an identity number too."""
    text = str(text)
    found = []
    for run in re.findall(r"(?<![\d.,])\d{10,}(?![\d.,]*\d)", text):
        if len(run) < 13:
            good = REGISTER_NUMBER.fullmatch(run)
        else:
            good = run.startswith(SIMULATED_START) and (len(run) != 15 or TAX_NUMBER.fullmatch(run))
        if not good:
            found.append(run)
    found += [m.group(0) for m in TELEPHONE.finditer(text)] + [m.group(0) for m in IBAN.finditer(text)]
    found += [m.group(0) for m in EMAIL.finditer(text) if not EMAIL_DOMAIN.fullmatch(m.group(1).rstrip(".").lower())]
    return list(dict.fromkeys(found))


def unknown_names_in(text: str, known) -> list:
    """Each company-like name of a text whose word after شركة, مؤسسة and the like is not that word of a known name."""
    words = {w for name in known for w in str(name).split()[:2]}
    return [m.group(0) for m in NAMED.finditer(str(text)) if m.group(2) not in words and m.group(2) not in NOT_A_NAME]


def law_or_hijri_in(text: str) -> list:
    return [m.group(0) for m in LAW.finditer(str(text))] + [m.group(0) for m in HIJRI.finditer(str(text))]


def strings(value):
    """Every string a value holds, one by one, keys left out."""
    if isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from strings(v)
    elif isinstance(value, str):
        yield value
