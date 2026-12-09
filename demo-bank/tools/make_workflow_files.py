"""Write the Code step files of each banking workflow from its step.py and tools/workflows/<agent>.yaml.

Each workflow agent of the banking pack that is built as fixed steps has a folder banking/agents/<agent>/workflow/
with step.py, the logic of its Code steps as plain Python. workflows/<agent>.yaml, next to this script, says for that
agent which steps the workflow has in order, which functions of step.py each Code step runs, what the last lines of
each Code step are (where it takes the outputs of other steps), the arguments of each Tool step, and the model step's
prompt where there is one. A model-led agent's spec also holds an agent node: the step that hands part of the job to a
published chat agent whose instructions are in the folder (instructions.md, or a file of agents/). It gives the message
the agent is handed, the name shown on the step and a timeout; a Code step after it reads the agent's reply as
r'''$n_<the agent step>.text'''. tools/make_canvases.py writes the agent node into the canvas from it. From those two
this script writes:

  workflow/code-step-N-<what>.py.txt   the text of each Code step, to paste into the builder: the constants and the
                                        functions of step.py it needs, unchanged, then its last lines

So a Code step cannot drift from step.py. The test of the workflow steps checks that the files on disk are the ones
this script writes. The spec files have the same form as the utilities pack's (demo-utility/tools/workflows/), so a
canvas can be written from them.

    py tools/make_workflow_files.py                       write every folder
    py tools/make_workflow_files.py fraud-case-summary
    py tools/make_workflow_files.py --check               write nothing; exit 1 if a file differs
"""
import ast
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[1] / "banking" / "agents"
SPECS = HERE / "workflows"
PASTE_LINE = "true, false, null = True, False, None   # a value pasted as JSON is then still Python"


def load_spec() -> dict:
    """Every agent's steps, from workflows/<agent>.yaml: one file for each workflow, named after its agent folder."""
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))}


def _names_used(node) -> set:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def _parsable(tail: str):
    """The tail as Python a parser accepts: each placeholder of another step stands in as None."""
    return ast.parse(re.sub(r"\{\{n_[a-z_]+\}\}|\$n_[a-z_]+(?:\.[a-z_]+)*|\$trigger\.[a-z_]+", "None", tail))


def code_text(source: str, wanted: list, header: list, tail: str) -> str:
    """The text of one Code step: the imports step.py has (but sys), every constant and function the wanted functions
    reach, in the order of step.py, unchanged, and then the tail."""
    tree = ast.parse(source)
    lines = source.splitlines()
    blocks, imports = {}, []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            text = ast.get_source_segment(source, node)
            if "sys" not in text.split():
                imports.append(text)
        elif isinstance(node, ast.FunctionDef):
            blocks[node.name] = node
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id.isupper():
            blocks[node.targets[0].id] = node
        elif isinstance(node, ast.Assign):
            raise SystemExit("step.py line %d: write one constant to a line (NAME = value), so that the Code steps "
                             "can carry it" % node.lineno)
    need, todo = set(), list(wanted)
    while todo:
        name = todo.pop()
        if name in need or name not in blocks:
            continue
        need.add(name)
        todo.extend(_names_used(blocks[name]) & set(blocks))
    todo = set()
    for name in _names_used(_parsable(tail)) & set(blocks):
        todo.add(name)
    while todo:
        name = todo.pop()
        if name not in need:
            need.add(name)
            todo |= _names_used(blocks[name]) & set(blocks)
    used_modules = {m for name in need for m in _names_used(blocks[name])} | _names_used(_parsable(tail))
    imports = [i for i in imports if set(i.replace(",", " ").split()[1:2]) & used_modules or "from" in i.split()[:1]]
    out = list(header) + imports + [""]
    constants = [n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].__class__ is ast.Name and n.targets[0].id in need]
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in need]
    for node in constants:
        out += lines[node.lineno - 1:node.end_lineno]
    for node in functions:
        out += ["", ""] + lines[node.lineno - 1:node.end_lineno]
    return "\n".join(out + ["", ""] + tail.rstrip("\n").splitlines()) + "\n"


AGENT_NODE_KEYS = {"id", "kind", "title", "message", "display_name", "timeout_s"}


def check_agent_nodes(agent: str, spec: dict) -> None:
    """An agent node names its step, the message it hands the published agent and the name shown on the step. The
    message is read from the steps before it only, and a later Code step reads the reply."""
    ids = [n["id"] for n in spec["nodes"]]
    for at, node in enumerate(spec["nodes"]):
        if node["kind"] != "agent":
            continue
        extra = set(node) - AGENT_NODE_KEYS
        missing = {"id", "title", "message", "display_name"} - set(node)
        if extra or missing:
            raise SystemExit("%s: the agent node %s has keys %s and lacks %s" % (agent, node.get("id"), sorted(extra),
                                                                                  sorted(missing)))
        later = [n for n in spec["nodes"][at + 1:] if n["kind"] == "code"]
        if not any("$%s.text" % node["id"] in n["tail"] for n in later):
            raise SystemExit("%s: no Code step after %s reads its reply as $%s.text" % (agent, node["id"], node["id"]))
        for name in re.findall(r"\$(n_[a-z_]+)", node["message"]):
            if name not in ids[:at]:
                raise SystemExit("%s: the message of %s reads %s, which is not a step before it" % (agent, node["id"],
                                                                                                     name))


def code_files(agent: str, spec: dict) -> dict:
    check_agent_nodes(agent, spec)
    folder = AGENTS / agent / "workflow"
    source = (folder / "step.py").read_text(encoding="utf-8")
    out, number = {}, 0
    for node in spec["nodes"]:
        if node["kind"] != "code":
            continue
        number += 1
        header = ["# %s, Code step %d: %s. The same text as %s in step.py." % (spec["name"], number, node["does"],
                                                                                 " and ".join(node["runs"]))]
        if number > 1:
            header.append("# The names of other steps are placeholders: put the ids of your own steps in their place.")
        tail = node["tail"]
        if "{{n_" in tail:
            tail = PASTE_LINE + "\n" + tail
        out[node["file"]] = code_text(source, node["runs"], header, tail)
    return out


def wanted_files(agent: str, spec: dict) -> dict:
    return {AGENTS / agent / "workflow" / name: text for name, text in code_files(agent, spec).items()}


def main(argv: list) -> int:
    check = "--check" in argv
    names = [a for a in argv if not a.startswith("--")]
    spec = load_spec()
    differ = []
    for agent in names or sorted(spec):
        for path, text in wanted_files(agent, spec[agent]).items():
            if check:
                if not path.is_file() or path.read_text(encoding="utf-8") != text:
                    differ.append(str(path))
            else:
                path.write_text(text, encoding="utf-8", newline="\n")
                print("wrote", path.relative_to(AGENTS.parents[1]))
    for path in differ:
        print("differs:", path)
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
