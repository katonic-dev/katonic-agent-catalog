"""Start the simulated companies, each on its own port, each on the date its tests use.

Use:  python start_all.py                     every company
      python start_all.py demo-bank demo-health   these two
      python start_all.py --check             start them, wait until each one answers, then stop them

Install the packages once: pip install -r demo-bank/requirements.txt (every company uses the same ones).
All the companies get one key. Set SIMULATED_COMPANIES_KEY to choose it; left unset, a key is made and printed
once. Stop them all with Ctrl+C.

--check shows that the companies start on this machine. A company has answered when its /health says it is up,
on the date its tests use and with the key check on, and when it takes the key and refuses a call without it.
The command ends with code 0 when every company answered and with code 1 when one did not. It can be given
company names as well.
"""
from __future__ import annotations

import http.client
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAIT = 300  # the seconds --check waits for the companies to answer
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this machine is asked directly, through no proxy


def call(port: int, path: str, key: str = "", method: str = "GET") -> tuple[int, dict]:
    """One call to a company on this machine: the status and the JSON answer. The status is 0 when nothing answered."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=b"" if method == "POST" else None)
    if key:
        request.add_header("X-API-Key", key)
    try:
        with DIRECT.open(request, timeout=10) as answer:
            body = json.loads(answer.read() or b"{}")
            return answer.status, body if isinstance(body, dict) else {}
    except urllib.error.HTTPError as refused:
        return refused.code, {}
    except (OSError, ValueError, http.client.HTTPException):
        return 0, {}


def not_yet(company: dict, key: str) -> str:
    """Why the company has not answered as it should, or nothing when it has."""
    status, health = call(company["port"], "/health")
    if status != 200:
        return "nothing answers on its port"
    if health.get("status") != "ok" or health.get("key_check") != "on":
        return f"/health says {health}"
    if company["date"] not in health.values():
        return f"/health gives another date than {company['date']}: {health}"
    if call(company["port"], "/admin/mark", key, "POST")[0] != 200:
        return "it does not take the key"
    if call(company["port"], "/admin/mark", method="POST")[0] != 401:
        return "it does not refuse a call without the key"
    return ""


def check(running: list, key: str) -> bool:
    """Wait until every company answers, saying so for each one. True when they all did."""
    start = time.monotonic()
    waiting = {company["folder"]: "it was not asked" for company, _ in running}
    stopped = {}
    while waiting and time.monotonic() - start < WAIT:
        for company, process in running:
            folder = company["folder"]
            if folder not in waiting:
                continue
            if process.poll() is not None:
                stopped[folder] = f"it stopped with code {process.returncode}"
                del waiting[folder]
                continue
            waiting[folder] = not_yet(company, key)
            if not waiting[folder]:
                del waiting[folder]
                print(f"  answered after {time.monotonic() - start:3.0f} s   http://localhost:{company['port']}   {company['name']}",
                      flush=True)
        if waiting:
            time.sleep(1)
    failed = {**stopped, **waiting}
    print(flush=True)
    print(f"{len(running) - len(failed)} of {len(running)} companies answered.", flush=True)
    for folder, reason in failed.items():
        print(f"  {folder} did not answer: {reason}", flush=True)
    return not failed


def main() -> None:
    # Some company names are not in English. A Windows console, or a file the output is sent to, may not hold every
    # letter: print what it can and never stop on a name. Output sent to a file is written as UTF-8.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace") if stream.isatty() else stream.reconfigure(encoding="utf-8", errors="replace")
    companies = json.loads((HERE / "companies.json").read_text(encoding="utf-8"))
    checking = "--check" in sys.argv[1:]
    wanted = [name for name in sys.argv[1:] if name != "--check"]
    unknown = [name for name in wanted if name not in {c["folder"] for c in companies}]
    if unknown:
        raise SystemExit(f"not a company here: {', '.join(unknown)}")
    chosen = [c for c in companies if not wanted or c["folder"] in wanted]

    key = os.environ.get("SIMULATED_COMPANIES_KEY", "").strip()
    made = not key
    if made:
        key = secrets.token_urlsafe(24)

    running = []
    try:
        for company in chosen:
            env = dict(os.environ)
            env[company["key_setting"]] = key
            env[company["date_setting"]] = company["date"]
            running.append((company, subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "main:app", "--port", str(company["port"]), "--log-level", "warning"],
                cwd=HERE / company["folder"], env=env)))
        if checking:
            raise SystemExit(0 if check(running, key) else 1)
        time.sleep(1)
        print(flush=True)
        for company, _ in running:
            print(f"  http://localhost:{company['port']}   {company['name']}   ({company['date_setting']}={company['date']})", flush=True)
        print(flush=True)
        print(f"The key for all of them: {key}" if made else "The key is the one in SIMULATED_COMPANIES_KEY.")
        print("Send it as the header X-API-Key. Each address lists its company's systems. Ctrl+C stops them all.", flush=True)
        while True:
            for company, process in running:
                if process.poll() is not None:
                    raise SystemExit(f"{company['folder']} stopped with code {process.returncode}")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for _, process in running:
            if process.poll() is None:
                process.terminate()
        for _, process in running:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
