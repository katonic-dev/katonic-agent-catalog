"""Write the Code step files of each model-led customer service workflow from its step.py and tools/workflows/<agent>.yaml.

The same tool as demo-municipality/tools/make_workflow_files.py, for the agents of customer-service/agents/ that have a
spec here: it takes the constants and functions each Code step needs from the folder's workflow/step.py, unchanged, and
puts the step's last lines after them, so a Code step cannot drift from step.py. The spec's agent nodes give each Agent
step's message, the name shown on it and its timeout; tools/make_canvases.py reads the step table of workflow/README.md.

    py tools/make_workflow_files.py                              write every folder with a spec
    py tools/make_workflow_files.py complaint-response-drafting
    py tools/make_workflow_files.py --check                      write nothing; exit 1 if a file differs
"""
import importlib.util
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
AGENTS = REPO / "customer-service" / "agents"
SPECS = HERE / "workflows"


def _municipality_tool():
    path = REPO / "demo-municipality" / "tools" / "make_workflow_files.py"
    spec = importlib.util.spec_from_file_location("municipality_make_workflow_files", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _municipality_tool()


def load_spec() -> dict:
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))}


def code_files(agent: str, spec: dict) -> dict:
    BASE.check_agent_nodes(agent, spec)
    source = (AGENTS / agent / "workflow" / "step.py").read_text(encoding="utf-8")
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
            tail = BASE.PASTE_LINE + "\n" + tail
        out[node["file"]] = BASE.code_text(source, node["runs"], header, tail)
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
                print("wrote", path.relative_to(REPO))
    for path in differ:
        print("differs:", path)
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
