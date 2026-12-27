"""Draw a run of the example as a moving picture of a terminal, or check the picture a copy holds.

The page of the companies in the published copy shows a picture of examples/mark_a_run.py running. This script
draws it. It runs the example from a written copy, keeps the lines the run printed, and writes an SVG file in
which those lines appear in a terminal. The lines are the run's own. The pace is not: the picture shows them at
reading speed, which is slower than they came.

Use:  python tools/published_copy/draw_a_run.py <folder of a written copy>
      It writes tools/published_copy/front/examples/mark_a_run.svg. Write the copy again to carry it there.

      python tools/published_copy/draw_a_run.py --check <folder of a written copy>
      It runs the example from the copy and says so if the copy's picture shows other lines than the run printed,
      or another number of companies. The port and the time of the change differ from run to run, so they are
      not compared.

The packages of demo-bank/requirements-dev.txt must be installed, as for the example itself.

The picture carries its own background, so it reads the same on a light page and on a dark one. Where a page does
not play the animation, or the reader has asked for less motion, it shows the end of the run.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import textwrap
from html import escape, unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from write_copy import HOME  # noqa: E402  the folder of a written copy that holds the companies and the example

FRONT = Path(__file__).resolve().parent / "front"
EXAMPLE = "examples/mark_a_run.py"
PICTURE = "examples/mark_a_run.svg"
ADDRESS = "github.com/katonic-dev/katonic-simulated-companies"

COLS = 100     # characters in one row of the terminal
ROWS = 24      # rows the picture shows at once
FONT = 13      # px
CHAR = 7.83    # px one character takes at that size in the widest of the usual monospace fonts
LINE = 19      # px from one row to the next
PAD = 18       # px around the text
BAR = 34       # px, the bar at the top of the window
FOOT = 46      # px, the bar at the bottom of the window, which holds the caption
WIDTH = round(PAD * 2 + COLS * CHAR)
SCREEN = PAD + ROWS * LINE + PAD // 2
HEIGHT = BAR + SCREEN + FOOT

SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono','DejaVu Sans Mono',monospace"

# A caption, and the words of the line it starts at. The first starts with the command.
CAPTIONS = [
    ("A simulated bank. It starts in seconds.", None),
    ("Every system is an MCP server and an API.", "The tools of the cards system"),
    ("A script plays the agent. It blocks a lost card, and a guessed argument is refused.", "What the agent did"),
    ("Then the bank says what was called and what changed. One record.", "What the bank says happened"),
]
CARD = " simulated companies to test AI agents on"

# What differs from one run to the next: the port the bank is given, and the time of the change.
PORT = re.compile(r"127\.0\.0\.1:\d+")
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)")
ROW = re.compile(r'<text class="l [^"]*"[^>]*>(.*?)</text>')
TAG = re.compile(r"<[^>]+>")


def run_the_example(home: Path) -> list[str]:
    done = subprocess.run([sys.executable, EXAMPLE], cwd=home, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise SystemExit(f"STOP: the example ended with code {done.returncode}.\n"
                         f"{done.stdout[-600:]}\n{done.stderr[-600:]}")
    return done.stdout.splitlines()


def rows_of(line: str) -> list[str]:
    """One printed line as the rows a terminal of COLS characters shows it in."""
    if len(line) <= COLS:
        return [line]
    indent = len(line) - len(line.lstrip(" "))
    return textwrap.wrap(line, width=COLS, initial_indent="", subsequent_indent=" " * (indent + 4),
                         break_long_words=True, break_on_hyphens=False, drop_whitespace=True) or [line]


def pace(line: str, before: str) -> float:
    """Seconds before a line appears. Longer where a reader has something to take in."""
    said = line.strip()
    if not said:
        return 0.5
    if line.startswith("  ") and not line.startswith("   ") and said.endswith(")"):
        return 1.0                      # the agent calls a tool
    if said.startswith(("answered", "refused", "applied")) and line.startswith("      "):
        return 0.55                     # what came back
    if before.strip().startswith("refused"):
        return 1.3                      # time to read the refusal
    if not line.startswith(" "):
        return 0.6                      # a new part of the run
    return 0.2


def colour(line: str) -> str:
    said = line.strip()
    if said.startswith("The run passes") or said == "applied" or " applied " in line:
        return "good"
    if said.startswith("The run fails"):
        return "bad"
    if said.startswith("refused") or " refused " in line:
        return "warn"
    if line and not line.startswith(" "):
        return "head"
    return "text"


def percent(seconds: float, whole: float) -> str:
    return f"{100 * seconds / whole:.2f}%"


def draw(lines: list[str], count: int) -> str:
    # ---- when each row appears
    shown = []          # (second it appears, colour, text of the row)
    starts = {}         # words a caption starts at -> second
    clock, before = 0.9, ""
    shown.append((clock, "prompt", f"python {EXAMPLE}"))
    clock += 1.4        # the bank starts
    for line in lines:
        clock += pace(line, before)
        for words in (w for _, w in CAPTIONS if w and line.startswith(w)):
            starts[words] = clock
        for row in rows_of(line):
            shown.append((clock, colour(line), row))
        before = line
    last = clock
    card = last + 3.8   # the closing card is up
    whole = card + 4.2  # and the picture starts again
    end = max(0, len(shown) - ROWS) * LINE      # px the rows have moved up by the end of the run

    # ---- the styles. With no animation every row shows, at the end of the run; the keyframes hide a row until
    # ---- its moment. So a page that does not play the animation shows the end of the run, not an empty window.
    moments = sorted({second for second, _, _ in shown})
    name = {second: f"m{n}" for n, second in enumerate(moments)}
    css = [
        f".l{{font:{FONT}px {MONO};white-space:pre;animation-duration:{whole:.2f}s;"
        "animation-timing-function:step-end;animation-iteration-count:infinite}",
        ".text{fill:#c9d1d9}.head{fill:#ffffff;font-weight:600}.good{fill:#56d364}.warn{fill:#e3b341}"
        ".bad{fill:#f85149}.prompt{fill:#ffffff}.dim{fill:#8b949e}",
        f".scroll{{transform:translateY(-{end}px);animation:scroll {whole:.2f}s step-end infinite}}",
        f".cap{{font:15px {SANS};fill:#e6edf3;opacity:0;animation-duration:{whole:.2f}s;"
        "animation-timing-function:linear;animation-iteration-count:infinite}",
        f".c{len(CAPTIONS) - 1}{{opacity:1}}",
        f".card{{opacity:0;animation:card {whole:.2f}s linear infinite}}",
        f".big{{font:600 24px {SANS};fill:#ffffff}}.small{{font:15px {SANS};fill:#c9d1d9}}",
        f".bar{{font:12px {SANS};fill:#8b949e}}",
    ]
    for second in moments:
        css.append(f"@keyframes {name[second]}{{0%{{opacity:0}}{percent(second, whole)}{{opacity:1}}100%{{opacity:1}}}}"
                   f".{name[second]}{{animation-name:{name[second]}}}")

    # ---- the scroll: when a row would fall below the last one shown, everything moves up
    steps, moved = ["0%{transform:translateY(0)}"], 0
    for index, (second, _, _) in enumerate(shown):
        need = max(0, index - ROWS + 1)
        if need > moved:
            moved = need
            point = f"{percent(second, whole)}{{transform:translateY(-{moved * LINE}px)}}"
            if steps[-1].split("{")[0] == point.split("{")[0]:
                steps[-1] = point       # several rows at one moment: one move
            else:
                steps.append(point)
    steps.append(f"100%{{transform:translateY(-{moved * LINE}px)}}")
    css.append(f"@keyframes scroll{{{''.join(steps)}}}")

    # ---- the captions, one after the other in the bar at the bottom, and the closing card
    marks = [0.4] + [starts.get(words, last) for _, words in CAPTIONS[1:]] + [card - 0.6]
    for n in range(len(CAPTIONS)):
        a, b = marks[n], marks[n + 1]
        css.append(f"@keyframes c{n}{{0%{{opacity:0}}{percent(a, whole)}{{opacity:0}}{percent(a + 0.4, whole)}{{opacity:1}}"
                   f"{percent(b - 0.3, whole)}{{opacity:1}}{percent(b, whole)}{{opacity:0}}100%{{opacity:0}}}}"
                   f".c{n}{{animation-name:c{n}}}")
    css.append(f"@keyframes card{{0%{{opacity:0}}{percent(card - 0.6, whole)}{{opacity:0}}{percent(card, whole)}{{opacity:1}}"
               "100%{opacity:1}}")
    css.append("@media (prefers-reduced-motion:reduce){.l,.cap,.card,.scroll{animation:none!important}}")

    # ---- the picture
    half = WIDTH / 2
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        'role="img" aria-labelledby="t d">',
        '<title id="t">A run of the example with no model</title>',
        f'<desc id="d">A terminal runs {EXAMPLE}. A simulated bank starts. A script plays the agent: it lists the '
        'tools of the cards system, blocks the lost card ending 4821 through MCP, and one guessed argument is '
        'refused. Then the bank lists the three calls and the one record that changed, and the run passes.</desc>',
        f"<style>{''.join(css)}</style>",
        f'<defs><clipPath id="window"><rect width="{WIDTH}" height="{HEIGHT}" rx="8"/></clipPath>'
        f'<clipPath id="screen"><rect y="{BAR}" width="{WIDTH}" height="{SCREEN}"/></clipPath></defs>',
        '<g clip-path="url(#window)">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#0d1117"/>',
        f'<rect width="{WIDTH}" height="{BAR}" fill="#161b22"/>',
        '<circle cx="20" cy="17" r="6" fill="#484f58"/><circle cx="40" cy="17" r="6" fill="#484f58"/>'
        '<circle cx="60" cy="17" r="6" fill="#484f58"/>',
        f'<text class="bar" x="{half:.0f}" y="21" text-anchor="middle">a simulated bank, on a laptop</text>',
        '<g clip-path="url(#screen)"><g class="scroll">',
    ]
    for index, (second, kind, row) in enumerate(shown):
        y = BAR + PAD + index * LINE + FONT
        if kind == "prompt":
            words = f'<tspan class="dim">$ </tspan>{escape(row)}'
        else:
            words = escape(row)
        out.append(f'<text class="l {kind} {name[second]}" x="{PAD}" y="{y}" xml:space="preserve">{words}</text>')
    out.append("</g></g>")
    out.append(f'<rect y="{BAR + SCREEN}" width="{WIDTH}" height="{FOOT}" fill="#161b22"/>')
    for n, (words, _) in enumerate(CAPTIONS):
        out.append(f'<text class="cap c{n}" x="{half:.0f}" y="{BAR + SCREEN + FOOT / 2 + 5:.0f}" '
                   f'text-anchor="middle">{escape(words)}</text>')
    middle = BAR + (HEIGHT - BAR) / 2
    out.append(f'<g class="card"><rect y="{BAR}" width="{WIDTH}" height="{HEIGHT - BAR}" fill="#0d1117"/>'
               f'<text class="big" x="{half:.0f}" y="{middle - 6:.0f}" text-anchor="middle">{count}{CARD}</text>'
               f'<text class="small" x="{half:.0f}" y="{middle + 26:.0f}" text-anchor="middle">'
               f'Apache-2.0 · {ADDRESS}</text></g>')
    out.append("</g>")
    out.append(f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="7.5" fill="none" stroke="#30363d"/>')
    out.append("</svg>")
    print(f"{len(lines)} printed lines, {len(shown)} rows, {moved} rows scrolled, {whole:.1f} seconds, "
          f"{WIDTH} by {HEIGHT} px")
    return "\n".join(out) + "\n"


def any_run(row: str) -> str:
    """A row without what differs from one run to the next."""
    return TIME.sub("<time>", PORT.sub("127.0.0.1:<port>", row))


def check(home: Path, lines: list[str], count: int) -> int:
    held = home / PICTURE
    if not held.is_file():
        print(f"The copy has no {PICTURE}.")
        return 1
    picture = held.read_text(encoding="utf-8")
    shows = [any_run(unescape(TAG.sub("", found))) for found in ROW.findall(picture)]
    printed = [any_run(row) for row in [f"$ python {EXAMPLE}"] + [row for line in lines for row in rows_of(line)]]
    said = re.search(r">(\d+)" + re.escape(CARD) + "<", picture)
    wrong = []
    if shows != printed:
        at = next((n for n, (a, b) in enumerate(zip(shows, printed)) if a != b), min(len(shows), len(printed)))
        wrong.append(f"row {at + 1} of the picture is not what the example printed.\n"
                     f"    the picture: {shows[at] if at < len(shows) else '(no row)'}\n"
                     f"    the example: {printed[at] if at < len(printed) else '(no row)'}")
    if not said or int(said.group(1)) != count:
        wrong.append(f"the last card of the picture says {said.group(1) if said else 'no number of'} companies, "
                     f"and the copy holds {count}.")
    if wrong:
        print("The picture does not show this run:\n  - " + "\n  - ".join(wrong))
        print("\nDraw it again: python tools/published_copy/draw_a_run.py <folder of a written copy>")
        return 1
    print(f"The picture shows what the example printed: {len(printed)} rows, and {count} companies on its last card.")
    return 0


def main() -> int:
    args = sys.argv[1:]
    checking = args[:1] == ["--check"]
    if checking:
        args = args[1:]
    if len(args) != 1:
        raise SystemExit(__doc__)
    copy = Path(args[0]).resolve()
    home = copy / HOME
    if not (home / EXAMPLE).is_file() or not (home / "companies.json").is_file():
        raise SystemExit(f"STOP: {copy} is not a written copy: it has no {HOME}/{EXAMPLE} or no {HOME}/companies.json")
    count = len(json.loads((home / "companies.json").read_text(encoding="utf-8")))
    lines = run_the_example(home)
    if checking:
        return check(home, lines, count)
    picture = draw(lines, count)
    target = FRONT / PICTURE
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(picture)
    print(f"written to {target}, {len(picture.encode('utf-8')):,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
