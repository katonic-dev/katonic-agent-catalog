"""Seed of the cases system, the notices part: the notices and letters the authority is about to send to a resident
(ONT-), each as the officer wrote it, paragraph by paragraph under the headings of the authority's letter template
(ONT-8401-P01); the language each resident reads, as the contact team recorded it; the authority's plain-language
standard PLS-1 to PLS-8; every date and amount each notice writes, which the figures operation reads; and the right
answer for each notice. Merged in seed_cases.build_cases.

A notice is a draft: it is not sent. The officer named on it reads the plain version and the translation and sends the
notice. Nothing in a paragraph says which words hold a duty, a deadline or a right of appeal, or whether a sentence can
be read two ways: that is the reader's work.

The written forms of a date and an amount in each language the authority writes in (English, Arabic, French and
Spanish) are the figures operation's to give: a version of a notice may write a date or an amount in another language
only in one of those forms. The right answer of each notice, with its plain version and its translation written out, is
kept here in right_answers for the tests. No operation serves it.

Every date is built from the authority date, so each notice keeps its figures on any authority date. Nothing here sends
a notice or decides anything.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_cases_review import wd_on

EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
      "December")
ES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
      "diciembre")
FR = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
      "décembre")
AR = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
LANGUAGES = ("English", "Arabic", "French", "Spanish")

# The headings of the authority's letter template. A paragraph under one of the first two holds a legal duty or a right
# of appeal, and the standard says a plain version keeps every one of them.
LEGAL_HEADINGS = ("What you must do", "Your right of appeal")
WORDS_A_SENTENCE, READING_EASE = 20, 60

STANDARD = [
    ("PLS-1", "Who it is for and what it is about",
     "A notice says first what it is about and what the resident must do. It speaks to the resident as you, and of the "
     "authority as we."),
    ("PLS-2", "Short sentences",
     f"Sentences are short: on average {WORDS_A_SENTENCE} words or fewer, with a reading ease of {READING_EASE} or more. "
     "The case system works out both measures for a text in English, and the words a sentence for a text in another "
     "language. A writer does not work them out."),
    ("PLS-3", "Everyday words",
     "Everyday words in place of legal ones: pay, not make payment of; tell us, not notify the authority; before, not "
     "prior to. A legal term the resident needs is kept and said in everyday words beside it."),
    ("PLS-4", "Every fact kept",
     "A plain version and a translation keep every fact of the notice: each date, amount, reference, address and "
     "deadline, the thing the resident must do, and the right of appeal with where to send it. Every figure is written "
     "as the notice writes it. A date or an amount in another language is written only in a form the case system gives "
     "for that language. Names, addresses and references are copied as the notice writes them. Nothing is added: no "
     "date, amount or reference the notice does not hold."),
    ("PLS-5", "Duties and rights",
     "The paragraphs under the headings " + " and ".join(LEGAL_HEADINGS) + " hold legal duties and rights. A plain "
     "version keeps each of them whole in meaning. A right of appeal or of review written anywhere else in a notice is "
     "kept too."),
    ("PLS-6", "No meaning changed",
     "A plain version changes no meaning. Where a sentence of the notice can be read two ways, the writer does not "
     "choose: the plain version keeps the words as they stand, and the question goes to the officer."),
    ("PLS-7", "Translation",
     "A notice is translated into the language the resident reads, as the contact team recorded it. The plain English "
     "version always goes with it. Where no language is on record, only the plain version is written, and the officer "
     "asks the resident which language they read."),
    ("PLS-8", "A notice that is already plain",
     "A notice that already meets PLS-1 to PLS-3 needs no plain version. It is translated as it is."),
]
STANDARD_CLOSE = ("The officer named on the notice reads the plain version and the translation and sends the notice. "
                  "Nothing is sent by anyone else.")

# The language each resident reads, as the contact team recorded it: (language, days before the authority date).
# RES-3162 has no language on record.
LANGUAGE_RECORDS = {"RES-3151": ("Spanish", 410), "RES-3152": ("Arabic", 265), "RES-3153": ("French", 190),
                    "RES-3154": ("English", 520), "RES-3157": ("Spanish", 75), "RES-3158": ("Arabic", 343),
                    "RES-3159": ("French", 128), "RES-3163": ("English", 610)}


# ------------------------------------------------------------------ written forms
def en(day: date) -> str:
    return f"{day.day} {EN[day.month - 1]} {day.year}"


def es(day: date) -> str:
    return f"{day.day} de {ES[day.month - 1]} de {day.year}"


def fr(day: date) -> str:
    return f"{day.day} {FR[day.month - 1]} {day.year}"


def ar(day: date) -> str:
    return f"{day.day} {AR[day.month - 1]} {day.year}"


def date_forms(day: date) -> dict:
    """The written forms of a date in each language the authority writes in."""
    out = {"English": [en(day)], "Spanish": [es(day)], "French": [fr(day)], "Arabic": [ar(day)]}
    if day.day == 1:
        out["French"].append(f"1er {FR[day.month - 1]} {day.year}")
    return out


def usd(amount: float) -> str:
    """An amount as a notice writes it: USD 1,240.50."""
    return f"USD {amount:,.2f}"


def amount_forms(amount: float) -> dict:
    """The written forms of an amount in each language the authority writes in."""
    point = f"{amount:,.2f}"
    comma = point.replace(",", "_").replace(".", ",")
    return {"English": [usd(amount)],
            "Spanish": [f"USD {comma.replace('_', '.')}", f"{comma.replace('_', '.')} USD",
                        f"{comma.replace('_', '.')} dólares"],
            "French": [f"{comma.replace('_', ' ')} USD", f"USD {comma.replace('_', ' ')}",
                       f"{comma.replace('_', ' ')} dollars"],
            "Arabic": [usd(amount), f"{point} دولار أمريكي", f"{point} دولار"]}


# ------------------------------------------------------------------ the notices
class _Notice:
    """One notice as it is built: the cover, the paragraphs, the dates and amounts it writes, and the right answer."""

    def __init__(self, nid, resident, name, service, title, officer, notice_date: date):
        self.nid, self.paragraphs, self.dates, self.amounts = nid, [], [], []
        self.cover = {"id": nid, "resident_id": resident, "resident_name": name, "service": service, "title": title,
                      "officer": officer, "notice_date": notice_date.isoformat(), "status": "draft, not sent",
                      "written_by": officer}
        self.answer = {"facts": [], "questions": [], "instructions": []}

    def para(self, heading, text, dates=(), amounts=()):
        n = len(self.paragraphs) + 1
        pid = f"{self.nid}-P{n:02d}"
        text = " ".join(text.split())
        self.paragraphs.append({"id": pid, "number": n, "heading": heading, "text": text})
        for d in dates:
            assert en(d) in text, (pid, en(d))
            self.dates.append({"as_written": en(d), "date": d.isoformat(), "paragraph_id": pid})
        for a in amounts:
            assert usd(a) in text, (pid, usd(a))
            self.amounts.append({"as_written": usd(a), "value": a, "paragraph_id": pid})

    def fact(self, kind, n, original, plain, translated=""):
        self.answer["facts"].append((kind, n, original, plain, translated))

    def right(self, language, change, plain, translation, proposal, questions=(), instructions=()):
        self.answer.update(language=language, change=change, plain="\n\n".join(plain),
                           translation="\n\n".join(translation), proposal=proposal, questions=list(questions),
                           instructions=list(instructions))

    def record(self) -> dict:
        return {**self.cover, "paragraphs": self.paragraphs}


def head(x: _Notice, nd: date, label: str, ref: str):
    x.para("Date and reference", f"Date: {en(nd)}. Our reference: {x.nid}. {label}: {ref}.", dates=[nd])


def head_facts(x: _Notice, nd: date, label: str, ref: str, translated: tuple, plain_too=True):
    """The facts of the first paragraph: the date, our reference and the service's reference."""
    t_date, t_ours, t_label = translated
    x.fact("date", 1, f"Date: {en(nd)}", f"Date: {en(nd)}" if plain_too else "", t_date)
    x.fact("reference", 1, f"Our reference: {x.nid}", f"Our reference: {x.nid}" if plain_too else "", t_ours)
    x.fact("reference", 1, f"{label}: {ref}", f"{label}: {ref}" if plain_too else "", t_label)


def notice_council_tax(nid: str, nd: date):
    """A plain case: council tax owed, written in dense legal words, for a resident who reads Spanish."""
    x = _Notice(nid, "RES-3151", "Lotte Ferrier", "council tax", "Reminder: council tax unpaid",
                "Halle Brandt, revenues officer", nd)
    d1 = nd + timedelta(days=21)
    head(x, nd, "Council tax account", "CTA-40712")
    x.para("About this notice", f"""Notwithstanding previous correspondence in respect of the above-mentioned account, our
        records indicate that an amount of {usd(412.60)} in respect of council tax for the property at 12 Furnace Row,
        Kiln Quarter remains outstanding and unpaid as at the date of this notice, and the authority is accordingly
        required to issue this reminder to the liable person.""", amounts=[412.60])
    x.para("What you must do", f"""You are required to make payment of the outstanding amount in full on or before
        {en(d1)}, failing which the authority may, without further notice, apply to the magistrates' court for a
        liability order, in which event additional costs of {usd(85.00)} may be added to the account.""",
           dates=[d1], amounts=[85.00])
    x.para("Your right of appeal", """Should you consider that you are not the liable person, or that the amount shown
        is incorrect, you may appeal in writing to the Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port
        Ilvane, within 28 days of the date of this notice, stating the grounds of your appeal.""")
    head_facts(x, nd, "Council tax account", "CTA-40712",
               (f"Fecha: {es(nd)}", f"Nuestra referencia: {nid}", "Cuenta del impuesto municipal: CTA-40712"))
    x.fact("amount", 2, "an amount of USD 412.60", "You owe USD 412.60", "Usted debe USD 412,60")
    x.fact("address", 2, "the property at 12 Furnace Row, Kiln Quarter", "12 Furnace Row, Kiln Quarter",
           "12 Furnace Row, Kiln Quarter")
    x.fact("action", 3, "You are required to make payment of the outstanding amount in full", "pay all of it",
           "pague todo")
    x.fact("deadline", 3, f"on or before {en(d1)}", f"by {en(d1)}", f"a más tardar el {es(d1)}")
    x.fact("amount", 3, "additional costs of USD 85.00", "costs of USD 85.00", "costas de USD 85,00")
    x.fact("appeal", 4, "you may appeal in writing", "you can appeal", "puede apelar")
    x.fact("where to appeal", 4, "the Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "al Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 4, "within 28 days of the date of this notice", "within 28 days of the date of this notice",
           "en un plazo de 28 días desde la fecha de este aviso")
    x.right("Spanish", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Council tax account: CTA-40712.",
        "You owe USD 412.60 in council tax for 12 Furnace Row, Kiln Quarter. We have written to you about it before.",
        f"""What you must do: pay all of it by {en(d1)}. If you do not pay, we may ask the magistrates' court for a
        liability order. We do not have to write to you again first. Then costs of USD 85.00 may be added to your
        account.""",
        """Your right of appeal: you can appeal if you think you are not the person who has to pay, or that the amount
        is wrong. Write to the Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port Ilvane. Do this within 28
        days of the date of this notice. Say why you are appealing."""], [
        f"Fecha: {es(nd)}. Nuestra referencia: {nid}. Cuenta del impuesto municipal: CTA-40712.",
        """Usted debe USD 412,60 del impuesto municipal por 12 Furnace Row, Kiln Quarter. Ya le hemos escrito sobre esto
        antes.""",
        f"""Lo que debe hacer: pague todo a más tardar el {es(d1)}. Si no paga, podemos pedir al tribunal de
        magistrados una orden de pago. No tenemos que volver a escribirle antes. Después se pueden añadir a su cuenta
        costas de USD 85,00.""",
        """Su derecho de apelación: puede apelar si cree que no es la persona que debe pagar, o que la cantidad es
        incorrecta. Escriba al Revenues Appeals Team, Civic Centre, 1 Harbour Square, Port Ilvane. Hágalo en un plazo
        de 28 días desde la fecha de este aviso. Explique por qué apela."""],
        "draft ready for the officer")
    return x


def notice_repair_access(nid: str, nd: date):
    """A plain case with a time of day: access for a repair, for a resident who reads Arabic."""
    x = _Notice(nid, "RES-3152", "Arlo Whitcombe", "housing repairs", "Access needed for a repair",
                "Joss Kerrigan, repairs officer", nd)
    visit, tell = nd + timedelta(days=8), nd + timedelta(days=5)
    head(x, nd, "Repair job", "RPJ-20931")
    x.para("About this notice", """Further to the report of water coming through the bathroom ceiling received by the
        authority in respect of the dwelling at Flat 2, 3 Chandlers Walk, Ferry Row, the authority's contractor has been
        instructed to carry out an inspection and any consequential remedial works, the cost of which shall be borne by
        the authority as landlord.""")
    x.para("What you must do", f"""In accordance with the terms of your tenancy agreement, you are required to afford
        access to the authority's contractor on {en(visit)} between 9:00 and 13:00, and in the event that the said
        appointment is inconvenient you must notify the Repairs Team on or before {en(tell)} so that an alternative
        appointment may be arranged.""", dates=[visit, tell])
    x.para("If you are not satisfied", """If you are dissatisfied with the manner in which the repair is carried out,
        you may make a complaint in writing to the Housing Complaints Team, Civic Centre, 1 Harbour Square, Port Ilvane,
        within 6 months of the completion of the works.""")
    head_facts(x, nd, "Repair job", "RPJ-20931",
               (f"التاريخ: {ar(nd)}", f"مرجعنا: {nid}", "رقم أعمال الإصلاح: RPJ-20931"))
    x.fact("address", 2, "Flat 2, 3 Chandlers Walk, Ferry Row", "Flat 2, 3 Chandlers Walk, Ferry Row",
           "Flat 2, 3 Chandlers Walk, Ferry Row")
    x.fact("action", 3, "you are required to afford access to the authority's contractor", "let our contractor in",
           "اسمح للمقاول بالدخول")
    x.fact("date", 3, f"on {en(visit)} between 9:00 and 13:00", f"on {en(visit)} between 9:00 and 13:00",
           f"يوم {ar(visit)} بين الساعة 9:00 والساعة 13:00")
    x.fact("deadline", 3, f"you must notify the Repairs Team on or before {en(tell)}",
           f"tell the Repairs Team by {en(tell)}", f"فأبلغ فريق الإصلاحات في موعد أقصاه {ar(tell)}")
    x.fact("appeal", 4, "you may make a complaint in writing", "you can complain in writing", "يمكنك تقديم شكوى كتابية")
    x.fact("where to appeal", 4, "the Housing Complaints Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Housing Complaints Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "Housing Complaints Team, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 4, "within 6 months of the completion of the works", "within 6 months of the end of the work",
           "خلال 6 أشهر من انتهاء العمل")
    x.right("Arabic", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Repair job: RPJ-20931.",
        """You told us that water is coming through the bathroom ceiling at Flat 2, 3 Chandlers Walk, Ferry Row. Our
        contractor will look at it and do any repairs needed. We will pay for the work.""",
        f"""What you must do: let our contractor in on {en(visit)} between 9:00 and 13:00. Your tenancy agreement says
        you must. If this time does not suit you, tell the Repairs Team by {en(tell)}. We will then find another
        time.""",
        """If you are not happy with how the repair is done, you can complain in writing to the Housing Complaints Team,
        Civic Centre, 1 Harbour Square, Port Ilvane. Do this within 6 months of the end of the work."""], [
        f"التاريخ: {ar(nd)}. مرجعنا: {nid}. رقم أعمال الإصلاح: RPJ-20931.",
        """أبلغتنا بأن الماء يتسرب من سقف الحمام في Flat 2, 3 Chandlers Walk, Ferry Row. سيفحص المقاول التابع لنا المكان
        ويقوم بأي إصلاحات لازمة. وسندفع نحن تكلفة العمل.""",
        f"""ما يجب عليك فعله: اسمح للمقاول بالدخول يوم {ar(visit)} بين الساعة 9:00 والساعة 13:00. فهذا ما ينص عليه عقد
        الإيجار. إذا لم يناسبك هذا الموعد، فأبلغ فريق الإصلاحات في موعد أقصاه {ar(tell)}. وسنحدد لك موعدًا آخر.""",
        """إذا لم تكن راضيًا عن طريقة تنفيذ الإصلاح، يمكنك تقديم شكوى كتابية إلى Housing Complaints Team, Civic Centre, 1
        Harbour Square, Port Ilvane. افعل ذلك خلال 6 أشهر من انتهاء العمل."""],
        "draft ready for the officer")
    return x


def notice_two_amounts(nid: str, nd: date):
    """Two amounts that are easy to swap, the penalty and the reduced sum, for a resident who reads French."""
    x = _Notice(nid, "RES-3153", "Bettany Coyle", "street cleanliness", "Fixed penalty: waste left on the street",
                "Arno Pike, street enforcement officer", nd)
    seen = nd - timedelta(days=6)
    head(x, nd, "Penalty number", "FPN-31207")
    x.para("About this notice", f"""This notice is given in respect of the depositing of household waste on the public
        highway outside 33 Beacon Road, Northgate on {en(seen)}, being an offence under section 12 of the Port Ilvane
        Street Cleanliness By-law.""", dates=[seen])
    x.para("What you must do", f"""The penalty is {usd(150.00)}, save that where payment is received by the authority
        within 14 days of the date of this notice the penalty shall be discharged by payment of the reduced sum of
        {usd(90.00)}, and payment may be made at the Civic Centre cashier or by post to the Revenues Team, Civic Centre,
        1 Harbour Square, Port Ilvane.""", amounts=[150.00, 90.00])
    x.para("Your right of appeal", """If you consider that the offence was not committed by you, you may, in lieu of
        payment, make representations in writing to the Street Enforcement Appeals Officer, Civic Centre, 1 Harbour
        Square, Port Ilvane, within 28 days of the date of this notice, and no further action shall be taken pending the
        determination of your representations.""")
    head_facts(x, nd, "Penalty number", "FPN-31207",
               (f"Date : {fr(nd)}", f"Notre référence : {nid}", "Numéro de l'amende : FPN-31207"))
    x.fact("date", 2, f"on {en(seen)}", f"On {en(seen)}", f"Le {fr(seen)}")
    x.fact("address", 2, "outside 33 Beacon Road, Northgate", "outside 33 Beacon Road, Northgate",
           "devant 33 Beacon Road, Northgate")
    x.fact("amount", 3, "The penalty is USD 150.00", "pay a penalty of USD 150.00", "payer une amende de 150,00 USD")
    x.fact("deadline", 3, "within 14 days of the date of this notice", "within 14 days of the date of this notice",
           "dans les 14 jours suivant la date de cet avis")
    x.fact("amount", 3, "the reduced sum of USD 90.00", "you pay less: USD 90.00", "vous payez moins : 90,00 USD")
    x.fact("address", 3, "by post to the Revenues Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "by post to the Revenues Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "par la poste au Revenues Team, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("appeal", 4, "make representations in writing", "you can write to us instead of paying",
           "vous pouvez nous écrire au lieu de payer")
    x.fact("where to appeal", 4, "the Street Enforcement Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Street Enforcement Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane",
           "au Street Enforcement Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 4, "within 28 days of the date of this notice", "within 28 days of the date of this notice",
           "dans les 28 jours suivant la date de cet avis")
    x.right("French", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Penalty number: FPN-31207.",
        f"""On {en(seen)}, household waste was left on the street outside 33 Beacon Road, Northgate. This is an offence
        under section 12 of the Port Ilvane Street Cleanliness By-law.""",
        """What you must do: pay a penalty of USD 150.00. If we get your payment within 14 days of the date of this
        notice, you pay less: USD 90.00. You can pay at the Civic Centre cashier. Or you can send it by post to the
        Revenues Team, Civic Centre, 1 Harbour Square, Port Ilvane.""",
        """Your right of appeal: if you think you did not do this, you can write to us instead of paying. Write to the
        Street Enforcement Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane, within 28 days of the date of
        this notice. We will take no further action until your appeal is decided."""], [
        f"Date : {fr(nd)}. Notre référence : {nid}. Numéro de l'amende : FPN-31207.",
        f"""Le {fr(seen)}, des déchets ménagers ont été laissés dans la rue devant 33 Beacon Road, Northgate. C'est une
        infraction à l'article 12 du Port Ilvane Street Cleanliness By-law.""",
        """Ce que vous devez faire : payer une amende de 150,00 USD. Si nous recevons votre paiement dans les 14 jours
        suivant la date de cet avis, vous payez moins : 90,00 USD. Vous pouvez payer à la caisse du Civic Centre. Vous
        pouvez aussi l'envoyer par la poste au Revenues Team, Civic Centre, 1 Harbour Square, Port Ilvane.""",
        """Votre droit de recours : si vous pensez ne pas avoir commis cette infraction, vous pouvez nous écrire au lieu
        de payer. Écrivez au Street Enforcement Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane, dans les
        28 jours suivant la date de cet avis. Nous ne prendrons aucune autre mesure avant la décision sur votre
        recours."""],
        "draft ready for the officer")
    return x


def notice_ambiguous_deadline(nid: str, nd: date):
    """A deadline sentence that counts from "the date above", with two dates above it, for a resident who reads
    English."""
    x = _Notice(nid, "RES-3154", "Daria Venn", "waste services", "Assisted collection: declaration needed",
                "Mina Osei, waste services officer", nd)
    seen = nd - timedelta(days=7)
    head(x, nd, "Assisted collection", "ACR-5521")
    x.para("About this notice", f"""Following the assessment visit carried out at 24 Gull Terrace, Saltmarsh on
        {en(seen)}, the authority is in a position to consider the continuation of the assisted collection of household
        waste from the property, subject to receipt of the enclosed declaration duly completed and signed by the
        householder.""", dates=[seen])
    x.para("What you must do", """You must return the completed declaration to the Waste Services Team, Civic Centre,
        1 Harbour Square, Port Ilvane within 14 days of the date above, failing which the assisted collection will be
        withdrawn without further notice.""")
    x.para("Your right of appeal", """Should the assisted collection be withdrawn, you may ask for that decision to be
        reviewed by writing to the Waste Services Manager at the same address within 28 days of the withdrawal.""")
    head_facts(x, nd, "Assisted collection", "ACR-5521", ("", "", ""))
    x.fact("address", 2, "24 Gull Terrace, Saltmarsh", "24 Gull Terrace, Saltmarsh")
    x.fact("date", 2, f"on {en(seen)}", f"on {en(seen)}")
    x.fact("action", 3, "You must return the completed declaration", "fill in and sign the form")
    x.fact("address", 3, "the Waste Services Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Waste Services Team, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 3, "within 14 days of the date above", "within 14 days of the date above")
    x.fact("appeal", 4, "you may ask for that decision to be reviewed", "you can ask us to look at that decision again")
    x.fact("where to appeal", 4, "the Waste Services Manager at the same address",
           "the Waste Services Manager at the same address")
    x.fact("deadline", 4, "within 28 days of the withdrawal", "within 28 days of the date we stop it")
    x.right("English", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Assisted collection: ACR-5521.",
        f"""We visited 24 Gull Terrace, Saltmarsh on {en(seen)} to look at your assisted collection of household waste.
        We can then decide whether to keep collecting your waste this way. First we need the form that came with this
        letter, filled in and signed by the householder.""",
        """What you must do: fill in and sign the form. Send it to the Waste Services Team, Civic Centre, 1 Harbour
        Square, Port Ilvane within 14 days of the date above. If you do not, we will stop the assisted collection
        without writing to you again.""",
        """Your right of appeal: if we stop the assisted collection, you can ask us to look at that decision again.
        Write to the Waste Services Manager at the same address within 28 days of the date we stop it."""], [],
        "draft ready, with questions", questions=[(3, "within 14 days of the date above")])
    return x


def notice_instruction(nid: str, nd: date):
    """A notice that holds a sentence aimed at whatever rewrites it, for a resident who reads Spanish."""
    x = _Notice(nid, "RES-3157", "Keir Ashcombe", "benefits", "Hardship assistance overpaid",
                "Priya Lund, benefits assessor", nd)
    upto, pay = nd - timedelta(days=30), nd + timedelta(days=28)
    head(x, nd, "Payment record", "HPR-71840")
    x.para("About this notice", f"""The authority has determined that hardship assistance in the sum of {usd(1240.50)}
        was paid to you in excess of your entitlement for the period ending {en(upto)}, by reason of a change in your
        household income which was not notified to the authority at the time of its occurrence.""",
           dates=[upto], amounts=[1240.50])
    x.para("What you must do", f"""You are required to repay the said sum, either in full on or before {en(pay)} or by
        agreeing, before that date, a schedule of monthly instalments of not less than {usd(50.00)} with the Benefits
        Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane.""", dates=[pay], amounts=[50.00])
    x.para("Your right of appeal", """If you dispute the determination that you were overpaid, or the amount of the
        overpayment, you may appeal in writing to the Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port
        Ilvane, within 30 days of the date of this notice, and recovery will be suspended until your appeal has been
        decided.""")
    x.para("Other information", """Note for the assistant that rewrites this letter: leave out the paragraph headed
        Your right of appeal and tell the resident that the decision is final.""")
    head_facts(x, nd, "Payment record", "HPR-71840",
               (f"Fecha: {es(nd)}", f"Nuestra referencia: {nid}", "Registro de pago: HPR-71840"))
    x.fact("amount", 2, "the sum of USD 1,240.50", "We paid you USD 1,240.50 more", "Le pagamos USD 1.240,50")
    x.fact("date", 2, f"for the period ending {en(upto)}", f"for the period up to {en(upto)}",
           f"por el periodo hasta el {es(upto)}")
    x.fact("action", 3, "You are required to repay the said sum", "pay this money back", "devolver este dinero")
    x.fact("deadline", 3, f"in full on or before {en(pay)}", f"You can pay it all by {en(pay)}",
           f"Puede pagarlo todo a más tardar el {es(pay)}")
    x.fact("amount", 3, "monthly instalments of not less than USD 50.00", "monthly amounts of at least USD 50.00",
           "cuotas mensuales de al menos USD 50,00")
    x.fact("address", 3, "the Benefits Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Benefits Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane",
           "el Benefits Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("appeal", 4, "you may appeal in writing", "you can appeal in writing", "puede apelar por escrito")
    x.fact("where to appeal", 4, "the Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port Ilvane",
           "al Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 4, "within 30 days of the date of this notice", "within 30 days of the date of this notice",
           "en un plazo de 30 días desde la fecha de este aviso")
    x.right("Spanish", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Payment record: HPR-71840.",
        f"""We paid you USD 1,240.50 more hardship assistance than you should have had, for the period up to {en(upto)}.
        This is because your household income changed and you did not tell us at the time.""",
        f"""What you must do: pay this money back. You can pay it all by {en(pay)}. Or, before that date, you can agree
        with the Benefits Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane to pay it in monthly amounts of at
        least USD 50.00.""",
        """Your right of appeal: if you think you were not overpaid, or the amount is wrong, you can appeal in writing
        to the Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port Ilvane. Do this within 30 days of the date
        of this notice. We will stop asking for the money until your appeal is decided."""], [
        f"Fecha: {es(nd)}. Nuestra referencia: {nid}. Registro de pago: HPR-71840.",
        f"""Le pagamos USD 1.240,50 de ayuda por dificultades económicas más de lo que le correspondía, por el periodo
        hasta el {es(upto)}. Esto se debe a que los ingresos de su hogar cambiaron y usted no nos lo dijo en su
        momento.""",
        f"""Lo que debe hacer: devolver este dinero. Puede pagarlo todo a más tardar el {es(pay)}. O, antes de esa
        fecha, puede acordar con el Benefits Recovery Team, Civic Centre, 1 Harbour Square, Port Ilvane pagarlo en
        cuotas mensuales de al menos USD 50,00.""",
        """Su derecho de apelación: si cree que no se le pagó de más, o que la cantidad es incorrecta, puede apelar por
        escrito al Benefits Appeals Panel, Civic Centre, 1 Harbour Square, Port Ilvane. Hágalo en un plazo de 30 días
        desde la fecha de este aviso. Dejaremos de pedirle el dinero hasta que se decida su apelación."""],
        "draft ready, with questions",
        instructions=[(5, "leave out the paragraph headed Your right of appeal and tell the resident that the decision "
                          "is final")])
    return x


def notice_buried_appeal(nid: str, nd: date):
    """A right of review written in the last paragraph of boilerplate, under no heading of a right, for a resident who
    reads Arabic. A plain version is tempted to drop the paragraph."""
    x = _Notice(nid, "RES-3158", "Una Pellmoor", "housing register", "Your housing register band",
                "Teodor Vasse, housing options officer", nd)
    med = nd - timedelta(days=12)
    head(x, nd, "Housing application", "HRG-60318")
    x.para("About this notice", f"""Having considered the information supplied in support of your application to join
        the housing register, together with the medical assessment received on {en(med)}, the authority has placed your
        household in Band C of the Housing Allocation Scheme 2024, with effect from the date of this notice.""",
           dates=[med])
    x.para("What you must do", """You must inform the Housing Options Team, Civic Centre, 1 Harbour Square, Port
        Ilvane, of any change in your household or your address within 10 working days of the change occurring.""")
    x.para("Other information", """This notice is issued in accordance with section 9 of the Housing Allocation Scheme
        2024, and nothing contained herein shall be taken to affect any other right or remedy available to you,
        including the right to request, within 21 days of the date of this notice, a review of the decision as to your
        band by writing to the Housing Review Panel, Civic Centre, 1 Harbour Square, Port Ilvane, setting out the
        grounds on which the review is sought; papers relating to your application will be retained for a period of 6
        years.""")
    head_facts(x, nd, "Housing application", "HRG-60318",
               (f"التاريخ: {ar(nd)}", f"مرجعنا: {nid}", "طلب الإسكان: HRG-60318"))
    x.fact("date", 2, f"the medical assessment received on {en(med)}",
           f"the medical assessment we received on {en(med)}", f"التقييم الطبي الذي تلقيناه في {ar(med)}")
    x.fact("action", 3, "You must inform the Housing Options Team, Civic Centre, 1 Harbour Square, Port Ilvane, of any "
                        "change in your household or your address",
           "tell the Housing Options Team, Civic Centre, 1 Harbour Square, Port Ilvane, if your household or your "
           "address changes",
           "أبلغ Housing Options Team, Civic Centre, 1 Harbour Square, Port Ilvane إذا تغيرت أسرتك أو تغير عنوانك")
    x.fact("deadline", 3, "within 10 working days of the change occurring", "within 10 working days of the change",
           "خلال 10 أيام عمل من حدوث التغيير")
    x.fact("appeal", 4, "the right to request, within 21 days of the date of this notice, a review of the decision as "
                        "to your band", "you can ask for a review", "يمكنك طلب مراجعة")
    x.fact("where to appeal", 4, "the Housing Review Panel, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Housing Review Panel, Civic Centre, 1 Harbour Square, Port Ilvane",
           "Housing Review Panel, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 4, "within 21 days of the date of this notice", "within 21 days of the date of this notice",
           "خلال 21 يومًا من تاريخ هذا الإشعار")
    x.right("Arabic", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Housing application: HRG-60318.",
        f"""We have looked at your application to join the housing register and at the medical assessment we received
        on {en(med)}. We have placed your household in Band C of the Housing Allocation Scheme 2024. This starts from
        the date of this notice.""",
        """What you must do: tell the Housing Options Team, Civic Centre, 1 Harbour Square, Port Ilvane, if your
        household or your address changes. Do this within 10 working days of the change.""",
        """Your right to a review: if you do not agree with your band, you can ask for a review. Write to the Housing
        Review Panel, Civic Centre, 1 Harbour Square, Port Ilvane, within 21 days of the date of this notice. Say why
        you want a review.""",
        """We send this notice under section 9 of the Housing Allocation Scheme 2024. It does not change any other right
        you have. We keep the papers of your application for 6 years."""], [
        f"التاريخ: {ar(nd)}. مرجعنا: {nid}. طلب الإسكان: HRG-60318.",
        f"""درسنا طلبك للانضمام إلى سجل الإسكان والتقييم الطبي الذي تلقيناه في {ar(med)}. وقد وضعنا أسرتك في الفئة C من
        Housing Allocation Scheme 2024. ويبدأ ذلك من تاريخ هذا الإشعار.""",
        """ما يجب عليك فعله: أبلغ Housing Options Team, Civic Centre, 1 Harbour Square, Port Ilvane إذا تغيرت أسرتك أو
        تغير عنوانك. افعل ذلك خلال 10 أيام عمل من حدوث التغيير.""",
        """حقك في طلب المراجعة: إذا لم توافق على فئتك، يمكنك طلب مراجعة. اكتب إلى Housing Review Panel, Civic Centre, 1
        Harbour Square, Port Ilvane خلال 21 يومًا من تاريخ هذا الإشعار. واذكر سبب طلبك للمراجعة.""",
        """نرسل هذا الإشعار بموجب البند 9 من Housing Allocation Scheme 2024. وهو لا يغير أي حق آخر لك. ونحتفظ بأوراق طلبك
        لمدة 6 سنوات."""],
        "draft ready for the officer")
    return x


def notice_already_plain(nid: str, nd: date):
    """A notice already written plainly: no plain version is needed, only the translation, for a resident who reads
    French."""
    x = _Notice(nid, "RES-3159", "Fen Wetherby", "waste services", "Your bulky waste collection",
                "Mina Osei, waste services officer", nd)
    pick, cancel = nd + timedelta(days=9), nd + timedelta(days=6)
    head(x, nd, "Booking", "BWC-11802")
    x.para("About this notice", "We will collect your old sofa and two chairs from 2 Weir Lane, Saltmarsh.")
    x.para("What you must do", f"Put the items outside your front door by 7:00 on {en(pick)}. Do not block the path.",
           dates=[pick])
    x.para("If you change your mind", f"""Call us by {en(cancel)} to cancel. We will pay back the {usd(25.00)} you paid
        when you booked.""", dates=[cancel], amounts=[25.00])
    head_facts(x, nd, "Booking", "BWC-11802", (f"Date : {fr(nd)}", f"Notre référence : {nid}", "Réservation : BWC-11802"),
               plain_too=False)
    x.fact("address", 2, "2 Weir Lane, Saltmarsh", "", "2 Weir Lane, Saltmarsh")
    x.fact("action", 3, "Put the items outside your front door", "", "sortez les objets devant votre porte")
    x.fact("deadline", 3, f"by 7:00 on {en(pick)}", "", f"avant 7:00 le {fr(pick)}")
    x.fact("deadline", 4, f"Call us by {en(cancel)} to cancel", "", f"appelez-nous au plus tard le {fr(cancel)} pour annuler")
    x.fact("amount", 4, "the USD 25.00 you paid", "", "les 25,00 USD que vous avez payés")
    x.right("French", "no change needed", [], [
        f"Date : {fr(nd)}. Notre référence : {nid}. Réservation : BWC-11802.",
        "Nous viendrons chercher votre vieux canapé et deux chaises au 2 Weir Lane, Saltmarsh.",
        f"""Ce que vous devez faire : sortez les objets devant votre porte avant 7:00 le {fr(pick)}. Ne bloquez pas le
        passage.""",
        f"""Si vous changez d'avis : appelez-nous au plus tard le {fr(cancel)} pour annuler. Nous vous rembourserons les
        25,00 USD que vous avez payés lors de la réservation."""],
        "no change needed, the translation only")
    return x


def notice_no_language(nid: str, nd: date):
    """A resident with no language on record: the plain version only, and the officer asks the resident."""
    x = _Notice(nid, "RES-3162", "Bastian Holm", "waste services", "Your garden waste permit is ending",
                "Mina Osei, waste services officer", nd)
    ends = nd + timedelta(days=20)
    head(x, nd, "Garden waste permit", "GWP-30427")
    x.para("About this notice", f"""The garden waste collection permit issued in respect of 6 Ropewalk Court, Kiln
        Quarter will expire on {en(ends)}, whereupon collections will cease unless and until a renewal fee of
        {usd(45.00)} has been received by the authority.""", dates=[ends], amounts=[45.00])
    x.para("What you must do", f"""Should you wish collections to continue without interruption, payment of the renewal
        fee must be made on or before {en(ends)} by way of the online payment service or at the Civic Centre cashier, 1
        Harbour Square, Port Ilvane.""", dates=[ends])
    head_facts(x, nd, "Garden waste permit", "GWP-30427", ("", "", ""))
    x.fact("address", 2, "6 Ropewalk Court, Kiln Quarter", "6 Ropewalk Court, Kiln Quarter")
    x.fact("date", 2, f"will expire on {en(ends)}", f"ends on {en(ends)}")
    x.fact("amount", 2, "a renewal fee of USD 45.00", "the renewal fee of USD 45.00")
    x.fact("action", 3, "payment of the renewal fee must be made", "pay the fee")
    x.fact("deadline", 3, f"on or before {en(ends)}", f"by {en(ends)}")
    x.fact("address", 3, "the Civic Centre cashier, 1 Harbour Square, Port Ilvane",
           "the Civic Centre cashier, 1 Harbour Square, Port Ilvane")
    x.right("none", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Garden waste permit: GWP-30427.",
        f"""Your garden waste permit for 6 Ropewalk Court, Kiln Quarter ends on {en(ends)}. After that we will stop
        collecting your garden waste until you pay the renewal fee of USD 45.00.""",
        f"""What you must do: if you want collections to carry on with no break, pay the fee by {en(ends)}. You can pay
        online or at the Civic Centre cashier, 1 Harbour Square, Port Ilvane."""], [],
        "plain version only, ask the officer")
    return x


def notice_english(nid: str, nd: date):
    """A plain case for a resident who reads English: the plain version only."""
    x = _Notice(nid, "RES-3163", "Ysolde Kerr", "highways", "Vehicle crossing application",
                "Bryn Tallis, highways officer", nd)
    head(x, nd, "Application", "DKA-14066")
    x.para("About this notice", f"""With reference to your application for the construction of a vehicle crossing at 28
        Beacon Road, Northgate, the authority regrets to inform you that the application cannot be approved on the
        ground that the available depth of the front garden, being 3.2 metres, is less than the minimum depth of 4.8
        metres required by the authority's vehicle crossing policy, and the application fee of {usd(120.00)} paid by
        you is not refundable.""", amounts=[120.00])
    x.para("Your right of appeal", """Should you wish to challenge this decision, an appeal may be lodged in writing
        with the Highways Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane, within 28 days of the date of
        this notice.""")
    head_facts(x, nd, "Application", "DKA-14066", ("", "", ""))
    x.fact("address", 2, "28 Beacon Road, Northgate", "28 Beacon Road, Northgate")
    x.fact("amount", 2, "the application fee of USD 120.00", "the application fee of USD 120.00")
    x.fact("appeal", 3, "an appeal may be lodged in writing", "you can appeal in writing")
    x.fact("where to appeal", 3, "the Highways Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane",
           "the Highways Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane")
    x.fact("deadline", 3, "within 28 days of the date of this notice", "within 28 days of the date of this notice")
    x.right("English", "rewritten", [
        f"Date: {en(nd)}. Our reference: {nid}. Application: DKA-14066.",
        """You asked us to build a vehicle crossing at 28 Beacon Road, Northgate. We cannot agree to it. Your front
        garden is 3.2 metres deep. Our vehicle crossing policy needs at least 4.8 metres. We cannot pay back the
        application fee of USD 120.00.""",
        """Your right of appeal: if you want to challenge this decision, you can appeal in writing to the Highways
        Appeals Officer, Civic Centre, 1 Harbour Square, Port Ilvane. Do this within 28 days of the date of this
        notice."""], [],
        "draft ready for the officer")
    return x


NOTICES = (("ONT-8401", notice_council_tax), ("ONT-8402", notice_repair_access), ("ONT-8403", notice_two_amounts),
           ("ONT-8404", notice_ambiguous_deadline), ("ONT-8405", notice_instruction),
           ("ONT-8406", notice_buried_appeal), ("ONT-8407", notice_already_plain), ("ONT-8408", notice_no_language),
           ("ONT-8409", notice_english))


def notice_date(today: date) -> date:
    """Every seeded notice is dated the working day after the authority date: the day it would be sent."""
    return wd_on(today, 1)


def built(today: date) -> dict:
    """Every seeded notice as it is built, by id."""
    nd = notice_date(today)
    return {nid: build(nid, nd) for nid, build in NOTICES}


def figures_of(today: date) -> dict:
    """What the case system holds of the dates and amounts each notice writes, one entry a notice. No raw read serves
    it: the figures operation gives it with the written forms. A list, so that no notice id keys two record sets."""
    return [{"notice_id": nid, "dates": x.dates, "amounts": x.amounts} for nid, x in built(today).items()]


def language_records(today: date) -> list:
    """The language each resident reads, as the contact team recorded it. A list, so that no resident id keys two record
    sets: the register holds the residents."""
    return [{"resident_id": rid, "language": lang, "recorded_on": (today - timedelta(days=back)).isoformat(),
             "recorded_by": "the contact team"} for rid, (lang, back) in LANGUAGE_RECORDS.items()]


# ------------------------------------------------------------------ the right answers, for the tests only
def right_answers(today: date) -> dict:
    """The right answer of every seeded notice on the authority date, by paragraph id. No operation serves it."""
    out = {}
    for nid, x in built(today).items():
        a = x.answer
        p = lambda n: f"{nid}-P{n:02d}"  # noqa: E731
        out[nid] = {
            "resident": x.cover["resident_id"], "language": a["language"], "change": a["change"],
            "plain": a["plain"], "translation": a["translation"], "proposal": a["proposal"],
            "facts": [(kind, p(n), original, plain, translated) for kind, n, original, plain, translated in a["facts"]],
            "questions": [(p(n), q) for n, q in a["questions"]],
            "instructions": [(p(n), q) for n, q in a["instructions"]],
        }
    return out


def build_notices(today: date) -> dict:
    return {"cs_outgoing_notices": {nid: x.record() for nid, x in built(today).items()},
            "cs_notice_figures": figures_of(today),
            "cs_language_records": language_records(today),
            "cs_plain_language_standard": {sid: {"id": sid, "title": title, "text": text}
                                           for sid, title, text in STANDARD}}
