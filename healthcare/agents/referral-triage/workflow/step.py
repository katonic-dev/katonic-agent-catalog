"""Referral Triage, the code steps of the workflow. Plain Python, standard library only.

The organisation's access system already does the whole of this job but the writing. One read of a referral's triage
gives the referral as received (the urgency on the form and any urgency in the letter kept apart, each item attached, the
letter) and what the system worked out: the patient with the cover on the received date and any flag, the referrer, each
statement of the urgency with the record that gives it, the service table's row, the patient's other referrals, the
appointments booked, and one measure for each referral criterion RC-1 to RC-9 with its title, a standing in the words of
the marks, a sentence, a source and the facts. So code writes every row of the triage and every line of its Summary from
those fields and sentences, and the workflow has no model step: the urgency in the letter is a field of the read, the
letter's other words raise nothing and are judged by no step, and every standing is the system's.

find_referral(message)          the one referral id the message names, such as REF-6101
checked_read(case, asked)       holds the read to the referral asked for and to the parts the triage is written from, or stops
triage_rows(case)               the rows of the table: one for each criterion, RC-1 to RC-9, in order
save_body(case)                 the body of save_referral_triage: the referral id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_referral_triage returns and saved what save_referral_triage returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REFERRAL = r"(?i)\bREF-\d+\b"
AUTHOR = "Referral Triage (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("met", "not met", "disagree", "rules silent", "does not apply", "flag on record")
CRITERIA = ("RC-1", "RC-2", "RC-3", "RC-4", "RC-5", "RC-6", "RC-7", "RC-8", "RC-9")
ALLOWED = {"RC-1": ("met", "not met"), "RC-2": ("met", "not met"), "RC-3": ("met", "not met", "rules silent"), "RC-4": ("met", "not met", "rules silent"), "RC-5": ("met", "not met", "disagree"), "RC-6": ("met", "not met", "rules silent", "does not apply"), "RC-7": ("met", "not met", "rules silent"), "RC-8": ("met", "not met"), "RC-9": ("flag on record", "does not apply")}
OPEN_MARKS = ("not met", "disagree", "rules silent")
BACK_ONLY = ("RC-4", "RC-5")
TWO_WEEK = "two week"
SILENT = "for the referral coordinator, the rules do not cover it"
DISAGREE = "for the referral coordinator, the records disagree"
BOOKING = "for the referral coordinator, a two week booking is due"
BACK = "back to the referrer for information"
NOT_MET = "for the referral coordinator, a criterion not met"
ALL_MET = "for the clinician to grade, every criterion met"
READ_KEYS = ("id", "patient_id", "service", "urgency_on_the_form", "urgency_in_the_letter", "referrer_organisation_id", "referring_practitioner", "referred_from", "status", "added_by_the_organisation")
WORKED_KEYS = ("received_written_out", "patient", "referrer", "urgency_statements", "criterion_measures", "standing_by_criterion")
MEASURE_KEYS = ("criterion", "title", "standing", "sentence", "source")
EVERY_ONE_MET = "Every criterion that applies is met."
DECIDES = "The clinician grades the referral and accepts it or returns it to the referrer, and the referral coordinator books the first appointment."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_referral(message):
    """The one referral id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (referral_id: REF-6101 or referral_id REF-6101), in the form as JSON ({"referral_id": "REF-6101"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for referral in re.findall(REFERRAL, str(message or "")):
        referral = referral.upper()
        if referral not in found:
            found.append(referral)
    if not found:
        raise SystemExit("The message names no referral. Give the referral's id, for example REF-6101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one referral, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_organisation"]["criterion_measures"]


def _standing(case, criterion):
    return [m["standing"] for m in _measures(case) if m["criterion"] == criterion][0]


def checked_read(case, asked=""):
    """The read of the referral's triage, held to the referral asked for and to the parts the triage is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the referral did not come back as one referral triage. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the referral that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_organisation"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if case.get("decision"):
        raise SystemExit("%s %s" % (_plain(worked.get("decision_sentence") or "%s is decided." % case["id"]), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["criterion"] not in ALLOWED:
            faults.append('a measure has the criterion "%s", which is not one of RC-1 to RC-9' % m["criterion"])
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["criterion"], m["standing"], ", ".join(MARKS)))
        elif m["standing"] not in ALLOWED[m["criterion"]]:
            faults.append('%s has the standing "%s", which that criterion does not give' % (m["criterion"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["criterion"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    criteria = [m["criterion"] for m in _measures(case)]
    if criteria != list(CRITERIA):
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the criteria are RC-1 to RC-9, "
                         "each once, in order. %s" % (case["id"], "; ".join(criteria) or "none", NOTHING))
    if worked["standing_by_criterion"] != {m["criterion"]: m["standing"] for m in _measures(case)}:
        faults.append("the standings by criterion are not the standings of the measures")
    patient = worked["patient"] or {}
    if bool(patient.get("flag_kind")) != (_standing(case, "RC-9") == "flag on record"):
        faults.append("RC-9 is %s and the register %s" % (_standing(case, "RC-9"),
                                                          "flags %s" % patient.get("id") if patient.get("flag_kind") else "flags no one"))
    said = [s.get("urgency") for s in worked["urgency_statements"]]
    if _standing(case, "RC-5") == "disagree" and len(set(said)) < 2:
        faults.append("RC-5 is %s and the statements of the urgency are %s" % (_standing(case, "RC-5"), "; ".join(map(str, said))))
    if (_standing(case, "RC-6") == "does not apply") != (TWO_WEEK not in said):
        faults.append("RC-6 is %s and the statements of the urgency are %s" % (_standing(case, "RC-6"), "; ".join(map(str, said))))
    if [s.get("urgency") for s in worked["urgency_statements"][:1]] != [case["urgency_on_the_form"]]:
        faults.append("the first statement of the urgency is not the referral form's")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Step 9 of the instructions: the first of the six that holds. does not apply and flag on record change nothing."""
    standings = [m["standing"] for m in _measures(case)]
    if "rules silent" in standings:
        return SILENT
    if "disagree" in standings:
        return DISAGREE
    if _standing(case, "RC-6") == "not met":
        return BOOKING
    not_met = [m["criterion"] for m in _measures(case) if m["standing"] == "not met"]
    if not_met and all(c in BACK_ONLY for c in not_met):
        return BACK
    if not_met:
        return NOT_MET
    return ALL_MET


def triage_rows(case):
    """One row for each criterion, RC-1 to RC-9, in order. The criterion is its id and title, what the referral shows
    is the system's sentence whole, the source is the system's and the mark is the system's standing."""
    return [{"criterion": _plain("%s %s" % (m["criterion"], m["title"])), "what_the_referral_shows": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def _urgency(case):
    """The urgency as each record states it, each after the record that gives it."""
    return _and(["%s by %s" % (s["urgency"], s["record"]) for s in case["added_by_the_organisation"]["urgency_statements"]])


def _referrer(case):
    referrer = case["added_by_the_organisation"]["referrer"]
    org = referrer.get("organisation")
    if org:
        return "from %s %s, %s" % (org["id"], org["name"], referrer.get("practitioner"))
    sent = ", sent from %s" % case["referred_from"] if case["referred_from"] else ""
    return "from %s%s" % (referrer.get("practitioner"), sent)


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_organisation"]
    patient = worked["patient"] or {"id": case["patient_id"], "name": "whom the register does not hold"}
    lines = ["%s: %s %s; %s; %s; received %s; %s; status: %s." % (
        case["id"], patient["id"], patient["name"], case["service"], _urgency(case), worked["received_written_out"],
        _referrer(case), case["status"])]
    said = ["%s %s: %s" % (m["criterion"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else EVERY_ONE_MET)
    if patient.get("flag_kind"):
        lines.append("Flagged patient: %s %s, %s: %s. The flag does not change the urgency, the other criteria or the proposal."
                     % (patient["id"], patient["name"], patient["flag_kind"], patient.get("flag_reason")))
    settle = ["%s, where the referral form and the referral letter state the urgency differently" % m["criterion"]
              for m in _measures(case) if m["standing"] == "disagree"]
    settle += ["%s, where the criteria hold nothing for the case" % m["criterion"] for m in _measures(case)
               if m["standing"] == "rules silent"]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_referral_triage, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"referral_id": case["id"], "rows": triage_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The access system did not say that the triage of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages saved on the referral before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the triage is saved as a draft. The referral and its urgency are unchanged." % draft["version"],
        "", "Draft referral triage. For the referral coordinator. Not issued.", "",
        "| # | Criterion | What the referral shows | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["criterion"], r["what_the_referral_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                prints the body of the save
    # python step.py "Triage referral REF-6101."   prints the referral id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_referral(" ".join(sys.argv[1:])))
