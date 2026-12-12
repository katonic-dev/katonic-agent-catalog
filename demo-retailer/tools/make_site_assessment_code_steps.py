"""Write the code-step files of retail/agents/new-store-site-assessment/workflow from its step.py.

Uses code_text and PASTE_LINE of demo-bank/tools/make_workflow_files.py, read only. Run from the root of the repository:
    python demo-retailer/tools/make_site_assessment_code_steps.py [--check]
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path.cwd()
spec = importlib.util.spec_from_file_location("mwf", ROOT / "demo-bank" / "tools" / "make_workflow_files.py")
mwf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mwf)

FOLDER = ROOT / "retail" / "agents" / "new-store-site-assessment" / "workflow"
NAME = "New Store Site Assessment"
READS = ["proposal = {{n_get_site_proposal}}", "rules = {{n_get_site_rules}}", "measures = {{n_get_site_measures}}"]
BOTH = ["first = r'''$n_site_reader.text'''", "second = r'''$n_site_reader_second_reading.text'''",
        'checked = final_answer(first, second, proposal, rules, measures, "$n_find_the_proposal.result")']

STEPS = [
    ("code-step-1-find-the-proposal.py.txt", "the one site proposal id in the message", ["find_proposal_id"],
     "# The message and the form's field reach the step on the next line: both are read. A message of many lines is\n"
     "# held whole by the three quotes, so this comment names neither placeholder.\n"
     "message = r'''$trigger.message $trigger.proposal_id'''\n"
     "print(find_proposal_id(message), end=\"\")"),
    ("code-step-2-check-the-first-answer.py.txt", "run the whole check on the site reader's first answer, and print "
     "whether it passed, its faults and the message of the second reading", ["first_check"],
     "\n".join(READS + ["answer = r'''$n_site_reader.text'''",
                        'print(json.dumps(first_check(answer, proposal, rules, measures, "$n_find_the_proposal.result")), end="")'])),
    ("code-step-3-check-the-answer.py.txt", "take the first answer where it passed, else the second held to the same "
     "check, and print what was checked", ["final_answer", "checked_summary"],
     "\n".join(READS + BOTH + ['print(json.dumps(checked_summary(checked)), end="")'])),
    ("code-step-4-build-the-draft.py.txt", "take the same checked answer again, choose the proposal by the company's rule "
     "and print every field of the save", ["final_answer", "draft_body"],
     "\n".join(READS + BOTH + ['print(json.dumps(draft_body(checked, proposal, rules, measures)), end="")'])),
    ("code-step-5-write-the-reply.py.txt", "write the reply once the system says the draft was saved", ["render_reply"],
     "\n".join(["proposal = {{n_get_site_proposal}}", "body = json.loads(r'''$n_build_the_draft.result''')",
                "saved = {{n_save_site_assessment}}", 'print(render_reply(proposal, body, saved), end="")'])),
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
    check = "--check" in sys.argv
    differ = []
    for path, text in wanted().items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differ.append(path.name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print("wrote", path.name)
    extra = sorted(p.name for p in FOLDER.glob("code-step-*.py.txt") if p not in wanted())
    if check:
        print("differ:", differ, "extra:", extra)
        sys.exit(1 if differ or extra else 0)
