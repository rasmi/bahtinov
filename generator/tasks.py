"""The short commands, such as "uv run build". pyproject.toml lists them.

GitHub Actions runs the same ones, one per step. They work on
configs/stowaway92.toml, and only redo what is out of date.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = "configs/stowaway92.toml"
SUMMARY = ROOT / "output" / "stowaway92" / "summary.json"


def _run(*command: str) -> None:
    r = subprocess.run([sys.executable, *command], cwd=ROOT)
    if r.returncode:
        raise SystemExit(r.returncode)


def build() -> None:
    """CAD files, drawing and 3D previews."""
    _run("generator/build.py", CONFIG)
    _run("generator/tools/keep_unchanged.py")
    _run("generator/render_stl.py")


def check() -> None:
    """Can the design be made, and will it fit?"""
    _run("generator/tools/check_design.py")


def slice() -> None:
    """G-code, and the print times in the README and release notes."""
    _run("generator/slice.py")
    _run("generator/tools/print_times.py")


def simulate() -> None:
    """Diffraction simulation, if the optics changed."""
    from build import simulation_is_current

    if simulation_is_current(json.loads(SUMMARY.read_text())):
        print("The simulation is up to date.")
    else:
        print("Simulating the star images. This takes about 5 minutes.", flush=True)
        _run("generator/build.py", CONFIG, "--sim")
        _run("generator/tools/keep_unchanged.py")


def check_focus() -> None:
    """Does the focus tool still measure real and simulated stars correctly?"""
    _run("generator/focus_offset.py", "examples/star_64125.png",
         "--config", "examples/star_64125.toml")
    _run("generator/tools/check_focus_offset.py")


def all() -> None:
    for task in (build, check, simulate, slice, check_focus):
        print(f"\n== {task.__name__.replace('_', '-')}: {task.__doc__ or ''}", flush=True)
        task()
