"""Start the simulated companies, each on its own port, each on the date its tests use.

Use:  python start_all.py                     every company
      python start_all.py demo-bank demo-health   these two

Install the packages once: pip install -r demo-bank/requirements.txt (every company uses the same ones).
All the companies get one key. Set SIMULATED_COMPANIES_KEY to choose it; left unset, a key is made and printed
once. Stop them all with Ctrl+C.
"""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    companies = json.loads((HERE / "companies.json").read_text(encoding="utf-8"))
    wanted = sys.argv[1:]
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
