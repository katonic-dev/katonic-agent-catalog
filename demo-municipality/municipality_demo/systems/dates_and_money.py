"""The dates and the amounts of money a text gives, in the forms a clerk or a model writes them, for a save that holds
a letter to the system's own figures.

A date: 4 Jan 2027, 4th day of January 2027, January 4, 2027, 4-Jan-27, 2027-01-04, 20270104, 04/01/2027 and 4.1.27 (read
both ways round), a day and a month with no year, and each day of a list before one month (3 and 4 January 2027). An
amount: a figure directly beside a currency's sign, code or name, with or without separators, decimals and brackets.
Marks of emphasis are no part of either. A figure at the end of a line and the figures that begin the next are two.

SCENARIOS.md names each form that is read. No other is, such as a date or an amount in words, a month with no day, the
first day of a range of days, and in a range of amounts the figure that has no currency beside it. Where a form can be
right or wrong, it is taken: a licensing officer reads the draft.

Each is given as it is written, with what it can be read as. A date no calendar holds can be read as nothing."""

from __future__ import annotations

import re
import unicodedata
from datetime import date

SHORT = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_MONTH = "(%s)[a-z]*" % "|".join(SHORT)
# With no year beside it, a month is read by its name only; may and march are also words, so they need their capital
# or an ordinal before them.
_NAMED = (r"((?i:jan(?:uary)?|feb(?:ruary)?|apr(?:il)?|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?"
          r"|dec(?:ember)?)|Mar(?:ch)?|MAR(?:CH)?|May|MAY)\b")
_DAY = r"(\d{1,2})(?: ?(?:st|nd|rd|th)(?: day)?)?"
_OF = r"(?:of )?(?:the month of )?"
# A year after of belongs to the date before it (4 January of 2027). A year after in is read past with that date and is
# no part of it: in 21 December. In 2027 the fee is the same, the date is 21 December.
_YEAR = r"(?:[ ,/-]*|,? (?:of|in)(?: the year)? )(\d{4}|'\d{2})\b"
AFTER_IN = re.compile(r"\bin(?: the year)? $", re.I)
_SPAN = r"(?:%|per ?cent\b|(?:working |calendar |more )?(?:days?|weeks?|months?|years?|hours?|minutes?)\b)"
_STREETS = "street|road|lane|row|yard|close|terrace|avenue|court|place|square|way|drive|walk|wharf|quay|house"
_STREET = rf"(?! (?:{_STREETS})\b)"

DAY_FIRST = re.compile(rf"\b{_DAY}\.?[ /-]*{_OF}{_MONTH}\.?{_YEAR}", re.I)
MONTH_FIRST = re.compile(rf"\b{_MONTH}\.?[ /-]*(?:the )?{_DAY}{_YEAR}", re.I)
YEAR_FIRST = re.compile(rf"(?<![\w-])((?:19|20|21)\d\d)[ ,/-]+{_MONTH}\.?[ /-]+{_DAY}(?!\w)", re.I)
# A year of two figures: joined to the month by the mark that joins the day, or after a space where the words end there.
DAY_FIRST_SHORT_YEAR = re.compile(rf"(?<![\w.-])(\d{{1,2}})([-/.]){_MONTH}\2(\d{{2}})(?!\w|[-/.]\d)", re.I)
MONTH_FIRST_SHORT_YEAR = re.compile(rf"(?<![\w./-]){_MONTH}([-/.])(\d{{1,2}})\2(\d{{2}})(?!\w|[-/.]\d)", re.I)
ENDING_SHORT_YEAR = re.compile(rf"\b{_DAY} (?:of )?{_NAMED} ([2-4]\d)(?=[.;)!?](?!\d)|,(?! ?\d)|$)")
# A space after the first mark and none beside the second are the end of a sentence, or a dash, and a time or a date:
# 2027. 9.30, 2027 - 9-12, 2026. 4.1.27. A third mark spaced as the second and a year make the end of another date:
# 04/01/2027 after 2027/. So does a date with its year last that is read from the second number on, 2026. 4. 1.2027,
# unless its year begins figures with the year first itself: 2027- 01- 03 - 2027-01-04 is two dates.
FIGURES_YEAR_FIRST = re.compile(r"(?<![\w-])(?!\d{4} ?[-/.] \d{1,2}[-/.]\d)(\d{4}) ?([-/.]) ?(\d{1,2})( ?)\2( ?)(\d{1,2})"
                                r"(?!\d|\4\2\5\d{4}(?!\d))")
FIGURES_YEAR_LAST = re.compile(r"(?<![\w./-])(\d{1,2}) ?([-/.]) ?(\d{1,2}) ?\2 ?(\d{4})(?!\d)")
FIGURES_SHORT_YEAR = re.compile(r"(?<![\w./-])(\d{1,2})(?:(/)(\d{1,2})/(\d{2})(?![\d/])|(\.)(\d{1,2})\.(\d{2})(?!\w|[./-]\d)"
                                r"|(-)(\d{1,2})-([2-4]\d)(?!\w|[./-]\d))")
EIGHT_FIGURES = re.compile(r"(?<![\w./,:#+-])((?:19|20|21)\d\d)(\d\d)(\d\d)(?!\w|[./,:-]\d)")
DAY_AND_MONTH = re.compile(rf"(?:\b{_DAY} {_OF}|(?<![\w./-])(\d{{1,2}})[-/]){_NAMED}(?i:{_STREET})")
DAY_OF_MONTH = re.compile(r"\b(\d{1,2}) ?(?:(?:st|nd|rd|th)(?: day)?(?: of)?|of) (?:the month of )?(march|may)\b", re.I)
MONTH_AND_DAY = re.compile(rf"\b{_NAMED}\.? (?:the )?{_DAY}(?!\w|[.,:]\d|[ -]?(?i:{_SPAN}))")
MONTH_JOINED_TO_DAY = re.compile(rf"(?<![\w./-]){_NAMED}(?<![A-Z])[-/]{_DAY}(?!\w|[.,:/-]\d|[ -]?(?i:{_SPAN}))")
_ONE = r"(?:the )?\d{1,2}(?:st|nd|rd|th)?"
_DAYS = rf"(?<![\w.,:/$-])({_ONE}(?:, ?{_ONE}){{0,30}},? ?(?:\band\b|\bor\b|&) ?{_ONE})"
DAYS_BEFORE_A_MONTH = re.compile(rf"(?i:{_DAYS})((?i:[ -](?:of )?{_MONTH}\.?{_YEAR})|(?: of)? {_NAMED}(?i:{_STREET}))")
DAYS_AFTER_A_MONTH = re.compile(rf"\b({_MONTH}\.?) {_DAYS}({_YEAR})".replace(r"(?<![\w.,:/$-])", ""), re.I)
# A number after one of these words is the number of a room, a section or a record and no day of a month.
NUMBERED = re.compile(r"\b(?:desk|counter|window|room|unit|flat|suite|floor|level|block|building|door|gate|bay|box|section"
                      r"|clause|article|paragraph|chapter|part|page|line|step|item|rule|form|table|annex|schedule|number|no)s?"
                      r"\.? ?$", re.I)
# A date whose month and day, or month, stand before a number: December 21 and 4 January, 21 Dec 26 and 4 January.
A_MONTH_BEFORE = re.compile(rf"\b{_NAMED}\.? (?:(?:the )?\d{{1,2}},? )?'?$")
A_CAPITAL = re.compile(r" [A-Z]")
A_REFERENCE = re.compile(r"(?:\b(?:tel|telephone|phone|mobile|fax|call|ring|ref|reference|number|no|nr|id|code|account|receipt"
                         r"|invoice|order|form|licence|permit|(?:call|ring|phone)(?: us)? (?:on|at))(?: is)?[.:#]* ?"
                         r"|\+\d+ )$", re.I)

# The currencies that are read: the code, the signs that are its own and its names. A name several have is read as each.
CURRENCIES = {
    "USD": (("$", "US$"), ("dollar", "US dollar", "cent")),
    "EUR": (("€",), ("euro",)),
    "GBP": (("£", "₤"), ("pound", "pound sterling", "sterling", "pence")),
    "CHF": ((), ("franc",)),
    "JPY": (("¥",), ("yen",)),
    "CNY": (("¥",), ("yuan", "renminbi", "RMB")),
    "INR": (("₹",), ("rupee", "Rs")),
    "AUD": (("A$", "AU$"), ("Australian dollar",)),
    "CAD": (("C$", "CA$"), ("Canadian dollar",)),
    "NZD": (("NZ$",), ("New Zealand dollar",)),
    "SGD": (("S$", "SG$"), ("Singapore dollar",)),
    "HKD": (("HK$",), ("Hong Kong dollar",)),
    "TWD": (("NT$",), ("Taiwan dollar",)),
    "MXN": (("MX$",), ("peso",)),
    "BRL": (("R$",), ("reais", "Brazilian real")),
    "KRW": (("₩",), ("won",)),
    "SEK": ((), ("krona", "kronor", "crown", "kr")),
    "NOK": ((), ("krone", "kroner", "crown", "kr")),
    "DKK": ((), ("krone", "kroner", "crown", "kr")),
    "PLN": ((), ("zloty", "zł")),
    "CZK": ((), ("koruna", "crown", "Kč")),
    "HUF": ((), ("forint",)),
    "RON": ((), ()),
    "RUB": (("₽",), ("ruble", "rouble")),
    "UAH": (("₴",), ("hryvnia",)),
    "TRY": (("₺",), ("lira",)),
    "ILS": (("₪",), ("shekel",)),
    "AED": ((), ("dirham",)),
    "SAR": ((), ("riyal",)),
    "QAR": ((), ("riyal",)),
    "KWD": ((), ("dinar",)),
    "EGP": ((), ("pound",)),
    "PKR": ((), ("rupee", "Rs")),
    "THB": (("฿",), ("baht",)),
    "IDR": ((), ("rupiah",)),
    "MYR": ((), ("ringgit",)),
    "PHP": (("₱",), ("peso",)),
    "VND": (("₫",), ("dong",)),
    "CLP": ((), ("peso",)),
    "COP": ((), ("peso",)),
    "ARS": ((), ("peso",)),
    "ZAR": ((), ("rand",)),
    "NGN": (("₦",), ("naira",)),
    "KES": ((), ("shilling",)),
    "USDT": ((), ()),
    "USDC": ((), ()),
    "BTC": (("₿",), ("bitcoin",)),
}
_WORDS_TOO = ("TRY", "COP", "RON", "RUB")  # also a word or a first name, so read in capitals only
_RECORDS_TOO = ("INR", "PLN")  # INR-5401 and PLN-5201 are records of the authority
_CODES = "|".join([c for c in CURRENCIES if c not in _WORDS_TOO] + [f"(?-i:{c})" for c in _WORDS_TOO])
_SIGN = "[%s]" % re.escape("".join(chr(c) for c in range(0x24, 0x20D0) if unicodedata.category(chr(c)) == "Sc"))
_SIGNS = (r"U\.S\. ?\$|US ?\$|(?<!\w)(?:AU|CA|NZ|HK|SG|NT|MX|A|C|S|R)\$|(?-i:(?<!\w)(?:AU|CA|NZ|HK|SG|NT|MX) \$)|" + _SIGN)
_US = r"(?:US|U\.S\.?|American|United[ -]States)[ -]?"
_OF_A_COUNTRY = (r"(?:(?:British|Egyptian|Swiss|Japanese|Chinese|Indian|Pakistani|Mexican|Philippine|Chilean|Colombian"
                 r"|Argentine|Korean|South[ -]Korean|Swedish|Norwegian|Danish|Czech|Polish|Hungarian|Russian|Ukrainian|Turkish"
                 r"|Israeli|Saudi|Qatari|Kuwaiti|Thai|Indonesian|Malaysian|Vietnamese|South[ -]African|Nigerian|Kenyan)[ -])?")
_DOLLARS = (rf"(?:{_US}|Australian[ -]|Canadian[ -]|New[ -]Zealand[ -]|Singapore[ -]|Hong[ -]Kong[ -]|(?:New[ -])?Taiwan[ -])?"
            rf"dollars?|(?:{_US})?cents?|¢")
# 25 pounds of paper is a weight.
_POUNDS = r"pounds?(?:[ -]sterling)?(?! of (?!(?:which|this|that|the|your|it)\b))|sterling|pence"
_NAMES = (rf"{_DOLLARS}|{_OF_A_COUNTRY}(?:euros?|{_POUNDS}|francs?|yen|yuan|renminbi|RMB|rupees?|Rs\.?|pesos?|kron[aeo]r?|crowns?"
          r"|kr\.?|zlot(?:ys?|ych|e)|zł|korun[ay]?|Kč|forints?|(?:ru|rou)bles?|hryvnias?|liras?|shekels?|dirhams?|riyals?|dinars?"
          r"|baht|rupiah|ringgit|dong|rand|naira|shillings?|bitcoins?)|reais|Brazilian[ -]reals?")
_WON = rf"{_OF_A_COUNTRY}won"  # you won 3 prizes: read after its figure only
_NUMBER = r"(\d{1,3}(?:[ ']\d{3}){1,8}(?!\d|[-/]\d{4})(?:\.\d+)?|\d+(?:,\d+)*(?:\.\d+)?)"
_TIMES = r"(?: ?(hundred|thousand|million|billion)\b|(k|m|bn)\b)?"
# The code that says whose dollars a bare sign means: $260 CAD, $260 (CAD).
_WHOSE = rf"(?: ?[(\[]?\b({_CODES})\b[)\]]?(?!-?\d| ?[:=]? ?[$(]?\d))?"
MONEY_BEFORE = re.compile(rf"(\b(?:{_CODES}|RMB|Rs\.?|kr\.?|zł|Kč)|(?<!\d)(?:{_SIGNS}))([ :=()\[\]$-]{{0,4}})"
                          rf"{_NUMBER}{_TIMES}(?!\w)(?! ?{_SPAN}){_WHOSE}", re.I)
_AFTER = rf"((?:(?<![A-Za-z])(?:{_CODES}|{_NAMES}|{_WON})(?!\w))|{_SIGNS})"
MONEY_AFTER = re.compile(rf"(?:(?<![\w.,-])(?<!\bLIC )|(?<=\d-)){_NUMBER}{_TIMES}(?:[.,]-)?(?: ?=? ?| ?-| ¦ ){_AFTER}"
                         rf"(?:,? (?:and )?(\d{{1,2}}) cents?\b)?{_WHOSE}", re.I)
MONEY_BRACKETED = re.compile(rf"(?:(?<![\w.,-])|(?<=\d-)){_NUMBER}{_TIMES}(?: ¦)? ?[(\[] ?(?:in )?{_AFTER} ?[)\]]", re.I)
BRACKETED_MONEY = re.compile(rf"[(\[] ?(?=[\d][\d.,' ]{{2}}){_NUMBER}{_TIMES} ?[)\]] ?{_AFTER}", re.I)
MONEY_NAMED_BEFORE = re.compile(rf"\b({_NAMES})(?:-|[ :=()\[\]]{{0,4}}){_NUMBER}{_TIMES}(?!\w)(?! ?{_SPAN})", re.I)
_TIMED = r"(?: ?(?:hundred|thousand|million|billion|k|m|bn))?"
A_FIGURE_BEFORE = re.compile(rf"(?:(?<![\w.,-])(?<!\bLIC )\d(?:[\d,.]*\d)?{_TIMED}(?: ?-(?!.)|(?: ¦)?)"
                             rf"|[(\[] ?\d[\d.,' ]{{2,30}}{_TIMED} ?[)\]]) ?([(\[]?) ?$", re.I)
MONEY_BESIDE_BEFORE = re.compile(rf"(?:\b(?:{_CODES}|{_NAMES})|{_SIGNS})[ :=(\[-]*$", re.I)
# A number's currency after it, in a way MONEY_AFTER or MONEY_BRACKETED reads the two as an amount, with no figure behind
# the currency: 21 dollars, 21=USD, 21-USD, 21 (USD). Not 21 (USD only) or 21=(USD), and not 21 (USD) 260. The opening
# bracket touches the currency, as it does where A_DATE_ENDS_A_LINE knows one under a month and its day: not 21 ( USD ).
# The currency's name is taken whole and not given up again, so that the 260 of 21 pounds sterling 260 and of 21 Rs. 260
# is seen behind it.
MONEY_BESIDE_AFTER = re.compile(rf"(?:(?: ?=? ?| ?-)(?>{_AFTER})| ?[(\[](?>{_AFTER}) ?[)\]])(?![ :=()\[\]$-]*\d)", re.I)
A_FIGURE_WITH_ITS_CURRENCY = re.compile(rf"\d[)\]]?[ =(\[.,-]*{_AFTER}[)\] :=(\[.,;-]*$", re.I)
# A currency's mark and the figure after it: the : 260 of Unit 4 USD: 260.
A_FIGURE_AFTER = re.compile(rf"(?=[ )\]]*([:=(\[-]|(?=\d)))[ :=()\[\]$-]{{1,4}}{_NUMBER}{_TIMES}(?!\w|[.,]\d)"
                            rf"(?! ?{_SPAN}| ?{_AFTER})", re.I)
A_YEAR = re.compile(r"(?<![\w.,-])(?:19|20|21)\d\d ?$")
A_NUMBER_BEFORE_ITS_POINT = re.compile(r"\d[.,]$")
# December 22.4 January 2027, 21 December 27.4 January 2027: the number before the point is a day or a year of its own
A_DAY_BEFORE_ITS_POINT = re.compile(rf"\b{_NAMED}\.?[ /-](?:the )?\d{{1,2}}[.,]$")
AN_ORDINAL = re.compile(r" ?(?:st|nd|rd|th)\b", re.I)
# The number a line of a list begins with. It is no part of the amount or the date at the end of the line above.
A_LIST_NUMBER = re.compile(rf"(?:^|\n)[^\S\n]*[(]?\d{{1,2}}[.)][^\S\n]+"
                           rf"(?!{_MONTH}\b(?!\.?[ /-](?:the )?\d{{1,2}}(?!\d)))(?=\S)", re.I)
# What the end of a line parts from the line under it: an amount from a number (260 USD, then 9 Rope Walk), a figure from
# three figures (USD 260, then 120 Rope Walk), the number of a room or a form from anything, a date from a house number,
# a month and its day from a month, and from a currency where they are read as a date and the day is one of a month's
# (January 4, then Euros are not taken). A tab ends a column as a line's end does.
_LINE_END = r"[^\S\t\n\r\v\f\x1c-\x1e\x85\u2028\u2029]*[\t\n\r\v\f\x1c-\x1e\x85\u2028\u2029]\s*"
AN_AMOUNT_ENDS_A_LINE = re.compile(rf"(?<![\w.,/-])(?<!\bLIC )(?!(?:19|20|21)\d\d\b)(\d+(?:,\d+)*(?:\.\d+)?[^\S\n]?[)\]]?"
                                   rf"[^\S\n]?[=(\[-]?{_AFTER}[)\]]?){_LINE_END}(?=\d)", re.I)
A_FIGURE_ENDS_A_LINE = re.compile(rf"(\d){_LINE_END}(?=\d{{3}}(?!\d))")
A_NUMBERED_LINE_END = re.compile(rf"({NUMBERED.pattern[:-1]}\d{{1,4}}){_LINE_END}(?=\S)", re.I)
A_MONTH_ENDS_A_LINE = re.compile(rf"({_NAMED}){_LINE_END}(?=\d\d, [A-Z])")
A_DAY_ENDS_A_LINE = re.compile(rf"({_NAMED}\.?[ /-](?:the )?\d{{1,2}}(?:st|nd|rd|th)?){_LINE_END}(?={_NAMED})")
A_DATE_ENDS_A_LINE = re.compile(rf"((?:\b{_NAMED}\.?\s+(?:the\s+)?|(?<![\w./-]){_NAMED}(?<![A-Z])[-/])(?:0?[1-9]|[12]\d|3[01])"
                                rf"(?:\s*(?:st|nd|rd|th)(?:\s+day)?)?){_LINE_END}(?=(?i:[(\[]?{_AFTER}))")
A_NAMED_AMOUNT_ENDS_A_LINE = re.compile(rf"(\b(?:{_NAMES})(?:-|[ :=]{{0,4}})\d[\d.,]*){_LINE_END}(?=[(\[]?{_AFTER})", re.I)
# While the dates are read, this mark stands where a month and its day end a line and a currency begins the next. No
# text holds it, as it is a hidden character. A month that is read with a day before it leaves the number to the currency.
A_LINE_ENDED = "\u2060"
# 260 on one line and USD (3 copies) on the next, or Unit 4 and USD: 260: either figure may be the amount.
A_CURRENCY_BEGINS_A_LINE = re.compile(rf"(\d){_LINE_END}(?=[(\[]?{_AFTER}[ )\]]*[:=(\[-]?[ (\[$]*\d)", re.I)
A_STREET = re.compile(r" (?:%s)\b" % "|".join(x.title() for x in _STREETS.split("|")))
TIMES = {"hundred": 100, "thousand": 1000, "k": 1000, "million": 10 ** 6, "m": 10 ** 6, "billion": 10 ** 9, "bn": 10 ** 9}


def _one_name(name: str) -> str:
    """A currency's name in one form: no capitals, no points, no spaces."""
    return re.sub(r"[ .-]", "", name.lower())


def _by_name() -> dict[str, set[str]]:
    out = {}
    for code, (signs, names) in CURRENCIES.items():
        for name in (code, *signs, *names):
            out.setdefault(_one_name(name), set()).add(code)
    return out


BY_NAME = _by_name()
_SPELT = {"zlotych": "zloty", "zlote": "zloty", "koruny": "koruna", "korun": "koruna", "kronar": "krona", "kronr": "krona",
          "rubles": "ruble", "roubles": "rouble", "newtaiwandollar": "taiwandollar", "¢": "cent"}


def currencies_of(written: str) -> set[str]:
    """The codes a sign, a code or a name can mean; a sign or a name of no currency held here stands for itself."""
    name = _one_name(written)
    for one in (name, name.rstrip("s")):
        one = _SPELT.get(one, one)
        if one in BY_NAME:
            return BY_NAME[one]
    if "dollar" in name or "cent" in name:  # United States dollars, US cents
        return {"USD"}
    # A name after its country: Swiss francs.
    return next((codes for held, codes in sorted(BY_NAME.items(), key=lambda x: -len(x[0]))
                 if len(held) > 2 and name.rstrip("s").endswith(held)), {written.upper()})


def _without_a_list_number(m) -> str:
    """The start of a line of a list. A number after a currency that has no figure yet stays, as its figure may be there."""
    if not _awaits_a_figure(_before(m)):
        return "\n | "
    return " " if m.string[m.end()].isdigit() else m[0]


def _parted_from_the_next_line(m) -> str:
    """An amount at the end of a line. In Unit 4 USD and in 4 January USD the currency waits for the figure under it."""
    before = _before(m)
    return m[0] if NUMBERED.search(before) or A_MONTH_BEFORE.search(before) else f"{m[1]} | "


def _written(text) -> str:
    """A text with its look-alike characters made plain: wide figures, long dashes, curly quotes, hidden characters,
    marks of emphasis."""
    t = unicodedata.normalize("NFKC", str(text or "")).replace("’", "'").replace("‘", "'").replace("¦", "|")
    t = "".join("-" if unicodedata.category(c) == "Pd" or c == "−" else c for c in t if unicodedata.category(c) != "Cf")
    t = re.sub(r"(?<=[^\W\d_])[*_`~]+(?=\d)|(?<=\d)[*_`~]+(?=[^\W\d_])", " ", t)
    t = re.sub(r"[*_`~]+", "", t)
    t = A_LIST_NUMBER.sub(_without_a_list_number, t)
    t = AN_AMOUNT_ENDS_A_LINE.sub(_parted_from_the_next_line, t)
    for parted in (A_FIGURE_ENDS_A_LINE, A_NAMED_AMOUNT_ENDS_A_LINE, A_NUMBERED_LINE_END, A_MONTH_ENDS_A_LINE,
                   A_DAY_ENDS_A_LINE):
        t = parted.sub(r"\1 | ", t)
    t = A_CURRENCY_BEGINS_A_LINE.sub(r"\1 ¦ ", t)
    return " ".join(A_DATE_ENDS_A_LINE.sub(rf"\1 {A_LINE_ENDED} ", t).split())


def _before(m) -> str:
    """The few words before a match. A line's end that is marked is the space it is read as."""
    return m.string[max(0, m.start() - 80):m.start()].replace(f" {A_LINE_ENDED} ", " ")[-40:]


def _awaits_a_figure(before: str) -> bool:
    """Whether words end in a currency that has no figure yet: Pay USD."""
    return bool(MONEY_BESIDE_BEFORE.search(before) and not A_FIGURE_WITH_ITS_CURRENCY.search(before))


def _iso(year, month, day) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _named_day(day: str, month: str, year: str | None) -> set[str]:
    m = SHORT.index(month.lower()[:3]) + 1
    if year is None:
        return {f"--{m:02d}-{int(day):02d}"} if _iso(2000, m, day) else set()
    iso = _iso(f"20{year.strip(chr(39))}" if len(year) < 4 else year, m, day)
    return {iso} if iso else set()


def _each_day(t: str) -> str:
    """A text in which each day of a list has its own month: 3 and 4 January 2027 as 3 January 2027 and 4 January 2027.
    December 21 and 4 January 2027 is no list, as the 21 has its month."""
    def days(m, listed):
        before = _before(m)
        found = re.findall(r"\d+", listed)
        return found if all(0 < int(x) <= 31 for x in found) and not (
            NUMBERED.search(before) or A_MONTH_BEFORE.search(before) or _awaits_a_figure(before)) else None

    def month_after(m):
        found = days(m, m[1])
        return " and ".join(f"{x} {m[2].strip(' -')}" for x in found) if found else m[0]

    def month_before(m):
        found = days(m, m[3])
        year = f" in {m[5]}" if AFTER_IN.search(m[4][:-len(m[5])]) else f", {m[5]}"
        return " and ".join(f"{m[1]} {x}{year}" for x in found) if found else m[0]
    return DAYS_AFTER_A_MONTH.sub(month_before, DAYS_BEFORE_A_MONTH.sub(month_after, t))


def dates_and_amounts(text) -> tuple[dict, dict]:
    """The dates and the amounts of a text: each as written, with the set of what it can be read as. A date is read as
    2027-01-04, or as --01-04 where no year is given; an amount as its currency and its value."""
    t = _each_day(_written(text))
    dates, amounts = {}, {}

    def take(pattern, read, into, a_day=False):
        """Reads each match and takes what is read out of the text. A day that is read straight after the point of a
        number leaves its figures there, as they are that number's too: USD 260.04 on the line above January 2027. It
        leaves none where it has an ordinal (USD 260.4th January 2027), or where that number is a month's day or the
        year of a date (December 22.4 January 2027), so that the date before the point is read as well."""
        nonlocal t

        def one(m):
            found = read(m)
            if found is None:
                return m.group(0)
            into.setdefault(m.group(0).replace("¦ ", "").strip(" ,"), set()).update(found)
            before = _before(m) if a_day else ""
            if (A_NUMBER_BEFORE_ITS_POINT.search(before) and not A_DAY_BEFORE_ITS_POINT.search(before)
                    and not AN_ORDINAL.match(m.string, m.end(1 if m[1] else 2))):
                return f"{m[1] or m[2]} | "
            return " | "
        t = pattern.sub(one, t)

    def figures(a, b, year):
        return {x for x in (_iso(year, b, a), _iso(year, a, b)) if x}

    def year_of(m):
        """The year of a date. One after in is none: 21 December. In 2027 the fee is the same."""
        return None if AFTER_IN.search(m.string[m.start():m.start(3)]) else m[3]

    def year_first(m):
        last = FIGURES_YEAR_LAST.match(m.string, m.start(3))
        if last and not FIGURES_YEAR_FIRST.match(m.string[last.start(4):last.start(4) + 40]):
            return None
        found = _iso(m[1], m[3], m[6])
        return {found} if found else set() if "1900" <= m[1] < "2200" else None  # 5550-12-34 is a number, not a date

    def short_year(m):
        a, b, year = (m[1], m[3], m[4]) if m[2] else (m[1], m[6], m[7]) if m[5] else (m[1], m[9], m[10])
        a_date = m[2] or (min(int(a), int(b)) in range(1, 13) and max(int(a), int(b)) <= 31)
        return figures(a, b, f"20{year}") if a_date and not NUMBERED.search(_before(m)) else None

    def eight(m):
        found = _iso(m[1], m[2], m[3])
        before = _before(m)
        if (found is None or not "1990" <= m[1] <= "2100" or A_REFERENCE.search(before)
                or _awaits_a_figure(before) or MONEY_BESIDE_AFTER.match(m.string, m.end())):
            return None
        return {found}

    def noughts(m, a_year=False):
        """Whether a day is the noughts that end a number, which are no day: 260.00 on the line above December. Before a
        month with its year they are none only where a currency stands before that number (USD 260.00 on the line above
        December 2026), as Renew by 3.0 January 2027 gives no day a calendar holds. Other figures after a point are a
        day: nothing here asks whether an amount is read, as the dates are read first."""
        if int(m[1] or m[2]) or _before(m)[-1:] not in (".", ","):
            return False
        return not a_year or any(a.start() < m.start() < a.end() for money_before in (MONEY_BEFORE, MONEY_NAMED_BEFORE)
                                 for a in money_before.finditer(m.string, max(0, m.start() - 40), m.end() + 40))

    def day_and_month(m):
        day = m[1] or m[2]
        if noughts(m):
            return None
        numbered = NUMBERED.search(_before(m)) and A_CAPITAL.match(m.string, m.end())  # Desk 3 Mar Vista
        return _named_day(day, m[3], None) if int(day) <= 31 and not numbered else None

    def month_and_day(m):
        """In December 21 dollars is an amount, where one is read: not after the hyphen of Dec-21, and not from 21st."""
        an_amount = (m.end(2) == m.end() and m.string[m.start(2) - 1] != "-"
                     and MONEY_BESIDE_AFTER.match(m.string, m.end()))
        return _named_day(m[2], m[1], None) if int(m[2]) <= 31 and not an_amount else None

    def money(number, times, currency, whose=None, cents=None):
        """The amount of a number beside a currency. A bare sign or name of dollars is the dollars of the code after it."""
        codes = currencies_of(currency)
        if whose and codes == {"USD"} and currency.upper() != "USD":
            codes = currencies_of(whose)
        value = float(re.sub(r"[, ']", "", number)) * (TIMES[times.lower()] if times else 1)
        if "cent" in currency.lower() or currency == "¢" or currency.lower() == "pence":
            value /= 100
        value = round(value + int(cents or 0) / 100, 2)
        return {(code, value) for code in codes}

    def before(m):
        """The currency of 260 USD (3 copies), 260 USD: 3 copies and 260 (USD) belongs to the figure before it."""
        a_record = m[1].upper() in _RECORDS_TOO and m[2] == "-" and re.fullmatch(r"\d{4}", m[3])
        figure = None if A_YEAR.search(_before(m)) else A_FIGURE_BEFORE.search(_before(m))
        taken = figure and (figure[1] and re.match(r" ?[)\]]", m[2]) or re.match(r" ?[(\[:=-]", m[2]))
        return None if a_record or taken else money(m[3], m[4] or m[5], m[1], m[6])

    def or_the_figure_after(m, found):
        """Unit 4 USD: 260 and 260 USD: 3 copies are written alike, so either figure can be the amount. A bracket or a
        hyphen after the currency opens another matter, except after the number of a room or a form or at a line's start."""
        other = A_FIGURE_AFTER.match(m.string, m.end())
        if other and ("¦" in m[0] or NUMBERED.search(_before(m)) or other[1] and other[1] in ":=" and "$" not in other[0]):
            return found | money(other[2], other[3] or other[4], m[4])
        return found

    def after(m):
        if m[4].istitle() and A_STREET.match(m.string, m.end(4)):  # 12 Crown Street
            return None
        if m[4].lower() == "won" and (re.fullmatch(r"(?:19|20|21)\d\d", m[1]) or NUMBERED.search(_before(m))):
            return None  # the shop in 2026 won an award, and so did Unit 4
        return or_the_figure_after(m, money(m[1], m[2] or m[3], m[4], m[6], m[5]))

    def bracketed(m):
        return or_the_figure_after(m, money(m[1], m[2] or m[3], m[4]))

    take(FIGURES_YEAR_FIRST, year_first, dates)
    take(FIGURES_YEAR_LAST, lambda m: figures(m[1], m[3], m[4]), dates)
    take(FIGURES_SHORT_YEAR, short_year, dates)
    take(EIGHT_FIGURES, eight, dates)
    take(DAY_FIRST_SHORT_YEAR, lambda m: _named_day(m[1], m[3], m[4]), dates)
    take(MONTH_FIRST_SHORT_YEAR, lambda m: _named_day(m[3], m[1], m[4]), dates)
    take(DAY_FIRST, lambda m: None if noughts(m, True) else _named_day(m[1], m[2], year_of(m)), dates, True)
    take(MONTH_FIRST, lambda m: _named_day(m[2], m[1], year_of(m)), dates)
    take(YEAR_FIRST, lambda m: _named_day(m[3], m[2], m[1]), dates)
    take(ENDING_SHORT_YEAR, lambda m: _named_day(m[1], m[2], m[3]) if int(m[1]) <= 31 and not noughts(m, True) else None,
         dates, True)
    take(DAY_AND_MONTH, day_and_month, dates, True)
    take(DAY_OF_MONTH, lambda m: _named_day(m[1], m[2], None) if int(m[1]) <= 31 and not noughts(m) else None, dates, True)
    take(MONTH_AND_DAY, month_and_day, dates)
    take(MONTH_JOINED_TO_DAY, month_and_day, dates)
    # In 21 December 4 the month is read with the day before it, and the 4 is a figure of the currency under it.
    t = t.replace(f" {A_LINE_ENDED} ", " ")
    take(MONEY_BEFORE, before, amounts)
    take(MONEY_BRACKETED, bracketed, amounts)
    take(BRACKETED_MONEY, bracketed, amounts)
    take(MONEY_AFTER, after, amounts)
    take(MONEY_NAMED_BEFORE, lambda m: money(m[2], m[3] or m[4], m[1]), amounts)
    return dates, amounts


def readings(found: dict) -> set:
    return {r for one in found.values() for r in one}


def not_held(found: dict, held: set) -> dict:
    """The dates or the amounts found that can be read as none of those held. One with no year is held where the same
    day of the same month is."""
    days = {h[-6:] for h in held if isinstance(h, str)}
    return {written: can_be for written, can_be in found.items()
            if not can_be & held and not any(isinstance(r, str) and r.startswith("--") and r[-6:] in days for r in can_be)}
