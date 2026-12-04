"""Write every agent of a pack again from its spec, then every page that is written from the agents.

    python tools/pack_generator/regen_all.py <service folder> [agent ...]
    python tools/pack_generator/regen_all.py <service folder> --pages

With no agent named, every spec in <service>/tools/specs/ is written again; with agents named, only those. One process
writes them all, so the service is imported once. Then the pages, in this order, each by its own script:

  <service>/SCENARIOS.md                 <service>/tools/join_scenarios.py
  <service>/README.md                    <service>/tools/make_readme.py
  <pack>/agents/*/workflow.canvas.yaml   tools/make_canvases.py <pack>
  <pack>/BUILD-ON-A-CLUSTER.md           <service>/tools/make_cluster_page.py
  <pack>/README.md                       tools/pack_generator/make_pack_index.py

--pages writes the pages only. The script prints one line for each spec and exits 1 if a spec or a page fails. It runs
no test: the tests of the service prove what it wrote.
"""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write_agents(service: Path, specs: list) -> int:
    make_agent = load("make_agent", HERE / "make_agent.py")
    workflow_files = load("make_workflow_files", service / "tools" / "make_workflow_files.py")
    real_run = subprocess.run

    def run(cmd, **kw):
        """The one subprocess make_agent starts, make_workflow_files.py, run here instead."""
        if len(cmd) >= 3 and str(cmd[1]).endswith("make_workflow_files.py"):
            here = os.getcwd()
            os.chdir(kw.get("cwd") or here)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = workflow_files.main([str(a) for a in cmd[2:]])
            finally:
                os.chdir(here)
            if code:
                raise SystemExit(f"make_workflow_files failed for {cmd[2:]}")
            return subprocess.CompletedProcess(cmd, 0)
        return real_run(cmd, **kw)

    subprocess.run = run
    failed = 0
    try:
        for spec in specs:
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    make_agent.main(REPO, Path(spec))
                print(out.getvalue().strip().split("\n")[-1])
            except SystemExit as stop:
                failed += 1
                print(f"FAILED {Path(spec).name}: {stop}")
            except Exception as error:  # noqa: BLE001
                failed += 1
                print(f"FAILED {Path(spec).name}: {type(error).__name__}: {error}")
    finally:
        subprocess.run = real_run
    return failed


def write_pages(service: Path) -> int:
    import yaml
    pack = yaml.safe_load((service / "tools" / "pack.yaml").read_text(encoding="utf-8"))["pack"]
    has_workflows = any((REPO / pack / "agents").glob("*/workflow"))
    has_agents = any((REPO / pack / "agents").glob("*/agent.yaml"))
    steps = [("SCENARIOS.md", [service / "tools" / "join_scenarios.py"], service, True),
             ("README.md", [service / "tools" / "make_readme.py"], service, True),
             ("the canvases", [REPO / "tools" / "make_canvases.py", pack], REPO, has_workflows),
             ("BUILD-ON-A-CLUSTER.md", [service / "tools" / "make_cluster_page.py"], service,
              has_agents and (service / "tools" / "make_cluster_page.py").is_file()),
             ("the pack's README.md", [HERE / "make_pack_index.py", service], REPO, has_agents)]
    failed = 0
    for what, cmd, cwd, wanted in steps:
        if not wanted:
            continue
        done = subprocess.run([sys.executable, *map(str, cmd)], cwd=cwd, capture_output=True, text=True)
        if done.returncode:
            failed += 1
            print(f"FAILED {what}: {(done.stderr or done.stdout).strip().splitlines()[-1:]}")
        else:
            print(f"wrote {what}")
    return failed


def main(argv: list) -> int:
    if not argv:
        raise SystemExit(__doc__)
    service = Path(argv[0]).resolve()
    specs_dir = service / "tools" / "specs"
    if not (service / "tools" / "pack.yaml").is_file():
        raise SystemExit(f"{service} holds no tools/pack.yaml")
    names = [a for a in argv[1:] if a != "--pages"]
    failed = 0
    if "--pages" not in argv[1:]:
        specs = [specs_dir / f"{n}.yaml" for n in names] if names else sorted(specs_dir.glob("*.yaml"))
        missing = [str(s) for s in specs if not s.is_file()]
        if missing:
            raise SystemExit(f"no such spec: {missing}")
        failed = write_agents(service, specs)
    if failed:
        print(f"{failed} spec{'s' if failed != 1 else ''} failed; the pages were not written")
        return 1
    return 1 if write_pages(service) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
