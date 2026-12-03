"""Regulatory Monitoring Daily Sweep, the code steps of the workflow. Plain Python, standard library only.

The workflow reads two public regulator feeds with the platform's HTTP step, turns each into one line per publication,
and gives each set of lines to the platform's compare_last step, which keeps the copy of the last run under its own key
and says which lines are new. Every row of the digest is a publication the feed holds and the comparison reports as
added, or a fixed sentence for a first run, a run with nothing new and a feed that could not be read. No free text
written by people has to be judged, so code writes the whole digest and the workflow has no model step.

tidy_feed(fetched)                      one line per publication, "<date> | <title> | <link>", or UNREADABLE
section(name, lines, compared)          the lines of one regulator's section of the digest
render_digest(fca_lines, fca_compared, ecb_lines, ecb_compared)   the digest, in the shape the agent's instructions set

fetched is what the HTTP step gives (its status and its body, or the body alone), lines is what a tidy step printed,
and compared is what the compare_last step gives. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys

UNREADABLE = "UNREADABLE"
FCA = "Financial Conduct Authority (FCA)"
ECB = "European Central Bank (ECB)"
HEADING = "Regulatory monitoring digest. For the compliance officer. Nothing was changed."
FIRST_COPY = "First copy saved; nothing is reported as new."
TEST_RUN = "Test run: nothing was saved and nothing is reported as new."
NOTHING_NEW = "Nothing new since the last run."
COULD_NOT_READ = "The feed could not be read. Its publications are not listed, and this does not mean it published nothing."
SPOILED = "The saved copy of this feed now holds no publication, so the next run that reads it lists every publication in the feed as new."
ALL_NEW = "Every publication in the feed is listed as new. That is what a run gives after a run that could not read this feed: check the earlier digest."
CLOSING = "What a new publication means for the bank, and what to do about it, is for the compliance officer."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'", "nbsp": " "}


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    if isinstance(value, str) and value.strip()[:1] in ("{", "["):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _yes(value):
    """A flag of the comparison, given as true or false, or as the words."""
    return value is True or str(value).strip().lower() in ("true", "yes", "1")


def _unescape(text):
    """The XML and HTML character references of a feed's text, as plain characters."""
    def one(found):
        name = found.group(1)
        if name.startswith("#x") or name.startswith("#X"):
            return chr(int(name[2:], 16))
        if name.startswith("#"):
            return chr(int(name[1:]))
        return ENTITIES.get(name, found.group(0))
    return re.sub(r"&(#[0-9]+|#[xX][0-9a-fA-F]+|[a-zA-Z]+);", one, text)


def _tag(item, name):
    """The text of one element of an item, on one line: CDATA opened, references made plain."""
    found = re.search(r"<" + name + r"\b[^>]*>(.*?)</" + name + ">", item, re.S)
    if not found:
        return ""
    text = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", found.group(1), flags=re.S)
    return " ".join(_unescape(text).split())


def tidy_feed(fetched):
    """One line per publication of the feed, in the feed's order: its date, title and link, separated by " | ".
    UNREADABLE when the HTTP step's status is not 200 or the body holds no item. The HTTP step's output is read as its
    status and body (status or status_code, body or text or content), as JSON text of those, or as the body alone."""
    fetched = _loaded(fetched)
    status, body = None, fetched
    if isinstance(fetched, dict):
        status = fetched.get("status", fetched.get("status_code"))
        body = next((fetched[k] for k in ("body", "text", "content") if k in fetched), "")
    if status is not None and str(status).strip() != "200":
        return UNREADABLE
    if not isinstance(body, str):
        return UNREADABLE
    items = re.findall(r"<item\b[^>]*>(.*?)</item>", body, re.S)
    lines = [" | ".join([_tag(it, "pubDate"), _tag(it, "title"), _tag(it, "link")]) for it in items]
    return "\n".join(lines) if lines else UNREADABLE


def _added(compared, name):
    """The added lines the comparison gives, as a list, whether it gives a list or one text of lines."""
    added = compared.get("added")
    if added is None:
        raise SystemExit("The comparison of the %s feed gives no added lines. Check that the step before is a compare_last "
                 "step and that its output is pasted whole. Nothing was reported." % name)
    if isinstance(added, str):
        added = added.splitlines()
    return [str(line).strip() for line in added if str(line).strip()]


def _day(text):
    """An RSS date, Tue, 24 Nov 2026 09:30:00 GMT, as 24 Nov 2026. Any other date is given as the feed writes it."""
    found = re.search(r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(MONTHS), text)
    return "%d %s %s" % (int(found.group(1)), found.group(2), found.group(3)) if found else text


def _publication(line):
    """One added line as the row of the digest: the title, the date written out and the link."""
    parts = line.split(" | ")
    if len(parts) < 3:
        return "- %s" % line
    when, title, link = parts[0], " | ".join(parts[1:-1]), parts[-1]
    return "- %s, published %s: %s" % (title or "(no title)", _day(when) if when else "on no date given", link or "no link given")


def section(name, lines, compared):
    """The lines of one regulator's section. Every publication listed is a line this run's feed holds and the
    comparison reports as added; every other line is a fixed sentence."""
    compared = _loaded(compared)
    if not isinstance(compared, dict) or "first_run" not in compared:
        raise SystemExit("The comparison of the %s feed is not the output of a compare_last step (it gives no first_run). "
                 "Nothing was reported." % name)
    held = [line.strip() for line in str(lines).splitlines() if line.strip()]
    out = [name]
    if held in ([], [UNREADABLE]):
        out.append(COULD_NOT_READ)
        if _yes(compared.get("saved", True)):
            out.append(SPOILED)
        return out
    if _yes(compared["first_run"]):
        out.append(FIRST_COPY if _yes(compared.get("saved", True)) else TEST_RUN)
        return out
    added = _added(compared, name)
    if not added:
        out.append(NOTHING_NEW)
        return out
    rows = []
    for line in added:
        whole = [h for h in held if h == line] or [h for h in held if h.startswith(line)]
        if not whole:
            raise SystemExit("The comparison of the %s feed reports a line the feed did not give in this run: %s. Check that "
                     "the compare_last step is given this feed's tidy step. Nothing was reported." % (name, line[:120]))
        rows.append(whole[0])
    count = compared.get("added_count")
    count = int(count) if str(count).strip().isdigit() else len(rows)
    out.append("New since the last run: %d." % count)
    out += [_publication(line) for line in rows]
    if _yes(compared.get("truncated")) or count > len(rows):
        out.append("The comparison lists %d of the added lines. More publications were added than are listed here."
                   % len(rows))
    if count >= len(held):
        out.append(ALL_NEW)
    return out


def render_digest(fca_lines, fca_compared, ecb_lines, ecb_compared):
    """The digest: the heading, the FCA section, the ECB section, and the closing line."""
    parts = [[HEADING], section(FCA, fca_lines, fca_compared), section(ECB, ecb_lines, ecb_compared), [CLOSING]]
    return "\n\n".join("\n".join(p) for p in parts)


if __name__ == "__main__":
    # A local try: py step.py <fca.xml> <ecb.xml>. Each file is read as a feed body, and each is shown as a first run.
    texts = [open(path, encoding="utf-8").read() for path in sys.argv[1:3]]
    tidied = [tidy_feed(t) for t in texts]
    print(render_digest(tidied[0], {"first_run": True, "saved": False, "added": []},
                        tidied[1], {"first_run": True, "saved": False, "added": []}))
