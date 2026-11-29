"""Investigation Case File, the workflow form: the logic of its two Code steps, as one plain Python file.

The agent itself works out what to read and builds the case file: that is the Agent step, and no code here
repeats it. Code step 1 takes the claim id from the referral. Code step 2 holds the agent's reply to the case file
the investigations system saved, and the saved file to what the system found itself (found_by_the_system).

Each function and constant here is in a code-step-*.py.txt file of this folder, unchanged. Standard library only.
"""
import json
import re

CLAIM_ID = r"\bCLM-\d{4}\b"
NOTHING = "Nothing was read or saved."
AFTER_A_STOP = "The case file saved on the claim, if any, is a draft: read it with list_case_file_drafts."
# Words that state or hint that a person did wrong, or decide a claim. None belongs in a case file.
NOT_WRITTEN = ["fraudster", "suspect", "suspected", "suspicious", "red flag", "fraud ring", "gang", "ringleader",
               "organiser", "colluded", "collusion", "conspiracy", "conspired", "staged", "working together",
               "acting together", "is fraudulent", "fraudulent claim", "committed fraud", "history of fraud",
               "repeat offender", "known offender", "professional witness", "backdated",
               "should be declined", "has been declined", "claims are declined"]


# ---------------------------------------------------------------- Code step 1: find the claim

def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The referral must name one claim by its id, for example CLM-6301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- Code step 2: check the case file

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text, some wrap it in a text field."""
    if isinstance(value, str):
        value = json.loads(value)
    if isinstance(value, dict) and "items" not in value and isinstance(value.get("text"), str):
        value = json.loads(value["text"])
    return value


def _versions(read):
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("items"), list):
        raise SystemExit("The case files on the claim were not read. " + AFTER_A_STOP)
    return read["items"]


def _plain(line):
    return re.sub(r"[*_`]", "", line).strip().rstrip(".").strip()


def _words_found(text):
    low = (text or "").lower()
    return sorted(w for w in NOT_WRITTEN if re.search(r"\b" + re.escape(w), low))


def expected_proposal(found):
    linked = sorted(c["claim_id"] for c in found.get("linked_claims") or [])
    if linked:
        return "Proposal: case file with links to %s, for the investigator to read" % ", ".join(linked)
    return "Proposal: case file with no links found, for the investigator to read"


def check_case_file(claim_id, before, after, reply):
    """Stop unless the reply and the saved draft agree with each other and with what the system found."""
    reply = (reply or "").strip()
    if not reply:
        raise SystemExit("The agent gave no reply for %s. %s" % (claim_id, AFTER_A_STOP))
    last_before = max([d.get("version", 0) for d in _versions(before)] or [0])
    new = [d for d in _versions(after) if d.get("version", 0) > last_before]
    said = re.findall(r"Saved:\s*draft version (\d+)", reply)
    bad = _words_found(reply)
    if bad:
        raise SystemExit("The reply for %s uses words a case file must not use: %s. %s"
                         % (claim_id, ", ".join(bad), AFTER_A_STOP))
    if not new:
        if said or "Proposal:" in reply:
            raise SystemExit("The reply says a case file was saved on %s, and the system holds no new one. %s"
                             % (claim_id, AFTER_A_STOP))
        return reply
    draft = max(new, key=lambda d: d.get("version", 0))
    if not said or int(said[-1]) != draft["version"]:
        raise SystemExit("The system saved version %d of the case file on %s, and the reply does not say so. %s"
                         % (draft["version"], claim_id, AFTER_A_STOP))
    found = draft.get("found_by_the_system") or {}
    faults = []
    system_links = sorted(c["claim_id"] for c in found.get("linked_claims") or [])
    saved_links = sorted({l["linked_claim_id"] for l in draft.get("links") or [] if l.get("linked_claim_id")})
    if saved_links != system_links:
        faults.append("the saved file links %s and the system finds links to %s"
                      % (", ".join(saved_links) or "no claim", ", ".join(system_links) or "no claim"))
    marked = "no_links_found" if found.get("no_links_found") else "links_found"
    if draft.get("links_found") != marked:
        faults.append("the saved file is marked %s and the system says %s" % (draft.get("links_found"), marked))
    system_notices = sorted((n["notice_id"], n["about"]) for n in found.get("public_notices_naming_a_party") or [])
    saved_notices = sorted((n.get("notice_id"), n.get("about")) for n in draft.get("public_notices") or [])
    if saved_notices != system_notices:
        faults.append("the saved notices are %s and the system gives %s"
                      % (saved_notices or "none", system_notices or "none"))
    missing = sorted(set(found.get("other_claims_by_the_same_claimant") or [])
                     - {e.get("claim_id") for e in draft.get("earlier_claims") or []})
    if missing:
        faults.append("the saved file leaves out the claimant's earlier claims %s" % ", ".join(missing))
    saved_text = " ".join([draft.get("summary") or ""] + [l.get("note") or "" for l in draft.get("links") or []]
                          + [n.get("note") or "" for n in draft.get("public_notices") or []]
                          + list(draft.get("open_points") or []))
    if _words_found(saved_text):
        faults.append("the saved file uses %s" % ", ".join(_words_found(saved_text)))
    lines = [l for l in reply.splitlines() if l.strip()]
    if _plain(lines[-1]) != expected_proposal(found):
        faults.append("the reply ends %r and the system's links give %r" % (_plain(lines[-1]), expected_proposal(found)))
    if faults:
        raise SystemExit("Case file version %d on %s does not hold together: %s. %s"
                         % (draft["version"], claim_id, "; ".join(faults), AFTER_A_STOP))
    return reply
