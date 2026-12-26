"""Run the original held-out harness against this directory."""

from pathlib import Path

runner = Path(__file__).resolve().parent.parent / "heldout" / "run.py"
exec(compile(runner.read_bytes(), str(runner), "exec"))
