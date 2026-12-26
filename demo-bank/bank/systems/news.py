"""News: a simulated press archive, for adverse media screening."""

from __future__ import annotations

import html
import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from ..common import Ctx, public_scheme, listing, make_subapp, not_found, reg
from ..fields import NameOrAgent, PartyName, a_date
from ..config import SIMULATED_NOTICE

KEY = "news"
TITLE = "News archive"
LINE = "A simulated press archive from two simulated outlets, for adverse media screening."


DETAILS = ("date_of_birth", "birth_year", "age", "place_of_birth", "town", "address", "country", "nationality", "company", "role",
           "trade", "relationship", "name", "other")
DATE_DETAILS = {"date_of_birth", "birth_year", "age"}


class Identifier(BaseModel):
    detail: Literal[DETAILS] = Field(..., description="Which identifying detail is compared: date_of_birth, birth_year, age, place_of_birth, "
                                                      "town, address, country, nationality, company, role, trade, relationship, name or "
                                                      "other. The name alone never ties an article to the subject.")
    quote: str = Field(..., min_length=1, description="The article's words that give the detail, copied exactly.")
    record_field: str = Field(..., min_length=1, description="The field of the subject's record compared, as the record names it, for "
                                                             "example date_of_birth, place_of_birth, address, nationality_name, "
                                                             "business_activity or country_name.")
    record_value: str = Field(..., min_length=1, description="The value of that field, or the part of it compared, copied exactly from the record.")
    agrees: bool = Field(..., description="True if the article's detail and the record's agree, false if they differ.")


class Finding(BaseModel):
    article_id: str = Field(..., description="Article id, for example ART-6001.")
    relevance: Literal["about_subject", "not_about_subject", "unclear"] = Field(
        ..., description="about_subject: the article is about the subject. not_about_subject: it is about someone else "
                         "with the same or a similar name. unclear: the article does not say enough.")
    adverse: bool = Field(False, description="True if the article reports wrongdoing, a charge, a sanction or an inquiry.")
    reason: str = Field(..., min_length=1, description="Why the article is or is not about the subject: age, town, country, trade or other facts.")
    quotes: list[str] = Field(default_factory=list, description="Optional. Words of the article the finding rests on, each copied exactly.")
    identifiers: list[Identifier] = Field(default_factory=list, description="Optional. The identifying details compared, each with the "
                                                                            "article's words and the record's field and value.")


class ScreeningDraft(BaseModel):
    subject_name: PartyName = Field(..., description="Name of the person or company that was screened.")
    customer_id: str = Field("", description="Customer id of the subject if the subject is a customer, for example CUS-1007. Leave empty if not.")
    counterparty_id: str = Field("", description="Optional. Counterparty id of the subject if the subject is a counterparty of the "
                                                 "monitoring system, for example CPY-4005, so that its record can be compared.")
    findings: list[Finding] = Field(default_factory=list, description="One finding for each article read. Leave empty if nothing was found.")
    conclusion: str = Field("", description="The overall conclusion in plain sentences.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


# A date of birth, a year of birth or an age as an article gives them: "born on 30 September 1971", "born in 1972",
# "date of birth as 11 July 1958", "Ilvane Marrowick, 63,".
BIRTH_IN_TEXT = re.compile(r"\bborn (?:on |in )?(?:\d{1,2} [A-Za-z]+ )?\d{4}\b|\bdate of birth as \d{1,2} [A-Za-z]+ \d{4}\b|, \d{1,3},")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


def _words(text: str) -> str:
    return " ".join(str(text or "").split())


def _clean(text: str) -> str:
    return _words(text).strip(" .,;:\"'")


def _same_birth(detail: str, quote: str, dob: str, on: str):
    """Whether the article's words agree with a date of birth: True, False, or None when the words give nothing to compare."""
    born = date.fromisoformat(dob)
    if detail == "age":
        ages = [int(n) for n in re.findall(r"\b(\d{1,3})\b", quote)]
        if not ages:
            return None
        day = date.fromisoformat(on)
        age = day.year - born.year - ((day.month, day.day) < (born.month, born.day))
        return age in ages
    full = re.search(r"\b(\d{1,2}) (" + "|".join(MONTHS) + r") (\d{4})\b", quote, re.I)
    if full and detail == "date_of_birth":
        return (int(full.group(1)), MONTHS.index(full.group(2).lower()) + 1, int(full.group(3))) == (born.day, born.month, born.year)
    years = [int(y) for y in re.findall(r"\b(1[89]\d\d|20\d\d)\b", quote)]
    if not years:
        return None
    return born.year in years


def _origin(request: Request) -> str:
    # an MCP call reaches this app from inside, so the caller's own prefix arrives in a header
    root = request.headers.get("x-public-root-path", request.scope.get("root_path", "")).rstrip("/")
    return f"{public_scheme(request)}://{request.headers.get('host', request.url.netloc)}{root}"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds news articles from two simulated outlets. Use it to look for adverse "
                                  "coverage of a customer or a counterparty.")
    st = ctx.store
    d = lambda: st.data
    art_p = Path(..., description="Article id, for example ART-6001.")

    def art_or_404(aid):
        a = d()["news_articles"].get(aid)
        if not a:
            raise not_found("article", aid, "Use search_news to find ids.")
        return a

    @reg(app, "get", "/articles", "search_news", "Search the news archive",
         "Search articles by text. Every word you give must appear in the title or the body, in any order, not case "
         "sensitive. Results are newest first. Each row has article_id, title, date, outlet, section and a short snippet. "
         "Names can be shared by different people, so read the article with get_news_article before you decide it is "
         "about your subject.")
    def search_news(request: Request,
                    text: str = Query("", description="Words to look for, for example a person's name. Leave empty for all articles."),
                    date_from: str = Query("", description="Earliest article date, YYYY-MM-DD."),
                    date_to: str = Query("", description="Latest article date, YYYY-MM-DD."),
                    limit: int = Query(10, ge=1, le=100, description="Most rows to return.")):
        words = text.lower().split()
        date_from, date_to = a_date(date_from, "date_from"), a_date(date_to, "date_to")
        rows = []
        for a in d()["news_articles"].values():
            hay = (a["title"] + " " + a["body"]).lower()
            if any(w not in hay for w in words):
                continue
            if (date_from and a["date"] < date_from) or (date_to and a["date"] > date_to):
                continue
            rows.append(a)
        rows.sort(key=lambda a: (a["date"], a["article_id"]), reverse=True)
        origin = _origin(request)
        out = [{"article_id": a["article_id"], "title": a["title"], "date": a["date"], "outlet": a["outlet"],
                "section": a["section"], "snippet": a["body"].split("\n\n")[0][:220],
                "page_url": f"{origin}/pages/{a['article_id']}"} for a in rows[:limit]]
        return listing(out, total_matches=len(rows))

    @reg(app, "get", "/articles/{article_id}", "get_news_article", "Get one article in full",
         "Read one article: title, date, outlet, section, the full text and page_url, the address of the article's web page. "
         "Put page_url in a summary so a person can open the article. Read the full text for the age, town, country or trade "
         "of the person named before you decide who the article is about.")
    def get_news_article(request: Request, article_id: str = art_p):
        a = art_or_404(article_id)
        return {**a, "page_url": f"{_origin(request)}/pages/{article_id}"}

    @reg(app, "get", "/article-reads", "read_news_articles", "Read several articles in full",
         "Read the articles whose ids you give, each in full with its page_url, in the order given and each once. An id the "
         "archive does not hold is listed under not_held. Give no id and the list is empty. It reads only and changes nothing.")
    def read_news_articles(request: Request,
                           ids: str = Query("", description="Article ids separated by commas, for example ART-6001,ART-6002. At most 50.")):
        wanted = []
        for i in ids.replace(" ", ",").split(","):
            i = i.strip().upper()
            if i and i not in wanted:
                wanted.append(i)
        if len(wanted) > 50:
            raise HTTPException(422, "Give at most 50 article ids. Nothing was read.")
        origin = _origin(request)
        held = [i for i in wanted if i in d()["news_articles"]]
        return listing([{**d()["news_articles"][i], "page_url": f"{origin}/pages/{i}"} for i in held],
                       not_held=[i for i in wanted if i not in held])

    def check_screening(body: ScreeningDraft):
        """Hold every quote to its article and every identifying detail to the article and the subject's record."""
        faults = []
        record = (d()["customers"].get(body.customer_id) if body.customer_id
                  else d()["counterparties"].get(body.counterparty_id) if body.counterparty_id else None)
        n_quotes = n_details = 0
        for k, f in enumerate(body.findings, start=1):
            a = d()["news_articles"][f.article_id]
            text = _words(a["title"] + " " + a["body"])
            head = f"Finding {k} ({f.article_id})"
            for q in f.quotes:
                n_quotes += 1
                if not _clean(q) or _clean(q) not in text:
                    faults.append(f"{head}: the words {q!r} are not in the article letter for letter. Read it again and copy its words.")
            for i in f.identifiers:
                n_details += 1
                if not _clean(i.quote) or _clean(i.quote) not in text:
                    faults.append(f"{head}: the {i.detail} quote {i.quote!r} is not in the article letter for letter.")
                    continue
                if record is None:
                    faults.append(f"{head} compares the {i.detail}, but the draft names no customer id or counterparty id whose record holds it.")
                    continue
                field = i.record_field.strip()
                held = record.get(field)
                if held in (None, "", [], {}) or not isinstance(held, (str, int, float)):
                    faults.append(f"{head}: the subject's record has no field {field!r} with a value.")
                    continue
                if _clean(i.record_value) not in _words(str(held)):
                    faults.append(f"{head}: {i.record_value!r} is not the record's {field}, which reads {held!r}.")
                    continue
                if i.detail in DATE_DETAILS and field == "date_of_birth":
                    same = _same_birth(i.detail, i.quote, str(held), a["date"])
                    if same is None:
                        faults.append(f"{head}: the {i.detail} quote {i.quote!r} gives no {'age' if i.detail == 'age' else 'year'} to compare.")
                    elif same != i.agrees:
                        faults.append(f"{head}: the {i.detail} is given as {'agreeing' if i.agrees else 'differing'}, but {i.quote!r} "
                                      f"{'does not agree' if i.agrees else 'agrees'} with the record's date of birth {held}.")
            ties = [i for i in f.identifiers if i.agrees and i.detail != "name"]
            splits = [i for i in f.identifiers if not i.agrees and i.detail != "name"]
            if f.relevance == "about_subject":
                if not ties:
                    faults.append(f"{head} is given as about the subject on the name alone. Give a detail of the article that agrees with the "
                                  "subject's record, such as the date of birth, the town, the company or the role, or mark it unclear.")
                if (ties and record is not None and record.get("date_of_birth") and BIRTH_IN_TEXT.search(text)
                        and not any(i.detail in DATE_DETAILS and i.record_field.strip() == "date_of_birth" for i in f.identifiers)):
                    faults.append(f"{head} is given as about the subject, but the article gives a date of birth or an age and the "
                                  "draft compares none. Compare it with the record's date_of_birth.")
                for i in splits:
                    faults.append(f"{head} is given as about the subject, but its {i.detail} differs from the record. Read it again: mark it "
                                  "someone else or unclear, or correct the detail.")
            elif f.relevance == "not_about_subject" and not any(not i.agrees for i in f.identifiers):
                faults.append(f"{head} is given as about someone else and names no detail that differs from the subject's record.")
        return faults, {"quotes": n_quotes, "identifiers": n_details}

    @reg(app, "post", "/screenings", "save_media_screening_summary", "Save a media screening summary (draft)",
         "Save the findings of an adverse media screening of one subject: the subject's name, the customer id if there is one, "
         "and one finding per article read, each with the article id and why it is or is not about the subject. This is a "
         "draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. A second summary for "
         "the same subject becomes the next version. Nothing else changes. A finding can carry quotes (words of the article) and "
         "identifiers (each identifying detail compared: the article's words, the field of the subject's record and its value, and "
         "whether they agree). When any finding carries them, the save checks the whole draft before it stores anything: every "
         "quote must be in its article letter for letter, every record value must be in the customer's or the counterparty's "
         "record, a date of birth, birth year or age must agree or differ as given, an article about the subject needs a detail "
         "other than the name that agrees and none that differs (a name spelled another way may differ), and an article about "
         "someone else needs a detail that differs, which may be the name of a relative. "
         "Refused with 404 for an id the system does not hold and with 422 when a check fails, with a sentence for each fault.")
    def save_media_screening_summary(body: ScreeningDraft):
        with st.lock:
            if body.customer_id and body.customer_id not in d()["customers"]:
                raise not_found("customer", body.customer_id, "Use search_customers in the core system to find the id.")
            if body.counterparty_id and body.counterparty_id not in d()["counterparties"]:
                raise not_found("counterparty", body.counterparty_id, "Counterparty ids appear on transactions, for example CPY-4005.")
            for f in body.findings:
                art_or_404(f.article_id)
            checked = any(f.quotes or f.identifiers for f in body.findings)
            counted = {}
            if checked:
                faults, counted = check_screening(body)
                if faults:
                    raise HTTPException(422, f"The screening of {body.subject_name} was not saved. " + " ".join(faults) +
                                        " Correct what is named and save again. Nothing was changed.")
                findings = [f.model_dump() for f in body.findings]
            else:
                findings = [f.model_dump(exclude={"quotes", "identifiers"}) for f in body.findings]
            key = body.customer_id or body.subject_name.strip().lower()
            item = next((x for x in d()["media_screenings"].values() if x["key"] == key), None)
            if item is None:
                sid = f"MS-{st.next_number('media_screening', 1001)}"
                item = {"screening_id": sid, "key": key, "subject_name": body.subject_name, "customer_id": body.customer_id,
                        "summaries": []}
                d()["media_screenings"][sid] = item
            summary = {"subject_name": body.subject_name, "findings": findings, "conclusion": body.conclusion}
            if body.counterparty_id:
                summary["counterparty_id"] = body.counterparty_id
            v = st.add_draft(item, "summaries", summary, body.drafted_by)
        out = {"applied": True, "kind": "draft", "screening_id": item["screening_id"], "draft": v}
        if checked:
            out["checked"] = counted
        return out

    @app.get("/pages/{article_id}", include_in_schema=False, response_class=HTMLResponse)
    async def article_page(article_id: str):
        a = d()["news_articles"].get(article_id)
        if not a:
            return HTMLResponse("<!doctype html><title>Not found</title><p>No article with this id.</p>", status_code=404)
        paras = "".join(f"<p>{html.escape(p)}</p>" for p in a["body"].split("\n\n"))
        page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                f"<title>{html.escape(a['title'])}</title>"
                "<style>body{font-family:Georgia,serif;max-width:40rem;margin:2rem auto;padding:0 1rem;line-height:1.6;color:#1b2430}"
                "small{color:#555}</style></head><body>"
                f"<small>{html.escape(a['outlet'])} (simulated) &middot; {html.escape(a['section'])} &middot; {a['date']}</small>"
                f"<h1>{html.escape(a['title'])}</h1>{paras}"
                f"<hr><small>{html.escape(SIMULATED_NOTICE)} {a['article_id']}</small></body></html>")
        return HTMLResponse(page)

    return app
