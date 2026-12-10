"""Write the Code step files and the canvas of each utilities workflow from its step.py and tools/workflows/<agent>.yaml.

Each workflow agent of the utilities pack has a folder utilities/agents/<agent>/workflow/ with step.py, the logic of
its Code steps as plain Python. workflows/<agent>.yaml, next to this script, says for that agent which steps the workflow has
in order, which functions of step.py each Code step runs, what the last lines of each Code step are (where it takes
the outputs of other steps), the arguments of each Tool step, the model step's prompt where there is one, and each Agent step's message and
the name it shows. From
those two this script writes:

  workflow/code-step-N-<what>.py.txt   the text of each Code step, to paste into the builder: the constants and the
                                        functions of step.py it needs, unchanged, then its last lines
  workflow.canvas.yaml                  the whole workflow in the form the builder's YAML editor reads

So a Code step cannot drift from step.py, and the canvas cannot drift from the Code steps. The test of the workflow
steps checks that the files on disk are the ones this script writes.

    python tools/make_workflow_files.py              write every folder
    python tools/make_workflow_files.py outage-triage
    python tools/make_workflow_files.py --check      write nothing; exit 1 if a file differs
"""
import ast
import json
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[1] / "utilities" / "agents"
SPECS = HERE / "workflows"
PASTE_LINE = "true, false, null = True, False, None   # a value pasted as JSON is then still Python"
X_STEP = 260
AGENT_ID = "PICK-YOUR-PUBLISHED-AGENT"   # the id of the published model agent, picked on your own cluster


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


def code_files(agent: str, spec: dict) -> dict:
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


def _quoted(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def _block(text: str, indent: int) -> list:
    pad = " " * indent
    return [(pad + line) if line else "" for line in text.rstrip("\n").split("\n")]


def canvas_text(agent: str, spec: dict, files: dict) -> str:
    flow = yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))
    nodes = [{"id": "n_trigger", "kind": "in", "title": "Request"}] + spec["nodes"] + [
        {"id": "n_output", "kind": "out", "title": "Result", "shape": spec["result"]}]
    width = 120 + X_STEP * len(nodes)
    out = ["# The canvas of this workflow, in the form the workflow builder's YAML editor reads: the steps of workflow/README.md,",
           "# with the text of each Code step%s pasted whole, and each node named as the code's placeholders" % (
               " and the model's prompt" if any(n["kind"] == "llm" for n in spec["nodes"]) else ""),
           "# name it, so nothing is replaced by hand. Written by demo-utility/tools/make_workflow_files.py from the folder.",
           "# To use it: New agent, \"Automate a process\", \"Blank workflow\", open YAML, put this text in place of what is there,",
           "# press Apply, then open each Tool step and pick the tool on the utility's %s connection (OpenAPI)." % spec["connection"],
           "type: workflow_dag", "version: 1", "canvas:", "  width: %d" % width, "  height: 460", "nodes:"]
    for i, node in enumerate(nodes):
        out += ["  - id: %s" % node["id"], "    kind: %s" % node["kind"], "    position:", "      x: %d" % (120 + X_STEP * i),
                "      'y': 240", "    width: null", "    title: %s" % _quoted(node["title"]), "    sub: ''", "    badge: null", "    config:"]
        kind = node["kind"]
        if kind == "in":
            out.append("      inputs:")
            for field in flow["form"]:
                label = field["label"] + (", for example %s" % field["example"] if field.get("example") else "")
                out += ["        - id: %s" % field["id"], "          type: text", "          label: %s" % _quoted(label),
                        "          required: %s" % ("true" if field.get("required") else "false")]
        elif kind == "code":
            out += ["      language: \"python\"", "      code: |-"] + _block(files[node["file"]], 8)
        elif kind == "tool":
            out.append("      args: %s" % _quoted(json.dumps(node["args"], ensure_ascii=False)))
        elif kind == "llm":
            out += ["      tier: %s" % _quoted(node["tier"]), "      temperature: 0", "      prompt: |-"] + _block(node["prompt"], 8)
        elif kind == "agent":
            # A step that hands the reading to a published chat agent, the model agent of a model-led workflow. Its id is
            # picked on your own cluster; a later Code step reads its reply as $n_<this step>.text.
            out += ["      agent_id: %s" % _quoted(AGENT_ID), "      message: %s" % _quoted(node["message"]),
                    "      display_name: %s" % _quoted(node["display_name"]), "      agent_type: \"chat\""]
            if node.get("timeout_s"):
                out.append("      timeout_s: %d" % int(node["timeout_s"]))
        elif kind in ("approval", "approve"):
            for key, value in node["config"].items():
                out.append("      %s: %s" % (key, _quoted(value) if isinstance(value, str) else json.dumps(value)))
        elif kind == "out":
            out += ["      shape: %s" % _quoted(node["shape"]), "      sideEffect: \"none\""]
    out.append("edges:")
    for i in range(len(nodes) - 1):
        out += ["  - id: e%d" % (i + 1), "    source: %s" % nodes[i]["id"], "    target: %s" % nodes[i + 1]["id"],
                "    source_handle: right", "    target_handle: left", "    label: null", "    animated: false", "    condition: null"]
    return "\n".join(out) + "\n"


def wanted_files(agent: str, spec: dict) -> dict:
    files = code_files(agent, spec)
    out = {AGENTS / agent / "workflow" / name: text for name, text in files.items()}
    out[AGENTS / agent / "workflow.canvas.yaml"] = canvas_text(agent, spec, files)
    return out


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
