"""Write workflow.canvas.yaml for a healthcare workflow agent, from its workflow/ folder.

The canvas is the form the workflow builder's YAML editor reads: on the cluster, New agent, "Automate a process",
"Blank workflow", open YAML, put the canvas in place of what is there, press Apply, then open each Tool step and pick
its tool on the connection. Everything else comes in whole: the form's fields, the text of each Code step, the
model's prompt, the arguments of each Tool step and the result.

The canvas is written from three places in the folder, so it cannot drift from them:
- the table under "## The steps" in workflow/README.md, one row per step, its Kind one of Request, Code, Tool, LLM,
  Output, Approve. The canvas holds the steps from the Request to the Output. An Approve step and the Tool step after
  it, where the table has them after the Output, are set on the canvas by hand: how the builder writes an approval
  in YAML is not known, and the canvas names them in a comment. A Code row links its code-step file; a Tool row names its tool first and its arguments as JSON in
  backticks after the word "arguments"; an Output row names the step it gives out. A step is named in the table as
  `$<step N>`, with N the number in the table's first column;
- the code-step files themselves, pasted whole;
- the form of ../workflow.yaml, and for an LLM step the text block under "## The model's prompt".

Node ids are the ones the code files' placeholders use: a Code step's id is n_ and the words of its file name after
the step number (code-step-2-build-the-triage.py.txt is n_build_the_triage), a Tool step's is n_ and its tool's name,
an LLM step's is n_ and the words of its name in the table.

Run from the repository root:  python demo-health/tools/make_workflow_canvas.py healthcare/agents/referral-triage
Several folders may be given; with --check it writes nothing and fails when a canvas is not what it would write.
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*(Request|Code|Tool|LLM|Output|Approve)\s*\|(.*)$", re.M)
STEP_REF = re.compile(r"\$<step (\d+)>")


def _quoted(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def _slug(words: str) -> str:
    return "n_" + re.sub(r"[^a-z0-9]+", "_", words.lower()).strip("_")


def _block(text: str, indent: int) -> str:
    pad = " " * indent
    return "\n".join((pad + line) if line.strip() else "" for line in text.rstrip("\n").split("\n"))


def steps_of(folder: Path) -> list:
    readme = (folder / "workflow" / "README.md").read_text(encoding="utf-8")
    table = readme.split("## The steps", 1)[1].split("\n## ", 1)[0]
    steps = []
    for number, name, kind, rest in ROW.findall(table):
        step = {"n": int(number), "name": name.strip(), "kind": kind, "rest": rest}
        if kind == "Code":
            file = re.search(r"`(code-step-\d+-([a-z0-9-]+)\.py\.txt)`", rest)
            step["file"], step["id"] = file.group(1), _slug(file.group(2))
        elif kind == "Tool":
            step["tool"] = re.search(r"`([a-z_]+)`", rest).group(1)
            step["id"] = "n_" + step["tool"]
            args = re.search(r"arguments `(\{.*?\})`", rest)
            step["args"] = args.group(1) if args else "{}"
        elif kind == "LLM":
            step["id"] = _slug(step["name"])
            prompt = re.search(r"## The model's prompt.*?```text\n(.*?)\n```", readme, re.S)
            step["prompt"] = prompt.group(1)
        elif kind == "Approve":
            step["id"] = _slug(step["name"])
        elif kind == "Output":
            step["id"] = "n_output"
            step["shape"] = re.search(r"`(\$<step \d+>\.result)`", rest).group(1)
        else:
            step["id"] = "n_trigger"
        steps.append(step)
    assert [s["n"] for s in steps] == list(range(1, len(steps) + 1)), "the steps must be numbered 1, 2, 3 in order"
    kinds = [s["kind"] for s in steps]
    assert steps and kinds[0] == "Request" and kinds.count("Output") == 1, "the table must run from Request to one Output"
    return steps


def canvas(folder: Path) -> str:
    every = steps_of(folder)
    end = [s["kind"] for s in every].index("Output") + 1
    steps, by_hand = every[:end], every[end:]
    ids = {s["n"]: s["id"] for s in every}

    def named(text: str) -> str:
        return STEP_REF.sub(lambda m: "$" + ids[int(m.group(1))], text)

    form = yaml.safe_load((folder / "workflow.yaml").read_text(encoding="utf-8")).get("form") or []
    agent = yaml.safe_load((folder / "agent.yaml").read_text(encoding="utf-8"))
    out = ["# The canvas of this workflow, in the form the workflow builder's YAML editor reads: the steps of workflow/README.md,",
           "# with the text of each Code step and the model's prompt pasted whole, and each node named as the code's placeholders",
           "# name it, so nothing is replaced by hand. Written from the folder by demo-health/tools/make_workflow_canvas.py.",
           "# To use it: New agent, \"Automate a process\", \"Blank workflow\", open YAML, put this text in place of what is there,",
           "# press Apply, then open each Tool step and pick the tool on the organisation's connection (OpenAPI).",
           "# Agent: %s." % agent["name"]]
    for s in by_hand:
        out.append("# Set on the canvas by hand, after the Output: step %d, %s (%s%s)." % (
            s["n"], s["name"], s["kind"], ", tool %s" % s["tool"] if s.get("tool") else ""))
    out += [
           "type: workflow_dag", "version: 1", "canvas:", "  width: %d" % (260 * len(steps) + 240), "  height: 460", "nodes:"]
    for i, s in enumerate(steps):
        out += ["  - id: %s" % s["id"],
                "    kind: %s" % {"Request": "in", "Code": "code", "Tool": "tool", "LLM": "llm", "Output": "out"}[s["kind"]],
                "    position:", "      x: %d" % (120 + 260 * i), "      'y': 240", "    width: null",
                "    title: %s" % _quoted(s["name"]), "    sub: ''", "    badge: null", "    config:"]
        if s["kind"] == "Request":
            out.append("      inputs:")
            for field in form:
                label = field["label"] + (", for example %s" % field["example"] if field.get("example") else "")
                out += ["        - id: %s" % field["id"], "          type: text", "          label: %s" % _quoted(label),
                        "          required: %s" % ("true" if field.get("required", True) else "false")]
            if not form:
                out[-1] = "      inputs: []"
        elif s["kind"] == "Code":
            code = (folder / "workflow" / s["file"]).read_text(encoding="utf-8")
            out += ["      language: \"python\"", "      code: |-", _block(code, 8)]
        elif s["kind"] == "Tool":
            out.append("      args: %s" % _quoted(named(s["args"])))
        elif s["kind"] == "LLM":
            out += ["      tier: \"reasoning\"", "      temperature: 0", "      prompt: |-", _block(named(s["prompt"]), 8)]
        else:
            out += ["      shape: %s" % _quoted(named(s["shape"])), "      sideEffect: \"none\""]
    out.append("edges:")
    for i in range(len(steps) - 1):
        out += ["  - id: e%d" % (i + 1), "    source: %s" % steps[i]["id"], "    target: %s" % steps[i + 1]["id"],
                "    source_handle: right", "    target_handle: left", "    label: null", "    animated: false",
                "    condition: null"]
    return "\n".join(out) + "\n"


def main(argv: list) -> int:
    check = "--check" in argv
    failed = 0
    for name in [a for a in argv if not a.startswith("--")]:
        folder = Path(name)
        text = canvas(folder)
        target = folder / "workflow.canvas.yaml"
        yaml.safe_load(text)
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                print("%s is not what the folder gives" % target)
                failed += 1
        else:
            target.write_text(text, encoding="utf-8", newline="\n")
            print("wrote %s" % target)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
