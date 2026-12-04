"""Air Cargo Quote Draft, the code steps of the workflow. Plain Python, standard library only.

One forwarder's cargo enquiry, worked out into a draft quote for the cargo sales agent. The operations system's read gives
the enquiry's text in sentences, the stations, the cargo tariff, the surcharges, the dangerous goods list and the flights
of the coming days with the space free on each. A model reads the sentences and copies what the forwarder asks for (the
pieces, the total weight, the size of a piece, the route, the days and any UN number), each with its whole sentence; code
holds that answer to the text letter for letter, works out the chargeable weight, the rate, the surcharges and the total,
measures the space on each flight of the route on the days asked, and writes every row, every line and the reply. No
model writes a word or a figure of the quote.

find_enquiry(message)          the one enquiry id the message names, such as CQE-5301
checked_read(case, asked)      holds the read to the enquiry asked for and to the parts the quote is written from, or stops
question(case)                 what the model reads: the enquiry's id, the forwarder and the sentences
check_answer(case, answer)     holds the model's answer to the enquiry's sentences, or stops
table_rows(case, answer)       one row for each flight of the route on the days asked, in departure order
save_body(case, answer)        the body of save_cargo_quote_draft: the id, rows, proposal, summary, author
render_reply(case, answer, saved)   the reply, in the shape the agent's instructions set

case is what get_cargo_quote_inputs returns, answer what the model step returns and saved what save_cargo_quote_draft
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from fractions import Fraction

PATTERN = r"(?i)\bCQE-\d{4}\b"
AUTHOR = "Air Cargo Quote Draft (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("space", "no space", "cannot tell", "not carried")
DECLINE = "for the cargo sales agent, a consignment the airline cannot carry to decline"
TO_COMPLETE = "for the cargo sales agent, space counts to complete before quoting"
TO_SEND = "for the cargo sales agent, a quote to check and send"
NO_SPACE = "for the cargo sales agent, no flight with space to offer"
READ_KEYS = ("id", "forwarder", "text")
WORKED_KEYS = ("headline", "sentences", "stations", "currency", "volume_divisor", "tariff", "surcharges", "dangerous_goods",
               "flights")
FLIGHT_KEYS = ("id", "flight_number", "origin", "destination", "departs", "carries_passengers", "cargo_capacity_kg", "kg_free")
TEXT_KEYS = ("text", "result", "output", "content", "response")
FIELDS = ("pieces", "total_weight_kg", "piece_size_cm", "from", "to")
UN_NUMBER = r"\bUN\d{4}\b"
QUESTION_LIMIT = 30000
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
SHORT = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DECIDES = "The cargo sales agent decides the quote, and no quote is sent and no space is held on the strength of this draft."
HEADING = "Draft cargo quote. For the cargo sales agent. Not sent to the forwarder and no space held."
COLUMNS = "| # | Flight | What the records show | Source | Mark |"
SAVED = "as a draft cargo quote. No quote was sent, no space was held and no record was changed."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(value):
    """A copied text compared without an end mark: a full stop copied or dropped is not a difference."""
    return _plain(value).rstrip(".;,:!?")


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _day(iso):
    """2026-12-01 as 1 Dec 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), SHORT[int(month) - 1], year)


def _when(iso):
    """2026-12-01T15:00 as 1 Dec 2026 at 15:00."""
    return "%s at %s" % (_day(iso), str(iso)[11:16])


def _money(amount):
    """A Fraction as USD 2,976.00, rounded half up to the cent."""
    cents = (amount * 100 + Fraction(1, 2)) // 1
    return "USD {:,}.{:02d}".format(int(cents // 100), int(cents % 100))


def _kg(n):
    return "{:,} kg".format(int(n))


def find_enquiry(message):
    """The one enquiry id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (enquiry_id: CQE-5301 or enquiry_id CQE-5301), in the form as JSON ({"enquiry_id": "CQE-5301"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no cargo enquiry. Give the enquiry's id, for example CQE-5301. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one cargo enquiry, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_read(case, asked=""):
    """The read, held to the enquiry asked for and to the parts the quote is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one cargo enquiry with what a quote is worked out from. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the quote is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    if not isinstance(worked["sentences"], list) or not worked["sentences"] \
            or not all(isinstance(s, str) and _plain(s) for s in worked["sentences"]):
        faults.append("the enquiry's text holds no sentence")
    if not isinstance(worked["flights"], list):
        faults.append("the flights are not a list")
    else:
        for f in worked["flights"]:
            lacks = [k for k in FLIGHT_KEYS if k not in f] if isinstance(f, dict) else list(FLIGHT_KEYS)
            if lacks:
                faults.append("a flight lacks %s" % ", ".join(lacks))
    if not isinstance(worked["volume_divisor"], int) or worked["volume_divisor"] <= 0:
        faults.append("the volume divisor is not a whole number above nothing")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def question(case):
    """What the model reads: the enquiry's id, the forwarder and the sentences, in order. A text longer than one model
    step reads stops the run."""
    case = checked_read(case)
    out = {"enquiry_id": case["id"], "forwarder": case["forwarder"], "sentences": list(case["added_by_the_system"]["sentences"])}
    text = json.dumps(out, ensure_ascii=False)
    if len(text) > QUESTION_LIMIT:
        raise SystemExit("The text of %s runs to %d characters, more than the %d one model step reads. A person reads the "
                         "enquiry. %s" % (case["id"], len(text), QUESTION_LIMIT, NOTHING))
    return out


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "pieces" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or any(not isinstance(answer.get(k), dict) for k in FIELDS) \
            or not isinstance(answer.get("days"), list) or not isinstance(answer.get("dangerous_goods", []), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the pieces, the total weight, "
                         "the size of a piece, the route, a list of days and a list of dangerous goods. %s" % NOTHING)
    return answer


def _number(sentences, copied):
    """The place (1, 2, ...) of the one sentence the model copied, letter for letter but for an end mark, or 0."""
    found = [n for n, s in enumerate(sentences, start=1) if _bare(s) == _bare(copied)]
    return found[0] if found else 0


def _within(word, sentence):
    """A value the model copied, standing in its sentence as whole words."""
    return bool(word) and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(word), sentence) is not None


def _whole(value):
    """A count or a weight copied as digits, with commas between thousands, as a whole number; otherwise None."""
    value = _plain(value)
    return int(value.replace(",", "")) if re.fullmatch(r"\d{1,3}(,\d{3})*|\d+", value) and int(value.replace(",", "")) > 0 else None


def _date(value):
    """1 Dec 2026, 1 December 2026 or 2026-12-01 as 2026-12-01; otherwise None."""
    value = _plain(value)
    found = re.fullmatch(r"(20\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", value)
    if found:
        return value
    found = re.fullmatch(r"(?i)(0?[1-9]|[12]\d|3[01]) ([a-z]{3})[a-z]*\.? (20\d\d)", value)
    if found and found.group(2).lower() in MONTHS:
        return "%s-%02d-%02d" % (found.group(3), MONTHS.index(found.group(2).lower()) + 1, int(found.group(1)))
    return None


def _station(stations, place):
    """The one station whose name, or the town of whose place, holds every word of the place copied."""
    words = set(re.findall(r"[a-z]+", place.lower())) - {"airport"}
    found = [s for s in stations if words and (words <= set(re.findall(r"[a-z]+", s["name"].lower()))
                                               or words <= set(re.findall(r"[a-z]+", s["place"].split(",")[0].lower())))]
    return found[0] if len(found) == 1 else None


def check_answer(case, answer):
    """The model's answer, held to the enquiry. The enquiry must be the one read. Each value must stand, as whole words,
    in a sentence the model gives, and that sentence must be one of the enquiry's letter for letter. The pieces, the
    total weight and the three sides of a piece must be whole numbers; the route must be two stations the system holds,
    each named by one; each day must be a date; a UN number must be written UN and four digits. A sentence of the
    enquiry that holds a UN number must be given as dangerous goods. Otherwise the run stops and saves nothing. It gives
    what the forwarder asks for, with the places of the sentences it rests on."""
    case = checked_read(case)
    answer = parse_answer(answer)
    worked = case["added_by_the_system"]
    sentences = worked["sentences"]
    faults, used, asked = [], set(), {}
    if answer.get("enquiry_id") != case["id"]:
        faults.append("it is about %s, not %s" % (answer.get("enquiry_id") or "no enquiry", case["id"]))

    def held(name, part, keys):
        n = _number(sentences, part.get("sentence", ""))
        if not n:
            faults.append('the sentence given for %s, "%s", is not one of the enquiry\'s' % (name, _plain(part.get("sentence", ""))))
            return None
        values = [_plain(part.get(k, "")) for k in keys]
        if not all(_within(v, sentences[n - 1]) for v in values):
            faults.append("the %s %s is not written in sentence %d" % (name, " x ".join(v or "(none)" for v in values), n))
            return None
        used.add(n)
        return values

    for name, keys in (("pieces", ("value",)), ("total_weight_kg", ("value",)), ("piece_size_cm", ("length", "width", "height"))):
        values = held(name.replace("_", " "), answer[name], keys)
        if values is not None:
            numbers = [_whole(v) for v in values]
            if None in numbers:
                faults.append("the %s %s is not a whole number" % (name.replace("_", " "), " x ".join(values)))
            else:
                asked[name] = numbers
    for name in ("from", "to"):
        values = held("place " + name, answer[name], ("value",))
        if values is not None:
            station = _station(worked["stations"], values[0])
            if station is None:
                faults.append('the place "%s" is not one station the system holds' % values[0])
            else:
                asked[name] = station
    if "from" in asked and "to" in asked and asked["from"]["id"] == asked["to"]["id"]:
        faults.append("the route starts and ends at %s" % asked["from"]["id"])
    asked["days"] = []
    if not answer["days"]:
        faults.append("it gives no day")
    for part in answer["days"]:
        values = held("day", part if isinstance(part, dict) else {}, ("value",))
        if values is not None:
            when = _date(values[0])
            if when is None:
                faults.append('the day "%s" is not a date' % values[0])
            elif when not in asked["days"]:
                asked["days"].append(when)
    asked["dangerous_goods"] = []
    for part in answer.get("dangerous_goods", []):
        values = held("UN number", part if isinstance(part, dict) else {}, ("un_number",))
        if values is not None:
            if not re.fullmatch(UN_NUMBER, values[0]):
                faults.append('"%s" is not a UN number' % values[0])
            elif values[0] not in asked["dangerous_goods"]:
                asked["dangerous_goods"].append(values[0])
    for n, s in enumerate(sentences, start=1):
        for un in re.findall(UN_NUMBER, s):
            if un not in asked["dangerous_goods"]:
                faults.append("sentence %d names %s, and it is not given as dangerous goods" % (n, un))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    asked["sentences"] = sorted(used)
    return asked


def _lane(case, asked):
    lane = [t for t in case["added_by_the_system"]["tariff"]
            if t["origin"] == asked["from"]["id"] and t["destination"] == asked["to"]["id"]]
    if not lane:
        raise SystemExit("No cargo tariff is held from %s %s to %s %s. A person quotes the enquiry. %s"
                         % (asked["from"]["id"], asked["from"]["name"], asked["to"]["id"], asked["to"]["name"], NOTHING))
    return lane[0]


def _goods(case, asked):
    """Each UN number asked with the list's entry for it, or None where the list does not hold it."""
    held = {g["un_number"]: g for g in case["added_by_the_system"]["dangerous_goods"]}
    return [(un, held.get(un)) for un in asked["dangerous_goods"]]


def worked_out(case, answer):
    """The quote and its rows, all from the read's fields and what the forwarder asks for."""
    case = checked_read(case)
    asked = check_answer(case, answer)
    worked = case["added_by_the_system"]
    lane = _lane(case, asked)
    pieces, actual = asked["pieces"][0], asked["total_weight_kg"][0]
    length, width, height = asked["piece_size_cm"]
    volume = Fraction(length * width * height * pieces, worked["volume_divisor"])
    chargeable = max(Fraction(actual), volume)
    chargeable = int(chargeable) + (1 if chargeable != int(chargeable) else 0)   # up to the next whole kilogram
    band = [b for b in lane["breaks"] if b["from_kg"] <= chargeable][-1]
    rate = Fraction(band["rate_per_kg"])
    freight = max(rate * chargeable, Fraction(lane["minimum_charge"]))
    fuel = Fraction(worked["surcharges"]["fuel_per_kg"]) * chargeable
    security = Fraction(worked["surcharges"]["security_per_kg"]) * chargeable
    goods = _goods(case, asked)
    dg_fee = Fraction(worked["surcharges"]["dangerous_goods_per_consignment"]) if goods else Fraction(0)
    unknown = [un for un, g in goods if g is None]
    barred = []
    for un, g in goods:
        if g is None:
            continue
        if not g["passenger_aircraft"]:
            barred.append("%s %s is for cargo aircraft only" % (un, g["name"]))
        elif g["passenger_aircraft_limit_kg"] is not None and actual > g["passenger_aircraft_limit_kg"]:
            barred.append("%s %s, %s, is over the %s a passenger aircraft may carry"
                          % (un, g["name"], _kg(actual), _kg(g["passenger_aircraft_limit_kg"])))
    route = "%s %s to %s %s" % (asked["from"]["id"], asked["from"]["name"], asked["to"]["id"], asked["to"]["name"])
    flights = [f for f in worked["flights"] if f["origin"] == asked["from"]["id"] and f["destination"] == asked["to"]["id"]
               and f["departs"][:10] in asked["days"]]
    if not flights:
        raise SystemExit("No flight from %s is held on %s. A person answers the forwarder. %s"
                         % (route, _and([_day(x) for x in asked["days"]]), NOTHING))
    rows = []
    for f in flights:
        item = _plain("%s %s, %s" % (f["id"], f["flight_number"], _when(f["departs"])))
        if barred and f["carries_passengers"]:
            mark, said = "not carried", "%s, and %s carries passengers." % ("; ".join(barred), f["id"])
            said = said[0].upper() + said[1:]
        elif unknown:
            mark, said = "cannot tell", ("%s is not on the airline's dangerous goods list, so whether it can be carried "
                                         "cannot be told." % _and(unknown))
        elif f["kg_free"] is None:
            mark, said = "cannot tell", ("A booking on it has no weight recorded, so the space free of its %s cannot be "
                                         "told." % _kg(f["cargo_capacity_kg"]))
        elif f["kg_free"] >= actual:
            edge = ": exactly enough" if f["kg_free"] == actual else ""
            mark, said = "space", "%s free of %s for %s%s." % (_kg(f["kg_free"]), _kg(f["cargo_capacity_kg"]), _kg(actual), edge)
        else:
            mark, said = "no space", "%s free of %s for %s." % (_kg(f["kg_free"]), _kg(f["cargo_capacity_kg"]), _kg(actual))
        rows.append({"item": item, "what_the_records_show": _plain(said), "source": "%s; %s" % (f["id"], lane["id"]),
                     "mark": mark})
    if barred:
        quote = "Not quoted: %s, and every flight of the route on the days asked carries passengers." % "; ".join(barred)
    elif unknown:
        quote = "Not quoted: %s is not on the airline's dangerous goods list." % _and(unknown)
    else:
        parts = ["%d pieces, %s actual, %s by volume (%d x %d x %d cm, divisor %d), %s chargeable"
                 % (pieces, _kg(actual), _kg(volume) if volume.denominator == 1 else "{:,.2f} kg".format(float(volume)),
                    length, width, height,
                    worked["volume_divisor"], _kg(chargeable)),
                 "freight %s at %s a kg = %s%s" % (_kg(chargeable), _money(rate), _money(rate * chargeable),
                                                   "" if freight == rate * chargeable else ", raised to the minimum of %s" % _money(freight)),
                 "fuel %s a kg = %s" % (_money(Fraction(worked["surcharges"]["fuel_per_kg"])), _money(fuel)),
                 "security %s a kg = %s" % (_money(Fraction(worked["surcharges"]["security_per_kg"])), _money(security))]
        for un, g in goods:
            limit = g["passenger_aircraft_limit_kg"]
            if limit is None:
                parts.append("dangerous goods %s %s, allowed on a passenger aircraft" % (un, g["name"]))
            elif actual == limit:
                parts.append("dangerous goods %s %s, %s, exactly the %s a passenger aircraft may carry, which is within"
                             % (un, g["name"], _kg(actual), _kg(limit)))
            else:
                parts.append("dangerous goods %s %s, %s, within the %s a passenger aircraft may carry"
                             % (un, g["name"], _kg(actual), _kg(limit)))
        if goods:
            parts.append("dangerous goods fee %s" % _money(dg_fee))
        quote = "Quote from %s, tariff %s: %s; total %s." % (route, lane["id"], "; ".join(parts),
                                                            _money(freight + fuel + security + dg_fee))
    return {"asked": asked, "rows": rows, "quote": _plain(quote), "barred": barred}


def table_rows(case, answer):
    """One row for each flight of the route on the days asked, in departure order: the flight, the space free on it
    against the weight asked, the flight and the tariff it rests on, and the mark."""
    return worked_out(case, answer)["rows"]


def _proposal(rows):
    marks = [r["mark"] for r in rows]
    if "not carried" in marks:
        return DECLINE
    if "cannot tell" in marks:
        return TO_COMPLETE
    if "space" in marks:
        return TO_SEND
    return NO_SPACE


def summary_lines(case, answer):
    """Four lines; the Saved line comes after them and is written once the system has said the draft was saved. The
    enquiry's sentences are printed whole, as the forwarder wrote them."""
    case = checked_read(case)
    out = worked_out(case, answer)
    worked = case["added_by_the_system"]
    lines = [worked["headline"],
             "The enquiry: " + " ".join('"%s"' % worked["sentences"][n - 1] for n in out["asked"]["sentences"]),
             out["quote"]]
    settle = [r["item"] for r in out["rows"] if r["mark"] == "cannot tell"]
    lines.append(DECIDES + (" To complete: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines if _plain(line)]


def save_body(case, answer):
    """The fields of save_cargo_quote_draft, each given to the Tool step as its own argument."""
    case = checked_read(_loaded(case))
    rows = table_rows(case, answer)
    return {"enquiry_id": case["id"], "rows": rows, "proposal": _proposal(rows),
            "summary": "\n".join(summary_lines(case, answer)), "drafted_by": AUTHOR}


def render_reply(case, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = checked_read(_loaded(case)), _loaded(saved)
    body = save_body(case, answer)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the cargo quote of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved cargo quote of %s, version %s, does not hold the quote that was built. No reply was "
                         "written. Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case, answer) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
                                                       COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json answer.json     prints the body of the save
    # python step.py "Draft a quote for cargo enquiry CQE-5301."   prints the enquiry id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8")),
                                   json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_enquiry(" ".join(sys.argv[1:])))
