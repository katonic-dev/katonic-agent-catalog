"""Fraud Detection, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The investigations system measures every indicator and says whether it is met, counts
the claimant's earlier claims, and says who only shares the claimant's name. The chat form's instructions tell the
model never to change a mark and never to count. So nothing is left for a model to judge. The code here does the rest:

find_claim_id(message)                          the one claim id in the message
check_claim(claim, asked_for)                   stops unless the claim that was read waits for the fraud check
checked(claim, measurement, earlier)            holds the measurement and the earlier claims to the claim, or stops
save_body(claim, measurement, earlier)          the body of save_fraud_referral
render_reply(claim, measurement, earlier, saved)   the reply, in the shape the chat form's instructions set

claim is what get_claim_for_checking returns, measurement what run_fraud_indicators returns, earlier what
get_parties_earlier_claims returns and saved what save_fraud_referral returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
WAITING = "new"                                     # the status of a claim that waits for the fraud check
UNITS = {"days": "day", "earlier claims": "earlier claim", "claims": "claim",
         "unrelated claimants": "unrelated claimant", "percent": "percent"}   # the system's units, and each for a count of 1
EARLIER = "earlier claims"                          # the unit of the indicator on the claimant's earlier claims
THRESHOLD = r"The threshold is ([^:.]+): (met|not met)\."
REFER, NO_REFERRAL = "refer_to_the_investigations_desk", "no_referral_continue_handling"
NOT_WRITTEN = (r"\b(?:fraudsters?|suspects?|suspected|suspicious|suspicion|red flags?|fraudulent|committed fraud|"
               r"dishonest|guilty|accomplices?|collud\w*|collusion|staged|deliberate\w*|money mule|serial claimant|"
               r"lied|liar|should be declined|has been declined|is declined)\b")   # words this form never writes or saves
AUTHOR = "Fraud Detection (workflow form)"
NOTHING = "Nothing was measured or saved."
NOT_SAVED = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-6207. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def claimant_of(claim):
    """The claimant's own record among the parties of the claim, or nothing."""
    return next((p for p in claim.get("parties") or [] if isinstance(p, dict) and p.get("party_id")
                 and p.get("party_id") == claim.get("claimant_party_id")), None)


def check_claim(claim, asked_for=""):
    """Stop unless the claim that was read is the one asked for and waits for the fraud check. Returns its id."""
    claim = _loaded(claim)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    if claim.get("status") != WAITING:
        referral = claim.get("referral") or {}
        by = ", by %s, on %s" % (referral["referred_by"], long_date(referral["referred_on"])) \
            if referral.get("referred_by") and referral.get("referred_on") else ""
        raise SystemExit("%s is not waiting for the fraud check: it is %s%s. %s"
                         % (claim_id, claim.get("status_in_words") or "in a state the system does not name", by, NOTHING))
    me = claimant_of(claim)
    if not me or not me.get("date_of_birth") or not claim.get("loss_date") or not claim.get("claimant"):
        raise SystemExit("Claim %s does not give its claimant with a date of birth, or its date of loss. %s" % (claim_id, NOTHING))
    return claim_id


def against(row):
    """The measured value with its unit, the word against, and the threshold in the words of the system's sentence."""
    measured, unit = row["measured"], row["unit"]
    value = "%.1f percent" % measured if unit == "percent" else "%d %s" % (measured, UNITS[unit] if measured == 1 else unit)
    return "%s against %s" % (value, re.findall(THRESHOLD, row["sentence"])[0][0])


def not_written(texts):
    """Every word in the texts that this form never writes, in lower case."""
    return sorted({found.lower() for text in texts for found in re.findall(NOT_WRITTEN, str(text), re.I)})


def checked(claim, measurement, earlier, asked_for=""):
    """Hold the measurement and the read of earlier claims to the claim they belong to. Returns what the save and the
    reply are built from. Any fault stops the run before anything is saved. Nothing is measured here: a count is made
    only to compare it with the count the system gives."""
    claim, measurement, earlier = _loaded(claim), _loaded(measurement), _loaded(earlier)
    claim_id = check_claim(claim, asked_for)
    me = claimant_of(claim)
    faults, rows, texts = [], [], []

    given = measurement.get("indicators") if isinstance(measurement, dict) else None
    if not isinstance(given, list) or not given or measurement.get("claim_id") != claim_id:
        raise SystemExit("The measurement of the indicators did not come for claim %s, so no indicator was set out. %s" % (claim_id, NOT_SAVED))
    ids = [row.get("indicator_id") if isinstance(row, dict) else None for row in given]
    if not all(isinstance(i, str) and i for i in ids) or len(ids) != len(set(ids)):
        faults.append("the measurement does not give each indicator once with its id")
        given = []
    for row in given:
        fid, sentence = row["indicator_id"], row.get("sentence")
        said = re.findall(THRESHOLD, sentence) if isinstance(sentence, str) else []
        if not isinstance(row.get("met"), bool):
            faults.append("indicator %s is not given as met or not met" % fid)
        elif not _number(row.get("measured")) or not _number(row.get("threshold")) or not row.get("name"):
            faults.append("indicator %s has no name, no measured value or no threshold" % fid)
        elif row.get("unit") not in UNITS:
            faults.append('indicator %s has the unit "%s", which is not one of: %s' % (fid, row.get("unit"), ", ".join(UNITS)))
        elif len(said) != 1 or "%g" % row["threshold"] not in re.findall(r"\d+(?:\.\d+)?", said[0][0]):
            faults.append("the sentence on indicator %s does not give its threshold" % fid)
        elif said[0][1] != ("met" if row["met"] else "not met"):
            faults.append("the sentence on indicator %s says %s and its mark says %s" % (fid, said[0][1], "met" if row["met"] else "not met"))
        else:
            rows.append({"indicator_id": fid, "name": row["name"], "against": against(row), "sentence": sentence, "met": row["met"],
                         "measured": row["measured"], "unit": row["unit"]})
            texts += [row["name"], sentence]
    met = [row["indicator_id"] for row in given if row.get("met") is True]
    if given and measurement.get("indicators_met") != met:
        faults.append("the indicators the measurement lists as met are not the indicators it marks met")

    people = earlier.get("parties") if isinstance(earlier, dict) else None
    if not isinstance(people, list) or earlier.get("claim_id") != claim_id:
        raise SystemExit("The earlier claims of the parties did not come for claim %s, so nothing was set out. %s" % (claim_id, NOT_SAVED))
    mine = [p for p in people if isinstance(p, dict) and p.get("role_on_this_claim") == "claimant"]
    outside, namesakes, claimant_sentence = [], [], ""
    if len(mine) != 1 or mine[0].get("party_id") != me["party_id"] or mine[0].get("date_of_birth") != me["date_of_birth"]:
        faults.append("the read of earlier claims does not give the claimant of the claim, %s, once" % me["party_id"])
    else:
        entry = mine[0]
        own = [c for c in entry.get("earlier_claims") or [] if isinstance(c, dict) and c.get("role_of_the_party") == "claimant"]
        recent = [c for c in own if c.get("loss_in_the_24_months_before_this_loss") is True]
        claimant_sentence = entry.get("sentence")
        if not isinstance(claimant_sentence, str) or not claimant_sentence.strip() or \
                entry.get("earlier_claims_as_claimant") != len(own) or \
                entry.get("earlier_claims_as_claimant_in_the_24_months_before_this_loss") != len(recent) or \
                not all(c.get("claim_id") and c.get("loss_date") and isinstance(c.get("loss_in_the_24_months_before_this_loss"), bool) for c in own):
            faults.append("the counts of the claimant's earlier claims are not the claims the read lists")
        for row in rows:
            if row["unit"] == EARLIER and row["measured"] != len(recent):
                faults.append("indicator %s measures %s earlier claims and the read of earlier claims gives %d in the 24 months"
                              % (row["indicator_id"], row["measured"], len(recent)))
        outside = [(c["claim_id"], c["loss_date"]) for c in own if c.get("loss_in_the_24_months_before_this_loss") is False
                   and c.get("claim_id") and c.get("loss_date")]
        texts.append(claimant_sentence)
    for other in earlier.get("other_people_with_the_claimants_name") or []:
        if not isinstance(other, dict) or not other.get("party_id") or not other.get("date_of_birth") or not other.get("sentence"):
            faults.append("a person with the claimant's name is listed without an id, a date of birth or a sentence")
        elif other["party_id"] == me["party_id"] or other["date_of_birth"] == me["date_of_birth"] or other.get("the_same_person") is not False:
            faults.append("%s is listed as another person and is not shown to be one: the dates of birth do not differ" % other["party_id"])
        else:
            namesakes.append({"party_id": other["party_id"], "date_of_birth": other["date_of_birth"], "sentence": other["sentence"]})
            texts.append(other["sentence"])
    texts += [claim.get("claimant"), claim.get("claim_type_label")]
    words = not_written(texts)
    if words:
        faults.append("the system's text holds words this form never writes about a claim or a person (%s)" % ", ".join(words))
    if faults:
        raise SystemExit("The measurement of claim %s does not hold together: %s. %s" % (claim_id, "; ".join(faults), NOT_SAVED))
    return {"claim_id": claim_id, "rows": rows, "met": met, "claimant_sentence": _plain(claimant_sentence),
            "outside": outside, "namesakes": namesakes}


def met_sentences(found):
    """One sentence for each indicator that is met, in the form the chat form's instructions give, or the set words."""
    return ["Indicator %s is met: %s." % (row["indicator_id"], row["against"]) for row in found["rows"] if row["met"]] \
        or ["No indicator is met."]


def save_body(claim, measurement, earlier, asked_for=""):
    """The body of save_fraud_referral. The proposal follows the system's marks. The save takes no measurement: the
    system stores its own with the draft."""
    found = checked(claim, measurement, earlier, asked_for)
    return {"proposal": REFER if found["met"] else NO_REFERRAL,
            "indicators_met": [{"indicator_id": row["indicator_id"], "note": row["against"]} for row in found["rows"] if row["met"]],
            "reasons": " ".join(met_sentences(found)),
            "notes": " ".join(_plain(other["sentence"]) for other in found["namesakes"]),
            "drafted_by": AUTHOR}


def render_reply(claim, measurement, earlier, saved):
    """The reply in the chat form's shape. Every mark, count and figure is the system's."""
    claim, measurement, earlier, saved = _loaded(claim), _loaded(measurement), _loaded(earlier), _loaded(saved)
    found = checked(claim, measurement, earlier)
    claim_id, me = found["claim_id"], claimant_of(claim)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The investigations system did not say that the referral for claim %s was saved. No reply was written." % claim_id)
    stored = draft.get("measured_by_the_system") or {}
    kept = draft.get("indicators_met") if isinstance(draft.get("indicators_met"), list) else None
    if draft.get("proposal") != (REFER if found["met"] else NO_REFERRAL) or kept is None or \
            [row.get("indicator_id") for row in kept] != found["met"] or stored.get("indicators_met") != found["met"] or \
            stored.get("measured") != {row["indicator_id"]: row["measured"] for row in found["rows"]}:
        raise SystemExit("The saved referral for claim %s, version %s, does not hold the measurement that was read. No reply was written. "
                         "Read the referrals on the claim before relying on any of them." % (claim_id, draft["version"]))

    estimate = "estimate %s" % usd(claim["estimate"]) if _number(claim.get("estimate")) else "no estimate on the claim"
    history = [found["claimant_sentence"]]
    history += ["%s, date of loss %s, is outside those 24 months and is not counted." % (cid, long_date(loss)) for cid, loss in found["outside"]]
    history += [_plain(other["sentence"]) for other in found["namesakes"]]
    others = "; ".join("%s, born %s, is another person whose claims are not counted" % (o["party_id"], long_date(o["date_of_birth"]))
                       for o in found["namesakes"])
    table = []
    for n, row in enumerate(found["rows"], start=1):
        notes = (["A reason to look, not a finding"] if row["met"] else []) + ([others] if others and row["unit"] == EARLIER else [])
        table.append((n, "%s %s" % (row["indicator_id"], row["name"]), row["against"], row["sentence"],
                      "met" if row["met"] else "not met", "; ".join(notes) or "-"))
    if found["met"]:
        means = "An indicator that is met is a reason for the investigator to look. It is not a finding about the claim or about any person."
        proposal = "Proposal: refer to the investigations desk on %s, for the investigator to decide" % ", ".join(found["met"])
    else:
        means = "That is the result of the check, and the claim stays with its handler."
        proposal = "Proposal: no referral: no indicator is met, the claim stays with its handler"

    out = ["Summary",
           "Claim %s: %s (%s), born %s, %s, loss on %s, %s." % (claim_id, claim["claimant"], me["party_id"], long_date(me["date_of_birth"]),
                                                              claim.get("claim_type_label") or "claim type not given",
                                                              long_date(claim["loss_date"]), estimate),
           " ".join(met_sentences(found)), " ".join(history), means,
           "Saved: the draft referral was saved as version %s." % draft["version"],
           "", "Draft fraud referral. For the investigator. Not issued.", "",
           "| # | Indicator | Measured against threshold | What it rests on | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", proposal]
    reply = "\n".join(out)
    words = not_written([reply])
    if words:
        raise SystemExit("The reply for claim %s would hold words this form never writes (%s). No reply was written. "
                         "The draft was saved as version %s." % (claim_id, ", ".join(words), draft["version"]))
    return reply


if __name__ == "__main__":
    # python step.py claim.json measurement.json earlier.json   prints the body of the save
    # python step.py "a message that names CLM-6207"            prints the claim id
    if len(sys.argv) == 4:
        print(json.dumps(save_body(*[json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
