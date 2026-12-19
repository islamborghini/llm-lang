"""Measure matched programs and check every run against independent answers."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
from shutil import which
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from datasets import SEED, datasets

ROOT = Path(__file__).resolve().parent.parent
WORKLOADS = ROOT / "benchmarks" / "workloads"
RUST_FLAGS = ("--edition=2021", "-O")
PYTHON_VERSION = "import platform; print(platform.python_implementation(), platform.python_version())"


def capture(*command):
    return subprocess.check_output(command, cwd=ROOT, text=True, timeout=30).strip()


def measure(command, data=None):
    started = perf_counter_ns()
    completed = subprocess.run(command, input=data, capture_output=True, cwd=ROOT, timeout=60)
    elapsed = perf_counter_ns() - started
    if completed.returncode:
        diagnostic = completed.stderr.decode(errors="replace").strip()
        raise SystemExit(f"{command[0]} exited with status {completed.returncode}\n{diagnostic}")
    return elapsed, completed.stdout


def ordered_rounds(commands, rounds, offset=0):
    names = list(commands)
    for number in range(rounds):
        start = (number + offset) % len(names)
        for name in names[start:] + names[:start]:
            yield number + 1, name, commands[name]


def summarize(samples):
    by_language = {}
    for sample in samples:
        by_language.setdefault(sample["language"], []).append(sample["elapsed_ns"])
    return {
        name: {"median_ns": median(times), "min_ns": min(times), "max_ns": max(times)}
        for name, times in by_language.items()
    }


def run_workload(name, cases, args, rustc, directory, encoder):
    languages = ("python", "rust") if args.baseline_only else ("llm", "python", "rust")
    paths = {
        "llm": WORKLOADS / f"{name}.llm",
        "python": WORKLOADS / f"{name}.py",
        "rust": WORKLOADS / f"{name}.rs",
    }
    binaries = {language: directory / f"{name}-{language}" for language in ("llm", "rust")}
    build_commands = {"rust": [rustc, *RUST_FLAGS, paths["rust"], "-o", binaries["rust"]]}
    commands = {"python": [args.python, paths["python"]], "rust": [binaries["rust"]]}
    if "llm" in languages:
        build_commands["llm"] = [ROOT / "llm", "build", paths["llm"], "-o", binaries["llm"]]
        commands = {"llm": [binaries["llm"]], **commands}

    sources = {}
    for language in languages:
        source = paths[language].read_bytes()
        sources[language] = {"bytes": len(source), "sha256": sha256(source).hexdigest()}
        if encoder:
            sources[language]["tokens"] = len(encoder.encode_ordinary(source.decode("utf-8")))

    builds = []
    for round_number, language, command in ordered_rounds(build_commands, args.build_repeats):
        elapsed, _ = measure(command)
        builds.append({"round": round_number, "language": language, "elapsed_ns": elapsed})
    result = {"sources": sources, "build_samples": builds, "build_summary": summarize(builds), "cases": {}}

    for index, (label, fixture) in enumerate(cases.items()):
        samples = []
        for number, language, command in ordered_rounds(commands, args.repeats + 1, index):
            elapsed, stdout = measure(command, fixture.stdin)
            if stdout != fixture.expected:
                raise SystemExit(f"{name}/{label} ({language}) expected {fixture.expected!r}, got {stdout!r}")
            samples.append({"round": number - 1, "language": language, "elapsed_ns": elapsed})
        warmup = samples[: len(commands)]
        samples = samples[len(commands) :]
        result["cases"][label] = {
            "input_bytes": len(fixture.stdin),
            "input_sha256": sha256(fixture.stdin).hexdigest(),
            "expected_stdout": fixture.expected.decode("ascii"),
            "warmup": warmup,
            "samples": samples,
            "summary": summarize(samples),
        }
        print(f"Verified {name}/{label}", file=sys.stderr)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", required=True, type=Path, help="new file for raw JSON results")
    cli.add_argument("--repeats", type=int, default=9, help="timed runs per case and language")
    cli.add_argument("--build-repeats", type=int, default=3, help="build runs per workload and language")
    cli.add_argument("--baseline-only", action="store_true", help="run the Python and Rust baselines")
    cli.add_argument("--python", default=sys.executable, help="interpreter for Python workloads")
    cli.add_argument("--tokens", action="store_true", help="also count source tokens with tiktoken")
    args = cli.parse_args()
    if args.repeats < 1 or args.build_repeats < 1:
        cli.error("repeat counts must be positive")
    if args.output.exists():
        cli.error("output already exists")
    if not args.output.parent.is_dir():
        cli.error("output directory does not exist")
    executable = which(args.python)
    if not executable:
        cli.error("Python interpreter is not executable")
    args.python = Path(executable).absolute()

    rustc = which("rustc") or Path.home() / ".cargo" / "bin" / "rustc"
    encoder = None
    token_config = None
    if args.tokens:
        import tiktoken

        encoder = tiktoken.get_encoding("o200k_base")
        token_config = {"encoding": encoder.name, "tiktoken": tiktoken.__version__}
    result = {
        "schema_version": 1,
        "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "revision": capture("git", "rev-parse", "HEAD"),
        "dirty_checkout": bool(capture("git", "status", "--porcelain")),
        "host": {
            "platform": platform.platform(),
            "processor": capture("sysctl", "-n", "machdep.cpu.brand_string")
            if platform.system() == "Darwin"
            else platform.processor(),
            "harness_python": f"{platform.python_implementation()} {platform.python_version()}",
            "baseline_python": capture(args.python, "-c", PYTHON_VERSION),
            "rustc": capture(rustc, "-vV"),
        },
        "method": {
            "runtime_samples": args.repeats,
            "warmups_per_case": 1,
            "build_samples": args.build_repeats,
            "rust_flags": RUST_FLAGS,
            "input_seed": SEED,
            "tokenizer": token_config,
        },
    }
    if not args.baseline_only:
        result["host"]["compiler_python"] = capture("python3", "-c", PYTHON_VERSION)
    with TemporaryDirectory(prefix="llm-benchmark-") as directory:
        result["workloads"] = {
            name: run_workload(name, cases, args, rustc, Path(directory), encoder)
            for name, cases in datasets().items()
        }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
