"""Write the code-step files of sales/agents/customer-proposal-deck-draft/workflow from its step.py.

Uses code_text and PASTE_LINE of demo-bank/tools/make_workflow_files.py, read only. Run from the root of the repository:
    python demo-company/tools/make_proposal_deck_code_steps.py [--check]
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path.cwd()
spec = importlib.util.spec_from_file_location("mwf", ROOT / "demo-bank" / "tools" / "make_workflow_files.py")
mwf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mwf)

FOLDER = ROOT / "sales" / "agents" / "customer-proposal-deck-draft" / "workflow"
NAME = "Customer Proposal Deck Draft"
READS = "\n".join(["deal = {{n_read_proposal_deal}}", "records = {{n_list_proposal_records}}",
                   "rules = {{n_get_proposal_rules}}", "figures = {{n_work_out_proposal_figures}}"])
FIRST = "first = r'''$n_deck_writer.text'''"
SECOND = "second = r'''$n_deck_writer_second_reading.text'''"
CHECKED = 'checked = final_answer(first, second, deal, records, rules, figures, "$n_find_the_deal.result")'

STEPS = [
    ("code-step-1-find-the-deal.py.txt", "the one opportunity id in the message", ["find_deal_id"],
     "# The message and the form's field reach the step on the next line: both are read. A message of many lines is\n"
     "# held whole by the three quotes, so this comment names neither placeholder.\n"
     "message = r'''$trigger.message $trigger.opportunity_id'''\n"
     "print(find_deal_id(message), end=\"\")"),
    ("code-step-2-check-the-first-answer.py.txt", "run the whole check on the deck writer's first answer, and print "
     "whether it passed, its faults and the message of the second reading", ["first_check"],
     "\n".join([READS, "answer = r'''$n_deck_writer.text'''",
                'print(json.dumps(first_check(answer, deal, records, rules, figures, "$n_find_the_deal.result")), end="")'])),
    ("code-step-3-check-the-answer.py.txt", "take the first answer where it passed, else the second held to the same "
     "check, and print what was checked", ["final_answer", "checked_summary"],
     "\n".join([READS, FIRST, SECOND, CHECKED, 'print(json.dumps(checked_summary(checked)), end="")'])),
    ("code-step-4-build-the-draft.py.txt", "take the same checked answer again, choose the proposal by the rules and "
     "print every field of the save", ["final_answer", "draft_body"],
     "\n".join([READS, FIRST, SECOND, CHECKED,
                'print(json.dumps(draft_body(checked, deal, records, rules, figures)), end="")'])),
    ("code-step-5-write-the-reply.py.txt", "write the reply once the system says the draft was saved", ["render_reply"],
     "\n".join(["deal = {{n_read_proposal_deal}}", "body = json.loads(r'''$n_build_the_draft.result''')",
                "saved = {{n_save_proposal_deck_draft}}", 'print(render_reply(deal, body, saved), end="")'])),
]


def wanted():
    source = (FOLDER / "step.py").read_text(encoding="utf-8")
    out = {}
    for number, (name, does, runs, tail) in enumerate(STEPS, start=1):
        header = ["# %s, Code step %d: %s. The same text as %s in step.py." % (NAME, number, does, " and ".join(runs))]
        if number > 1:
            header.append("# The names of other steps are placeholders: put the ids of your own steps in their place.")
        if "{{n_" in tail:
            tail = mwf.PASTE_LINE + "\n" + tail
        out[FOLDER / name] = mwf.code_text(source, runs, header, tail)
    return out


if __name__ == "__main__":
    differ = []
    for path, text in wanted().items():
        if "--check" in sys.argv:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differ.append(path.name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print("wrote", path.name)
    for name in differ:
        print("differs:", name)
    sys.exit(1 if differ else 0)
