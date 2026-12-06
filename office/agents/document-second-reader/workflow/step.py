"""Document Second Reader, the code steps of the workflow. Plain Python, standard library only.

This workflow has four model steps, one for each reader. The office system's read gives the document whole: every
paragraph with the number the system gives it, the heading it stands under and its text, a table with its rows, the
headings in order, and for each table of amounts what its rows add to. What the read does not give is what the document
lacks or gets wrong: that is a reading of free text. So four model steps read the same question, each for one thing
only, and none of them sees the answer of another:

    what could go wrong              the strongest objection a hostile reader would raise
    what is not covered              cases, dates, amounts or parties the document should deal with and does not
    what is stated without support   a figure with no source, a claim with no evidence, a reference to something not there
    whether it reads clearly         the order, paragraphs that repeat or contradict each other, a term used in two senses

Code then holds every finding to the document, joins the findings that point at the same paragraph, sorts them and
writes everything else from the system's texts:

find_document(message)               the one document id in the message
checked_read(read, asked_for)        holds the read to the document asked for and to the parts the review is written from
question(read, asked_for)            the document as each reader reads it: the paragraphs, the headings, the table sums
held_findings(read, answer, reader)  one reader's findings that hold to the document, and those dropped with the reason
joined_findings(read, answers)       the four readers' findings held, joined on the same paragraph and sorted
save_body(read, answers, asked_for)  the fields of save_document_review: findings, proposal, summary, author
render_reply(read, answers, saved)   the reply, in the shape the agent's instructions set

What code checks in each finding: every paragraph it cites is one of the document's, every quote stands in its paragraph
(a table's cells count as its words), a heading it names is one of the document's, and it cites a paragraph or names a
heading. A finding that fails any of these is dropped, and the reply says how many were dropped and why. An answer that
is not one JSON object for the document read stops the run before anything is saved. What code writes, never a model:
which reader found each finding, the join, the order, the proposal, the summary and every line of the reply around the
findings. What code cannot check: whether a reader missed something, and whether a well-formed finding on a real
paragraph is right. The author reads each finding against the document and decides what to change.

read is what get_document_for_review returns, answers the four model steps' answers in the order of READERS, and saved
what save_document_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

DOCUMENT_ID = r"\bDOC-\d{4}\b"
AUTHOR = "Document Second Reader (workflow form)"
NOTHING = "Nothing was reviewed or saved."
READERS = ("what could go wrong", "what is not covered", "what is stated without support", "whether it reads clearly")
SORTS = ("must fix", "should fix", "for the author to consider")
FINDING_KEYS = ("cites", "heading", "finding", "sort")
MOST = 8               # findings in one reader's answer
LONGEST = 400          # characters in one reader's finding
MARKS = ".,;:!?\"'()[]-"
PROPOSALS = (("must fix", "for the author, must-fix findings first"),
             ("should fix", "for the author, should-fix findings only"),
             ("for the author to consider", "for the author, points to consider only"),
             (None, "for the author, no findings"))
NO_MUST = "There is no must-fix finding."
DECIDES = ("The author decides what to change and the approver whether it goes out. The document was not changed, and "
           "this review does not say whether it should go out.")
HEADING = "Draft findings. For the author. The document was not changed."
COLUMNS = "| # | Sort | Readers | Where | Finding |"
RULE_LINE = "|---|---|---|---|---|"
NO_ROWS = "No reader made a finding that holds to the document."
SAVED = "Saved: version %s of the findings is saved as a draft. The document was not changed."
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(value):
    """Text as it is compared: lower case, curly quotes made straight, one space, the marks at either end taken off."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.casefold().split()).strip(MARKS + " ")


def find_document(message):
    """The one document id the message names, as DOC-6601. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(DOCUMENT_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one document by its id, for example DOC-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def paragraph_words(p):
    """The words a quote is held to: the paragraph's text, then the cells of its table, row by row."""
    cells = [" ".join(str(c) for c in row) for row in (p.get("table") or {}).get("rows", [])]
    return " ".join([str(p.get("text", ""))] + cells)


def checked_read(read, asked_for=""):
    """The read, held to the document asked for and to the parts the review is written from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("paragraphs"), list) \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The document was not read. %s %s"
                         % (_plain(read.get("detail", "")) if isinstance(read, dict) else "", NOTHING))
    did, added = read["id"], read["added_by_the_company"]
    if asked_for and did != asked_for:
        raise SystemExit("The message names %s and the document that was read is %s. %s" % (asked_for, did, NOTHING))
    faults, heads = [], []
    paras = read["paragraphs"]
    if not paras:
        faults.append("it has no paragraph")
    for n, p in enumerate(paras, start=1):
        if not isinstance(p, dict) or p.get("n") != n or not _plain(p.get("text")) or not _plain(p.get("heading")):
            faults.append("paragraph %d is not numbered in order with its heading and its text" % n)
            break
        if p["heading"] not in heads:
            heads.append(p["heading"])
    if added.get("headings") != heads:
        faults.append("the headings are not the headings of the paragraphs, in order")
    if added.get("paragraphs") != len(paras):
        faults.append("the count of paragraphs is not the paragraphs given")
    tables = added.get("tables")
    if not isinstance(tables, list):
        faults.append("the sums of the tables are missing")
        tables = []
    for t in tables:
        n = t.get("paragraph") if isinstance(t, dict) else None
        if not isinstance(n, int) or not 0 < n <= len(paras) or not isinstance(paras[n - 1], dict) \
                or not paras[n - 1].get("table") or not _plain(t.get("sentence")):
            faults.append("a table sum names no paragraph that holds a table, or has no sentence")
    if not _plain(added.get("sentence")):
        faults.append("there is no sentence that names the document")
    if faults:
        raise SystemExit("The read of %s does not hang together: %s. %s" % (did, "; ".join(faults), NOTHING))
    return read


def question(read, asked_for=""):
    """The document as each reader reads it, as JSON text: its id, title and kind, the headings in order, every
    paragraph with its number, heading, text and any table, and the system's sentence on each table of amounts."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_company"]
    paras = []
    for p in read["paragraphs"]:
        para = {"paragraph": p["n"], "heading": p["heading"], "text": p["text"]}
        if p.get("table"):
            para["table"] = {"columns": p["table"].get("columns", []), "rows": p["table"].get("rows", [])}
        paras.append(para)
    return json.dumps({"document_id": read["id"], "title": read.get("title", ""), "kind": read.get("kind", ""),
                       "headings": added["headings"], "paragraphs": paras,
                       "table_sums": [t["sentence"] for t in added["tables"]]}, ensure_ascii=False)


def _answer(answer):
    """A reader's answer as a Python value: JSON text, with a code fence around it taken off. A model step may hand its
    reply on as a value with the text under "text"; the text is the answer."""
    if isinstance(answer, dict) and isinstance(answer.get("text"), str) and "document_id" not in answer:
        answer = answer["text"]
    if isinstance(answer, str):
        text = answer.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            answer = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("An answer of a reader is not one JSON object. Nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("An answer of a reader is not one JSON object. Nothing was saved.")
    return answer


def held_findings(read, answer, reader):
    """One reader's answer, held to the document. Returns (kept, dropped): each kept finding as the save takes it, with
    the reader code names; each dropped one as {"reader", "why"}. A whole answer that is not for this document, or not
    in the shape asked for, stops the run before anything is saved."""
    answer = _answer(answer)
    paras = {p["n"]: p for p in read["paragraphs"]}
    heads = read["added_by_the_company"]["headings"]
    faults = []
    if answer.get("document_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("document_id"), read["id"]))
    if set(answer) != {"document_id", "findings"}:
        faults.append("the answer does not hold the document and its findings, and nothing else")
    found = answer.get("findings")
    if not isinstance(found, list) or len(found) > MOST:
        faults.append("the findings are not a list of at most %d" % MOST)
    if faults:
        raise SystemExit("The answer of the reader of %s for %s does not hold: %s. Nothing was saved."
                         % (reader, read["id"], "; ".join(faults)))
    kept, dropped = [], []
    for x in found:
        why = ""
        if not isinstance(x, dict) or not set(x) <= set(FINDING_KEYS) or "finding" not in x or "sort" not in x:
            why = "a finding is not given as its cites, its heading, what was found and its sort"
        elif x["sort"] not in SORTS:
            why = "the sort %s is not one of must fix, should fix and for the author to consider" % _plain(x["sort"])
        elif not _plain(x["finding"]) or len(_plain(x["finding"])) > LONGEST:
            why = "what was found is empty or longer than %d characters" % LONGEST
        elif not isinstance(x.get("cites", []), list):
            why = "the cites are not a list"
        if why:
            dropped.append({"reader": reader, "why": why})
            continue
        cites, heading = [], _plain(x.get("heading", "-")) or "-"
        for c in x.get("cites", []):
            n = c.get("paragraph") if isinstance(c, dict) else None
            quote = c.get("quote") if isinstance(c, dict) else None
            if not isinstance(n, int) or isinstance(n, bool) or n not in paras:
                why = "it cites paragraph %s, which %s does not hold" % (_plain(n), read["id"])
                break
            if not isinstance(quote, str) or not _words(quote) or _words(quote) not in _words(paragraph_words(paras[n])):
                why = 'it quotes "%s", which paragraph %d does not hold' % (_plain(quote), n)
                break
            if (n, _words(quote)) not in [(k["paragraph"], _words(k["quote"])) for k in cites]:
                cites.append({"paragraph": n, "quote": _plain(quote)})
        if not why and heading != "-" and heading not in heads:
            why = '"%s" is not a heading of %s' % (heading, read["id"])
        if not why and not cites and heading == "-":
            why = "it quotes no paragraph and names no heading"
        if why:
            dropped.append({"reader": reader, "why": why})
            continue
        kept.append({"readers": [reader], "cites": cites, "heading": heading, "finding": _plain(x["finding"]),
                     "sort": x["sort"]})
    return kept, dropped


def place(read, finding):
    """The paragraph a finding points at: the first paragraph it cites, or the first paragraph under its heading."""
    if finding["cites"]:
        return min(c["paragraph"] for c in finding["cites"])
    return next(p["n"] for p in read["paragraphs"] if p["heading"] == finding["heading"])


def joined_findings(read, answers):
    """The four answers, in the order of READERS, held to the document; findings that point at the same paragraph joined
    into one, with every reader that found it, every quote and the most pressing sort; the list sorted must fix first,
    then should fix, then for the author to consider, and in the order of the paragraphs. Returns (findings, dropped)."""
    read = checked_read(read)
    if not isinstance(answers, (list, tuple)) or len(answers) != len(READERS):
        raise SystemExit("The workflow needs the answers of the four readers, in order. Nothing was saved.")
    groups, dropped = {}, []
    for reader, answer in zip(READERS, answers):
        kept, lost = held_findings(read, answer, reader)
        dropped += lost
        for f in kept:
            groups.setdefault(place(read, f), []).append(f)
    out = []
    for at, group in groups.items():
        readers = [r for r in READERS if any(r in f["readers"] for f in group)]
        cites, texts = [], []
        for f in group:
            for c in f["cites"]:
                if (c["paragraph"], _words(c["quote"])) not in [(k["paragraph"], _words(k["quote"])) for k in cites]:
                    cites.append(c)
            if f["finding"] not in texts:
                texts.append(f["finding"])
        heading = next((f["heading"] for f in group if f["heading"] != "-"), "-")
        out.append({"readers": readers, "cites": sorted(cites, key=lambda c: c["paragraph"]), "heading": heading,
                    "finding": " ".join(texts), "sort": SORTS[min(SORTS.index(f["sort"]) for f in group)], "at": at})
    out.sort(key=lambda f: (SORTS.index(f["sort"]), f["at"]))
    for f in out:
        f.pop("at")
    return out, dropped


def proposal(findings):
    """The first proposal whose sort a finding holds, in the order the instructions set."""
    sorts = [f["sort"] for f in findings]
    return next(words for sort, words in PROPOSALS if sort is None or sort in sorts)


def where(finding):
    """The place of a finding in words: each paragraph with its quote, then the heading under which something is missing."""
    parts = ['paragraph %d, "%s"' % (c["paragraph"], c["quote"]) for c in finding["cites"]]
    if finding["heading"] != "-":
        parts.append('under the heading "%s"' % finding["heading"])
    text = "; ".join(parts)
    return text[:1].upper() + text[1:]


def summary_lines(read, findings, dropped):
    """The system's sentences, the count of each sort, the first finding to fix, what was dropped, and who decides."""
    added = read["added_by_the_company"]
    out = [added["sentence"]] + [t["sentence"] for t in added["tables"]]
    count = [len([f for f in findings if f["sort"] == s]) for s in SORTS]
    out.append("Findings: %d must fix, %d should fix and %d for the author to consider." % tuple(count))
    if not count[0]:
        out.append(NO_MUST)
    if findings and findings[0]["sort"] != SORTS[2]:
        first = findings[0]
        out.append("First to fix: finding 1, %s." % ("at paragraph %d" % place(read, first) if first["cites"]
                                                      else 'under the heading "%s"' % first["heading"]))
    if dropped:
        out.append("Dropped, as not held to the document: %d %s (%s)."
                   % (len(dropped), "finding" if len(dropped) == 1 else "findings",
                      "; ".join("%s: %s" % (d["reader"], d["why"]) for d in dropped)))
    out.append(DECIDES)
    return [_plain(x) for x in out]


def save_body(read, answers, asked_for=""):
    """The fields of the save, each given to the Tool step as its own argument."""
    read = checked_read(read, asked_for)
    findings, dropped = joined_findings(read, answers)
    return {"document_id": read["id"], "findings": findings, "proposal": proposal(findings),
            "summary": "\n".join(summary_lines(read, findings, dropped)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the findings, the proposal and the summary that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if any(draft.get(k) != body[k] for k in ("findings", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved findings on %s, version %s, are not the findings that were built. No reply was "
                             "written. Read the drafts saved on it before relying on any of them." % (read["id"], draft["version"]))
        return SAVED % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The office system did not say that the findings on %s were saved. No reply was written. %s"
                     % (read["id"], _plain(saved.get("detail", saved.get("message", ""))) if isinstance(saved, dict) else ""))


def render_reply(read, answers, saved):
    """The reply in the shape the instructions set: the summary, the table of findings, the proposal."""
    read, saved = checked_read(read), _loaded(saved)
    body = save_body(read, answers)
    out = ["Summary"] + body["summary"].split("\n") + [saved_line(read, saved, body), "", HEADING, ""]
    if body["findings"]:
        out += [COLUMNS, RULE_LINE]
        out += ["| %d | %s | %s | %s | %s |" % (n, f["sort"], "; ".join(f["readers"]), _plain(where(f)), _plain(f["finding"]))
                for n, f in enumerate(body["findings"], start=1)]
    else:
        out.append(NO_ROWS)
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                                  prints the question for the readers
    # python step.py read.json a1.json a2.json a3.json a4.json  prints the body of the save
    # python step.py "Give document DOC-0000 a second reading."  prints the document id
    if len(sys.argv) in (2, 6) and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 2:
            print(question(read))
        else:
            answers = [open(a, encoding="utf-8").read() for a in sys.argv[2:]]
            print(json.dumps(save_body(read, answers), indent=1, ensure_ascii=False))
    else:
        print(find_document(" ".join(sys.argv[1:])))
