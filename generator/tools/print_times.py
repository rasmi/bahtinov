"""Copy the print time and weight from each G-code file into the README and release notes.

"uv run slice" does this after slicing. It updates "About 2 h 13 min and 34 g" (or just the time) on the line that names
the G-code file.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = [ROOT / "README.md", ROOT / ".github" / "release-notes.md"]
ABOUT = re.compile(r"About (?:\d+ h )?\d+ min( and \d+ g)?")


def estimate(gcode: str) -> tuple[str, str]:
    time = re.search(r"^; estimated printing time \(normal mode\) = (.+)$", gcode, re.M)[1]
    grams = re.search(r"^; total filament used \[g\] = ([\d.]+)", gcode, re.M)[1]
    unit = {"d": 1440, "h": 60, "m": 1, "s": 1 / 60}
    minutes = round(sum(int(n) * unit[u] for n, u in re.findall(r"(\d+)([dhms])", time)))
    h, m = divmod(minutes, 60)
    return f"{h} h {m} min" if h else f"{m} min", f"{round(float(grams))} g"


def main() -> None:
    texts = {doc: doc.read_text(encoding="utf-8").split("\n") for doc in DOCS}
    for path in sorted((ROOT / "output" / "stowaway92" / "gcode").glob("*.gcode")):
        time, grams = estimate(path.read_text())
        print(f"{path.name}: {time}, {grams}")
        for doc, lines in texts.items():
            rows = [i for i, line in enumerate(lines) if f"{path.name}`" in line]
            if not any(ABOUT.search(lines[i]) for i in rows):
                raise SystemExit(f'{doc.name} has no "About … min" for {path.name}')
            for i in rows:
                lines[i] = ABOUT.sub(
                    lambda m: f"About {time}" + (f" and {grams}" if m[1] else ""), lines[i])
    for doc, lines in texts.items():
        new = "\n".join(lines)
        if new != doc.read_text(encoding="utf-8"):
            doc.write_text(new, encoding="utf-8")
            print(f"updated {doc.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
