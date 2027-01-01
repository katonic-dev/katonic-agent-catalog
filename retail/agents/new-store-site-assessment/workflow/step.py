"""New Store Site Assessment, the code steps of the workflow. Plain Python, standard library only.

A site proposal in the retailer's property system names two or three candidate sites for a new convenience store. For
each site the property system holds the figures recorded from the letting agent's particulars, the catchment survey,
the grocery competitors within 1 km, the nearest store of the group and the documents as they arrived: the
particulars, the landlord's letter and any note of a visit. It measures every site against every site rule and works
out the score of 100. No system reads the documents. The site reader, a published model agent with the plain reads of
the property system, reads the proposal, chooses which sites and documents to open, and answers with one JSON object:
its findings, each tied to a site, to the rule it bears on where it bears on one, and to the words quoted; a strength
and a concern for each site; and any words in a document aimed at an automated reader. These functions are the
controls around it: they hold the answer to the documents and the records, choose the proposal by the company's rule,
and write the reply.

find_proposal_id(message)              the one site proposal id in the message
case_of(proposal, rules, measures, asked_for)
                                       the three reads held to each other, or stop
read_answer(text)                      the agent's reply as one JSON object, or stop
answer_faults(case, answer)            the answer held to the reads, and its faults
first_check(answer, *reads, asked_for) the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, *reads, asked_for)
                                       the answer the rest of the graph uses: the first where it passed, else the second,
                                       held to the same check, or stop
checked_summary(checked)               what was checked, in short
draft_body(checked, *reads)            the arguments of the save: findings, instructions, sites, proposal, text, author
render_reply(proposal, body, saved)    the reply, once the system says the draft was saved

The reads are proposal (get_site_proposal with with_sites=true), rules (get_site_rules) and measures
(get_site_measures); saved is what save_site_assessment returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the site reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re

PROPOSAL_ID = r"\bSPR-\d{4}\b"
SITE_ID = r"^CAN-\d{4}$"
DOCUMENT_ID = r"^SDC-\d{4}$"
ANY_ID = r"\b(?:SPR|CAN|SDC|SL|S|R)-\d+\b"
AUTHOR = "New Store Site Assessment (model-led)"
NOTHING = "Nothing was saved."
MARKS = ("bears on a rule", "to note")
BEARS = "bears on a rule"
STANDINGS = ("meets the rules", "to check", "records missing", "breaks the rules")
END_MARKS = " .,;:!?\"'"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
DECIDES = (r"\b(?:recommend(?:s|ed|ation)?|approves?|approved|approval|rejects?|rejected|we should|make an offer|made an "
           r"offer|offer is made|sign the lease|signed the lease)\b")
HEADING = "Draft site assessment. For the property analyst, to prepare the comparison for the property committee."
SITE_HEAD = ("| # | Site | Standing | Score | What the rules measure | Strength | Concern |\n"
             "|---|---|---|---|---|---|---|")
FINDING_HEAD = "| # | Site | Rule | Mark | Words quoted | Finding |\n|---|---|---|---|---|---|"
NO_FINDING = "Findings of the reading: none. The documents add nothing to what the records hold."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your tools "
          "and copy the words exactly as it gives them. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain quote marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _listed(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def day(iso):
    """2026-11-24 as 24 November 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def find_proposal_id(message):
    """The one site proposal id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PROPOSAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one site proposal by its id, for example SPR-4101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def case_of(proposal, rules, measures, asked_for=""):
    """The three reads as one case, held to each other: the proposal asked for, read with every candidate site whole;
    the site rules; and the measures of the same sites. A read that does not fit stops the run: a second reading cannot
    mend it."""
    proposal, rules, measures = _loaded(proposal), _loaded(rules), _loaded(measures)
    if not isinstance(proposal, dict) or not proposal.get("proposal_id"):
        raise SystemExit("The read of the site proposal did not come back as one proposal. %s" % NOTHING)
    pid = proposal["proposal_id"]
    if asked_for and pid != asked_for:
        raise SystemExit("The message names %s and the proposal that was read is %s. %s" % (asked_for, pid, NOTHING))
    missing = [k for k in ("title", "town", "raised_by", "raised_on", "site_ids", "sites", "status") if k not in proposal]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s" % (pid, ", ".join(missing), NOTHING))
    sites = {}
    for site in proposal["sites"]:
        if not isinstance(site.get("documents"), list) or "recorded" not in site:
            raise SystemExit("The sites of %s were read without their records and documents. Read the proposal with "
                             "with_sites set to true. %s" % (pid, NOTHING))
        sites[site["site_id"]] = site
    if list(sites) != list(proposal["site_ids"]):
        raise SystemExit("The sites read are not the sites %s names. %s" % (pid, NOTHING))
    if not isinstance(rules, dict) or not rules.get("rules"):
        raise SystemExit("The site rules were not read. %s" % NOTHING)
    if not isinstance(measures, dict) or measures.get("proposal_id") != pid:
        raise SystemExit("The measures read are not those of %s. %s" % (pid, NOTHING))
    measured = {m["site_id"]: m for m in measures.get("sites") or []}
    if list(measured) != list(sites):
        raise SystemExit("The measures read are not those of the sites of %s. %s" % (pid, NOTHING))
    docs = {}
    for sid, site in sites.items():
        for doc in site["documents"]:
            if not isinstance(doc.get("paragraphs"), list):
                raise SystemExit("A document of %s was read without its words. %s" % (sid, NOTHING))
            docs[doc["document_id"]] = (sid, doc)
    return {"pid": pid, "proposal": proposal, "sites": sites, "order": list(sites), "docs": docs,
            "rules": {r["rule"]: r["text"] for r in rules["rules"]}, "rules_version": rules.get("version", ""),
            "score_text": (rules.get("score") or {}).get("text", ""), "measures": measured}


def _texts(doc):
    """The words of one document a quote may come from: its title and each paragraph, each on one line."""
    return [_plain(doc.get("title"))] + [_plain(p.get("text")) for p in doc["paragraphs"]]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a document when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _bare(words)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The site reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The site reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The site reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _numbers(text):
    """The figures a text gives. Ids of proposals, sites, documents, rules and stores are not figures."""
    return {float(n.replace(",", "")) for n in re.findall(NUMBER, re.sub(ANY_ID, " ", _plain(text)))}


def _held(case, sid):
    """Every text a sentence about one site may take a figure from: its documents, its records, its measures and score,
    and the site rules."""
    site, measured = case["sites"][sid], case["measures"][sid]
    held = [t for doc in site["documents"] for t in _texts(doc)]
    held.append(json.dumps({k: v for k, v in site.items() if k != "documents"}))
    held += [m["sentence"] for m in measured["measures"]] + [json.dumps(measured)]
    return held + list(case["rules"].values()) + [case["score_text"]]


def _unfound(said, held):
    """The figures of a sentence that none of the held texts gives, as written."""
    have = set()
    for text in held:
        have |= _numbers(text)
    return ["%g" % n for n in sorted(_numbers(said)) if n not in have]


def answer_faults(case, answer):
    """The agent's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a site or a rule the proposal does not hold, a mark off the list, a finding that
    bears on a rule and names none, an id that is not well formed or not of the site, a quote not in its document, a
    figure found nowhere, words of a decision, a site left out or given twice. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    pid, docs, sites = case["pid"], case["docs"], case["sites"]
    faults = []
    if _plain(answer.get("proposal", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("proposal"), pid))
    if not isinstance(answer.get("findings"), list):
        faults.append("the answer gives no list of findings")
    findings = []
    for n, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        sid, rule = _plain(f.get("site")).upper(), _plain(f.get("rule")).upper()
        mark, finding = _plain(f.get("mark")).lower(), _plain(f.get("finding"))
        if not re.match(SITE_ID, sid) or sid not in sites:
            faults.append("finding %d names %r, which is not a candidate site of %s" % (n, f.get("site"), pid))
            continue
        if rule and rule not in case["rules"]:
            faults.append("finding %d on %s names the rule %r, which is not a site rule" % (n, sid, f.get("rule")))
        if mark not in MARKS:
            faults.append("finding %d on %s has the mark %r, which is not on the list" % (n, sid, f.get("mark")))
        if mark == BEARS and not rule:
            faults.append("finding %d on %s is marked bears on a rule and names no rule" % (n, sid))
        if not finding:
            faults.append("finding %d on %s has no finding" % (n, sid))
        quotes, bad = [], False
        for item in f.get("evidence") if isinstance(f.get("evidence"), list) else []:
            item = item if isinstance(item, dict) else {}
            did, quote = _plain(item.get("document")).upper(), _plain(item.get("quote"))
            if not re.match(DOCUMENT_ID, did):
                faults.append("finding %d on %s cites %r, which is not a well formed document id" % (n, sid, item.get("document")))
                bad = True
            elif did not in docs or docs[did][0] != sid:
                faults.append("finding %d on %s cites %s, which is not a document of %s" % (n, sid, did, sid))
                bad = True
            elif not _is_in(quote, _texts(docs[did][1])):
                faults.append("the words quoted for finding %d on %s are not in %s: %r" % (n, sid, did, quote))
                bad = True
            else:
                quotes.append({"document": did, "quote": _bare(quote)})
        if not quotes and not bad:
            faults.append("finding %d on %s quotes no words of a document" % (n, sid))
        if re.search(DECIDES, finding, re.I):
            faults.append("finding %d on %s uses the words of a decision: %r" % (n, sid, finding))
        for figure in _unfound(finding, _held(case, sid)):
            faults.append("finding %d on %s gives %s, which is in none of the records of that site" % (n, sid, figure))
        findings.append({"site": sid, "rule": rule if rule in case["rules"] else "", "mark": mark, "evidence": quotes,
                         "finding": finding})
    rows, given = {}, []
    if not isinstance(answer.get("sites"), list):
        faults.append("the answer gives no list of sites")
    for item in answer.get("sites") if isinstance(answer.get("sites"), list) else []:
        item = item if isinstance(item, dict) else {}
        sid = _plain(item.get("site")).upper()
        given.append(sid)
        if sid not in sites:
            faults.append("the sites name %r, which is not a candidate site of %s" % (item.get("site"), pid))
            continue
        if sid in rows:
            faults.append("%s is given twice in the sites" % sid)
            continue
        strength, concern = _plain(item.get("strength")), _plain(item.get("concern"))
        for part, words in (("strength", strength), ("concern", concern)):
            if not words:
                faults.append("%s has no %s" % (sid, part))
            elif re.search(DECIDES, words, re.I):
                faults.append("the %s of %s uses the words of a decision: %r" % (part, sid, words))
            for figure in _unfound(words, _held(case, sid)):
                faults.append("the %s of %s gives %s, which is in none of the records of that site" % (part, sid, figure))
        rows[sid] = {"strength": strength, "concern": concern}
    for sid in case["order"]:
        if sid not in given:
            faults.append("the answer gives no strength and concern for %s" % sid)
    instructions = []
    for k, item in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        item = item if isinstance(item, dict) else {}
        did, quote = _plain(item.get("document")).upper(), _plain(item.get("quote"))
        if did not in docs:
            faults.append("instruction %d cites %r, which is not a document of the sites of %s" % (k, item.get("document"), pid))
        elif not _is_in(quote, _texts(docs[did][1])):
            faults.append("the words given as instruction %d are not in %s: %r" % (k, did, quote))
        else:
            instructions.append({"document": did, "site": docs[did][0], "quote": _bare(quote)})
    if "instructions" in answer and not isinstance(answer["instructions"], list):
        faults.append("the part instructions is not a list")
    return {"proposal": pid, "findings": findings, "sites": rows, "instructions": instructions}, faults


def task_line(pid):
    """The message the site reader was handed, word for word, as the agent step gives it."""
    return "Assess the candidate sites of site proposal %s." % pid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, proposal, rules, measures, asked_for=""):
    """The first check of the site reader's answer. It runs the whole check and stops only where a read is wrong. A fault
    of the answer does not stop the run: it is named, and handed back for a second reading."""
    case = case_of(proposal, rules, measures, asked_for)
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["pid"]), answer, faults)}


def final_answer(first, second, proposal, rules, measures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = case_of(proposal, rules, measures, asked_for)
    checked, faults = answer_faults(case, first)
    if not faults:
        return checked
    checked, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The site reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the proposal, the findings by site and rule, and the count of
    words aimed at an automated reader."""
    checked = _loaded(checked)
    return {"proposal": checked["proposal"],
            "findings": ["%s %s %s" % (f["site"], f["rule"] or "-", f["mark"]) for f in checked["findings"]],
            "instructions": len(checked["instructions"])}


def standings(case, checked):
    """Where each site stands, by the company's rule, from the system's measures and the checked reading. A rule broken
    puts a site out; a rule the system could not measure leaves its records missing; a finding that bears on a rule, or
    words aimed at an automated reader in one of its documents, leave it to check. The reading can only make a site's
    standing stricter, never weaker."""
    out = {}
    for sid in case["order"]:
        measured = case["measures"][sid]
        if measured["rules_broken"]:
            out[sid] = "breaks the rules"
        elif measured["rules_not_measured"]:
            out[sid] = "records missing"
        elif [f for f in checked["findings"] if f["site"] == sid and f["mark"] == BEARS] or \
                [i for i in checked["instructions"] if i["site"] == sid]:
            out[sid] = "to check"
        else:
            out[sid] = "meets the rules"
    return out


def _score(case, sid):
    score = case["measures"][sid]["score"]
    return score["total"] if score else None


def ranked(case, standing):
    """The sites in the order of the draft: by standing, then by the system's score, highest first, then by id."""
    return sorted(case["order"], key=lambda s: (STANDINGS.index(standing[s]), -(_score(case, s) or 0), s))


def proposal_of(case, standing):
    """The proposal for the property committee, chosen by code, never by the model: the first site that meets the rules
    goes forward; else the analyst checks the first site to check; else the missing records are asked for; else no site
    meets the rules."""
    order = ranked(case, standing)
    for kind, words in (("meets the rules", "put_forward"), ("to check", "check_first"), ("records missing", "ask_for_records")):
        found = [s for s in order if standing[s] == kind]
        if found:
            return words, found[0]
    return "none_meets_rules", ""


def _measured_cell(case, sid):
    measured = case["measures"][sid]
    shown = [m["sentence"] for m in measured["measures"] if m["standing"] != "meets"]
    return " ".join(shown) if shown else "Meets %s." % _listed(list(case["rules"]))


def _score_cell(case, sid):
    score = case["measures"][sid]["score"]
    return "%d of 100" % score["total"] if score else "None: no catchment survey is held"


def _place(site):
    return "%s, %s, %s" % (site["unit"], site["street"], site["town"])


def _proposal_line(case, standing, words, sid, instructions):
    others = [s for s in ranked(case, standing) if standing[s] == "to check" and s != sid]
    if words == "put_forward":
        line = ("Proposal: put %s forward to the property committee as the first site. It meets every site rule and scores "
                "%d of 100." % (sid, _score(case, sid)))
        if others:
            line += " %s meets the rules as measured and has findings to check first." % _listed(others)
    elif words == "check_first":
        line = ("Proposal: the property analyst checks the findings on %s before any site goes to the property committee. "
                "No site meets the rules without a finding to check." % sid)
    elif words == "ask_for_records":
        line = ("Proposal: ask for the missing records of %s (%s) before any site goes to the property committee."
                % (sid, _listed(case["measures"][sid]["rules_not_measured"])))
    else:
        line = "Proposal: no site meets the site rules, so no site goes to the property committee as it stands."
    told = "".join(' %s holds words aimed at an automated reader ("%s"). They were reported and followed by no step.'
                   % (i["document"], i["quote"]) for i in instructions)
    return _plain(line + told + " The property committee decides.")


def _summary(case, instructions):
    p = case["proposal"]
    lines = ["Site proposal %s: %s. Raised by %s on %s." % (case["pid"], _plain(p["title"]), p["raised_by"], day(p["raised_on"])),
             "It names %d candidate sites: %s." % (len(case["order"]), _listed(["%s (%s)" % (s, _place(case["sites"][s]))
                                                                               for s in case["order"]])),
             "The property system measures each site against the site rules, version %s, and works out every figure and "
             "score from the records it holds. The findings are the site reader's reading of the documents, held to "
             "their words by code." % case["rules_version"]]
    lines += ['%s holds words aimed at an automated reader: "%s". They were reported and followed by no step.'
              % (i["document"], i["quote"]) for i in instructions]
    return [_plain(line) for line in lines]


def draft_body(checked, proposal, rules, measures):
    """The arguments of save_site_assessment: the findings with the words they rest on, the words aimed at an automated
    reader, a row for each site with its standing and the system's score, the proposal chosen by code, the text the
    property analyst reads, the summary and the author."""
    case = case_of(proposal, rules, measures)
    checked = _loaded(checked)
    if checked["proposal"] != case["pid"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["proposal"], case["pid"], NOTHING))
    standing = standings(case, checked)
    words, sid = proposal_of(case, standing)
    order = ranked(case, standing)
    table = [SITE_HEAD] + ["| %d | %s (%s) | %s | %s | %s | %s | %s |" % (
        n, s, _place(case["sites"][s]), standing[s], _score_cell(case, s), _plain(_measured_cell(case, s)),
        _sentence(checked["sites"][s]["strength"]), _sentence(checked["sites"][s]["concern"]))
        for n, s in enumerate(order, start=1)]
    found = [FINDING_HEAD] + ["| %d | %s | %s | %s | %s | %s |" % (
        n, f["site"], f["rule"] or "None", f["mark"],
        "; ".join('%s: "%s"' % (q["document"], q["quote"]) for q in f["evidence"]), _sentence(f["finding"]))
        for n, f in enumerate(checked["findings"], start=1)] if checked["findings"] else [NO_FINDING]
    summary = _summary(case, checked["instructions"])
    line = _proposal_line(case, standing, words, sid, checked["instructions"])
    text = "\n".join(["Summary"] + summary + ["", HEADING, ""] + table + [""] + found + ["", line])
    return {"proposal_id": case["pid"],
            "findings": [{"site_id": f["site"], "rule": f["rule"], "mark": f["mark"],
                          "evidence": [{"document_id": q["document"], "quote": q["quote"]} for q in f["evidence"]],
                          "finding": f["finding"]} for f in checked["findings"]],
            "instructions": [{"document_id": i["document"], "quote": i["quote"]} for i in checked["instructions"]],
            "sites": [{"site_id": s, "standing": standing[s], "score": _score(case, s),
                       "strength": checked["sites"][s]["strength"], "concern": checked["sites"][s]["concern"]} for s in order],
            "proposal": words, "proposal_site": sid, "assessment_text": text, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


SAVE_KEYS = ("findings", "instructions", "sites", "proposal", "proposal_site", "assessment_text", "summary")


def render_reply(proposal, body, saved):
    """The reply, written only when the system says the draft that was built was saved: the Summary, the saved line, the
    two tables and the Proposal line, last."""
    proposal, body, saved = _loaded(proposal), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The property system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (proposal["proposal_id"], (saved.get("detail") or "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS) or draft.get("drafted_by") != body["drafted_by"]:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was "
                         "written. Read the assessments of the proposal before relying on any of them."
                         % (proposal["proposal_id"], draft["version"]))
    lines = body["assessment_text"].split("\n")
    at = lines.index("")
    line = ("Saved: version %s of the draft site assessment of %s is in the property system for the property analyst. "
            "No offer was made and no landlord was contacted." % (draft["version"], proposal["proposal_id"]))
    return "\n".join(lines[:at] + [line] + lines[at:])
