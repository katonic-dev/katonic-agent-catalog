"""First Notice of Loss Intake, the code steps of the workflow form. Plain Python, standard library only.

The model's judgement is the reading of the report: the claim type, and where the report gives the date of the
loss, the place, what happened, a person injured, another party and the reporter's address. Its answer is marks
out of closed lists and words copied out of the report. The code here does the rest:

find_report_id(message)                 the one loss report id in the message
prepare(report, by_number, by_name, asked_for)   checks what was read, finds the policy, builds the question
check_answer(report, answer)            holds the model's answer to the report, and takes the date from its quote
policy_for_cover(report, by_number, by_name, judged)   the policy id for the cover check, or a stop
loss_date(judged)                       the date of the loss for the cover check, as the policy system takes it
save_body(report, by_number, by_name, judged, cover)   the body of save_claim_file_draft
register_body(report, by_number, by_name, judged, cover, saved)   the body of register_claim, or a stop
render_reply(report, by_number, by_name, judged, cover, saved, registered)   the reply, once the claim is registered

report is what get_loss_report returns, by_number and by_name what search_policies returns for the number the
reporter gave and for the reporter's name, cover what check_policy_cover_on_date returns, saved what
save_claim_file_draft returns and registered what register_claim returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

REPORT_ID = r"\bLR-\d{4}\b"
A_DATE = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b"
AUTHOR = "First Notice of Loss Intake (workflow form)"
NOTHING = "Nothing was saved or registered."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
QUOTE_LIMIT = 300
QUOTE_LEAST = 8
CLAIM_TYPES = {"motor, damage to the insured vehicle": "motor_own_damage", "motor, theft of the insured vehicle": "motor_theft",
               "motor, accident involving another party": "motor_third_party", "home, escape of water": "home_escape_of_water",
               "home, theft": "home_theft", "home, fire": "home_fire"}
# Each thing the model reads from the report, with the closed list of marks it chooses from.
ITEMS = {"claim type": tuple(CLAIM_TYPES) + ("not stated",),
         "date of the loss": ("given", "not given"),
         "place": ("given", "not given"),
         "what happened": ("given", "not given"),
         "a person injured": ("yes", "no", "not stated"),
         "another party involved": ("yes", "no", "not stated"),
         "address of the reporter": ("given", "not given")}
NO_QUOTE = ("not stated", "not given")   # with these marks the quote is empty
ASK_FOR = {"claim type": "the claim type", "place": "the place of the loss", "what happened": "what happened",
           "a person injured": "whether a person was injured", "another party involved": "whether another party was involved"}
PROPOSALS = {"register": "register the claim", "ask_the_reporter": "ask the reporter", "refer_to_a_handler": "refer to a handler"}


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _line(value):
    """One line of text: no line break and no run of spaces."""
    return " ".join(str(value if value is not None else "").split())


def _plain(value):
    """One line of text that can stand in a table cell: no vertical bar."""
    return _line(value).replace("|", "/")


def _name(value):
    """A person's name for comparing: letter case and spacing set aside, nothing else."""
    return _line(value).casefold()


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_report_id(message):
    """The one loss report id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REPORT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one loss report by its id, for example LR-3001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_report(report, asked_for=""):
    """The loss report that was read, when it is one a claim file can be prepared from."""
    report = _loaded(report)
    if not isinstance(report, dict) or not report.get("loss_report_id"):
        raise SystemExit("The loss report was not read. %s" % NOTHING)
    report_id = report["loss_report_id"]
    if asked_for and report_id != asked_for:
        raise SystemExit("The message names %s and the loss report that was read is %s. %s" % (asked_for, report_id, NOTHING))
    if report.get("status") != "new" or report.get("claim_id"):
        raise SystemExit("Loss report %s is not new: the claims system gives its status as %s%s, so no claim file was prepared. %s"
                         % (report_id, _line(report.get("status")) or "none", " and its claim as %s" % report["claim_id"] if report.get("claim_id") else "", NOTHING))
    if not _line(report.get("reporter")) or not _line(report.get("text")):
        raise SystemExit("Loss report %s holds no reporter or no text, so no claim file was prepared. %s" % (report_id, NOTHING))
    return report


def policy_rows(found):
    """The rows of one search of the policies."""
    found = _loaded(found)
    rows = found.get("items") if isinstance(found, dict) else None
    if not isinstance(rows, list):
        raise SystemExit("A search of the policy system was not read, so no policy was looked for. %s" % NOTHING)
    return [row for row in rows if isinstance(row, dict) and row.get("policy_id")]


def find_policy(report, by_number, by_name):
    """The policy of the report, by the rules of the chat form: the policy with the number given when its holder is the
    reporter, otherwise the one policy that has the reporter as its holder. No policy is picked when the holder of the
    number given is another person, or when no policy or more than one has the reporter as its holder."""
    number, reporter = _line(report.get("policy_number_given")), _line(report["reporter"])
    held = [row for row in policy_rows(by_number) if row["policy_id"] == number] if number else []
    if held and _name(held[0].get("holder")) == _name(reporter):
        return {"number": number, "policy": held[0], "by": "number", "why": ""}
    if held:
        return {"number": number, "policy": None, "by": "number",
                "why": "the holder of %s is %s and the reporter is %s" % (number, _line(held[0].get("holder")), reporter)}
    fits = [row for row in policy_rows(by_name) if _name(row.get("holder")) == _name(reporter)]
    if len(fits) == 1:
        return {"number": number, "policy": fits[0], "by": "name", "why": ""}
    start = "the insurer holds no policy with the number %s, and " % number if number else "the reporter gave no policy number, and "
    return {"number": number, "policy": None, "by": "name",
            "why": start + ("no policy has the reporter, %s, as its holder" % reporter if not fits else
                            "%d policies have the reporter, %s, as their holder (%s)" % (len(fits), reporter, ", ".join(row["policy_id"] for row in fits)))}


def prepare(report, by_number, by_name, asked_for=""):
    """Check the three reads, then build what the model is given: the report, and nothing about the policy.
    A report with no policy that can be picked stops here, before the model is asked."""
    report = read_report(report, asked_for)
    found = find_policy(report, by_number, by_name)
    if not found["policy"]:
        raise SystemExit("Loss report %s is for a handler: %s. No claim file was prepared. %s" % (report["loss_report_id"], found["why"], NOTHING))
    return {"loss_report_id": report["loss_report_id"], "reporter": _line(report["reporter"]), "channel": _line(report.get("channel")),
            "items": {item: list(marks) for item, marks in ITEMS.items()}, "text": report["text"]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "items" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("items"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named items. %s" % NOTHING)
    return answer


def check_answer(report, answer):
    """Hold the model's answer to the report that was read. Returns each item with its mark and its quote, and the date
    of the loss as code takes it from the quoted words. Any fault stops the run before anything is asked or saved."""
    report, answer = _loaded(report), parse_answer(answer)
    text, faults = _line(report["text"]), []
    if answer.get("loss_report_id") != report["loss_report_id"]:
        faults.append("it names loss report %s and the report read is %s" % (answer.get("loss_report_id"), report["loss_report_id"]))
    rows = [row for row in answer["items"] if isinstance(row, dict)]
    if len(rows) != len(answer["items"]):
        faults.append("an entry of items is not an object")
    given = [row.get("item") for row in rows]
    for item in ITEMS:
        if given.count(item) == 0:
            faults.append('the item "%s" is missing' % item)
        elif given.count(item) > 1:
            faults.append('the item "%s" is given %d times' % (item, given.count(item)))
    for item in sorted({str(x) for x in given if x not in ITEMS}):
        faults.append('"%s" is not an item of the claim file' % item)
    judged = {}
    for row in rows:
        item, mark, quote = row.get("item"), row.get("mark"), _line(row.get("quote"))
        if item not in ITEMS:
            continue
        if mark not in ITEMS[item]:
            faults.append('the item "%s" has the mark "%s", which is not one of: %s' % (item, mark, "; ".join(ITEMS[item])))
            continue
        needed = mark not in NO_QUOTE and not (item == "another party involved" and mark == "no")
        if mark in NO_QUOTE and quote:
            faults.append('the item "%s" has the mark "%s" and still gives a quote' % (item, mark))
        elif (quote or needed) and not QUOTE_LEAST <= len(quote) <= QUOTE_LIMIT:
            faults.append('the item "%s" gives a quote that is not between %d and %d characters long' % (item, QUOTE_LEAST, QUOTE_LIMIT))
        elif quote and quote not in text:
            faults.append('the item "%s" gives a quote that is not in the report word for word' % item)
        judged[item] = {"mark": mark, "quote": quote}

    when = judged.get("date of the loss", {})
    if when.get("mark") == "given":
        dates = re.findall(A_DATE, when["quote"])
        try:
            day = date(int(dates[0][2]), MONTHS.index(dates[0][1]) + 1, int(dates[0][0])) if len(dates) == 1 else None
        except ValueError:
            day = None
        if day is None:
            faults.append("the quote for the date of the loss must hold one date, written like 25 Nov 2026")
        elif report.get("received") and day.isoformat() > str(report["received"]):
            faults.append("the date of the loss it quotes, %s, is after the date the report was received" % long_date(day.isoformat()))
        else:
            when["date"] = day.isoformat()
    kind, party = judged.get("claim type", {}).get("mark"), judged.get("another party involved", {}).get("mark")
    if (kind == "motor, damage to the insured vehicle" and party == "yes") or (kind == "motor, accident involving another party" and party == "no"):
        faults.append('the claim type "%s" does not go with the mark "%s" for another party involved' % (kind, party))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {item: judged[item] for item in ITEMS}


def settle_policy(report, by_number, by_name, judged):
    """The policy that was found, with the mark and the note of its row, once the address the report gives is known.
    A policy found by the reporter's name is picked only when its address is the one the report gives, or the report gives none."""
    found = find_policy(report, by_number, by_name)
    policy, number, address = found["policy"], found["number"], judged["address of the reporter"]["quote"]
    if not policy:
        return found
    policy_id, holds = policy["policy_id"], _line(policy.get("address"))
    agrees = not address or (bool(holds) and holds.split(",")[0].casefold() in address.casefold())
    if found["by"] == "number":
        note = "The holder of %s is the reporter, %s." % (policy_id, _line(policy.get("holder")))
        if not agrees:
            note += ' The report gives the address "%s" and the policy holds %s.' % (address, holds)
        return dict(found, mark="found", note=note)
    if not agrees:
        return dict(found, policy=None, why='the policy found by the reporter\'s name, %s, holds the address %s and the report gives "%s"' % (policy_id, holds, address))
    note = "The insurer holds no policy with the number %s. " % number if number else "The reporter gave no policy number. "
    note += "%s was found by the reporter's name: its holder is %s, and %s." % (
        policy_id, _line(policy.get("holder")), "its address, %s, is the address the report gives" % holds if address else "the report gives no address to check")
    return dict(found, mark="differs" if number else "found", note=note)


def policy_for_cover(report, by_number, by_name, judged):
    """The id of the policy to ask about cover. The run stops here, and nothing is saved, when no policy is picked or the
    report gives no date of the loss: without both the policy system cannot be asked, and these steps cannot go round the question."""
    report = _loaded(report)
    settled, report_id = settle_policy(report, by_number, by_name, judged), report["loss_report_id"]
    if not settled["policy"]:
        raise SystemExit("Loss report %s is for a handler: %s. Cover was not checked. %s" % (report_id, settled["why"], NOTHING))
    policy_id = settled["policy"]["policy_id"]
    if not judged["date of the loss"].get("date"):
        raise SystemExit("Loss report %s gives no date of the loss, so cover on that date was not checked and no claim file was saved: ask the "
                         "reporter for the date of the loss (the policy found is %s%s). %s"
                         % (report_id, policy_id, ", the number given was %s" % settled["number"] if settled["number"] not in ("", policy_id) else "", NOTHING))
    return policy_id


def loss_date(judged):
    """The date of the loss as the policy system takes it. It is the date code read in the words the model quoted."""
    when = judged["date of the loss"].get("date")
    if not when:
        raise SystemExit("The report gives no date of the loss, so cover on that date was not checked. %s" % NOTHING)
    return when


def claim_file(report, by_number, by_name, judged, cover):
    """The eight rows of the claim file, what is missing, the proposal and the body of the save. Cover is the policy system's answer."""
    report, cover = _loaded(report), _loaded(cover)
    report_id = report["loss_report_id"]
    policy_id, on = policy_for_cover(report, by_number, by_name, judged), loss_date(judged)
    settled = settle_policy(report, by_number, by_name, judged)
    if not isinstance(cover, dict) or cover.get("policy_id") != policy_id or cover.get("on") != on or not isinstance(cover.get("in_force"), bool) \
            or not _line(cover.get("reason")):
        raise SystemExit("The policy system gave no answer on whether %s was in force on %s, so no claim file was saved. %s" % (policy_id, long_date(on), NOTHING))
    rows = []

    def row(item, says, mark, note, source=report_id):
        rows.append({"item": item, "says": says, "source": source, "mark": mark, "note": note})

    def words(item):
        return '"%s"' % judged[item]["quote"] if judged[item]["quote"] else ""

    row("Policy", "number given: %s; policy found: %s" % (settled["number"] or "none", policy_id), settled["mark"], settled["note"], "%s; %s" % (report_id, policy_id))
    kind = judged["claim type"]["mark"]
    row("Claim type", kind, "missing" if kind == "not stated" else "found", words("claim type") or "The report does not say enough to choose a claim type.")
    row("Date of the loss", long_date(on), "found", words("date of the loss"))
    for item, label in (("place", "Place"), ("what happened", "What happened")):
        row(label, judged[item]["quote"] or "not stated", "found" if judged[item]["quote"] else "missing",
            "In the report's own words." if judged[item]["quote"] else "The report does not say.")
    injured, party = judged["a person injured"]["mark"], judged["another party involved"]["mark"]
    row("A person injured", {"yes": "a person was injured", "no": "nobody was injured", "not stated": "not stated"}[injured],
        {"yes": "needs a person", "no": "found", "not stated": "missing"}[injured], words("a person injured") or "The report does not say whether a person was hurt.")
    row("Another party involved", {"yes": "another party is involved", "no": "no other party is involved", "not stated": "not stated"}[party],
        "missing" if party == "not stated" else "found",
        words("another party involved") or ("The report describes what happened and no other person or vehicle takes part in it." if party == "no"
                                           else "The report says too little about what happened to tell."))
    row("Cover on the date of the loss", "%s on %s" % ("in force" if cover["in_force"] else "not in force", long_date(on)),
        "found" if cover["in_force"] else "not in force", _line(cover["reason"]), "%s; %s" % (report_id, policy_id))

    missing = [ASK_FOR[item] for item in ASK_FOR if judged[item]["mark"] in NO_QUOTE]
    refer = (["the policy was not in force on the date of the loss"] if not cover["in_force"] else []) + (["a person was injured"] if injured == "yes" else [])
    proposal = "refer_to_a_handler" if refer else "ask_the_reporter" if missing else "register"
    last_line = "Proposal: " + PROPOSALS[proposal] + (": " + "; ".join(refer or missing) if proposal != "register" else "")
    body = {"policy_id": policy_id, "claim_type": CLAIM_TYPES.get(kind), "loss_date": on, "loss_place": judged["place"]["quote"],
            "what_happened": judged["what happened"]["quote"] or "The report does not say what happened.",
            "people_injured": injured.replace(" ", "_"), "another_party_involved": party.replace(" ", "_"),
            "cover_in_force_on_loss_date": "yes" if cover["in_force"] else "no", "missing_items": missing,
            "notes": "%s %s" % (settled["note"], _line(cover["reason"])), "proposal": proposal, "drafted_by": AUTHOR}
    return {"rows": rows, "proposal": proposal, "last_line": last_line, "body": body, "policy_id": policy_id, "number": settled["number"]}


def save_body(report, by_number, by_name, judged, cover):
    """The body of save_claim_file_draft."""
    return claim_file(report, by_number, by_name, judged, cover)["body"]


def register_body(report, by_number, by_name, judged, cover, saved):
    """The body of register_claim, for the step that waits for the handler's approval. The run stops here unless the
    draft was saved as it was built and its proposal is to register: no other report reaches the Approve step."""
    report, saved = _loaded(report), _loaded(saved)
    report_id, made = report["loss_report_id"], claim_file(report, by_number, by_name, judged, cover)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the claim file for %s was saved. Nothing was registered." % report_id)
    if [draft.get(k) for k in made["body"]] != list(made["body"].values()):
        raise SystemExit("The saved draft for %s, version %s, does not hold the claim file that was checked. Nothing was registered. "
                         "Read the drafts on the loss report before relying on any of them." % (report_id, draft["version"]))
    if made["proposal"] != "register":
        raise SystemExit("Loss report %s was not sent for registration: %s. The claim file was saved as a draft, version %s. Nothing was registered."
                         % (report_id, made["last_line"][len("Proposal: "):], draft["version"]))
    return {"draft_version": draft["version"], "registered_by": ""}


def render_reply(report, by_number, by_name, judged, cover, saved, registered):
    """The reply in the chat form's shape. It is written only after the handler approved and the claims system says the claim is registered."""
    report, saved, registered = _loaded(report), _loaded(saved), _loaded(registered)
    report_id, version = report["loss_report_id"], register_body(report, by_number, by_name, judged, cover, saved)["draft_version"]
    made = claim_file(report, by_number, by_name, judged, cover)
    claim_id = registered.get("claim_id") if isinstance(registered, dict) else None
    if not claim_id or registered.get("applied") is not True or registered.get("loss_report_id") != report_id:
        raise SystemExit("The claims system did not say that %s was registered. No reply was written. The claim file is saved as a draft, version %s."
                         % (report_id, version))
    rows = made["rows"]
    out = ["Summary",
           "Loss report %s: %s, %s, loss on %s." % (report_id, _line(report["reporter"]), rows[1]["says"], rows[2]["says"]),
           'The report says: "%s"' % rows[4]["says"],
           "Policy %s%s. %s" % (made["policy_id"], "" if made["number"] == made["policy_id"] else " (the number given was %s)" % (made["number"] or "none"), rows[7]["note"]),
           "To decide: nothing is missing. A claims handler approved the registration before it was carried out.",
           "Saved: the draft claim file was saved as version %s. The registration was approved, and the claims system says %s is registered as %s."
           % (version, report_id, claim_id),
           "", "Draft claim file. For the claims handler. Not issued.", "",
           "| # | Item | What the report says | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n, r["item"], r["says"], r["source"], r["mark"], r["note"])) + " |" for n, r in enumerate(rows, start=1)]
    out += ["", made["last_line"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py report.json by_number.json by_name.json answer.json cover.json   prints the body of the save
    # python step.py "a message that names LR-3001"                                   prints the loss report id
    if len(sys.argv) == 6:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:6]]
        prepare(*read[:3])
        print(json.dumps(save_body(read[0], read[1], read[2], check_answer(read[0], read[3]), read[4]), indent=1))
    else:
        print(find_report_id(" ".join(sys.argv[1:])))
