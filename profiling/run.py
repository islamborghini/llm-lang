"""Profile the development benchmarks with regular-file stdin on macOS."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
import json
from math import isfinite
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.insert(0, str(ROOT / "benchmarks"))
from datasets import Case, SEED, datasets
from run import PYTHON_VERSION, RUST_FLAGS, WORKLOADS, ordered_rounds

TIME_METRICS = {
    "maximum resident set size": "max_rss_bytes",
    "peak memory footprint": "peak_footprint_bytes",
    "page reclaims": "page_reclaims",
    "page faults": "page_faults",
    "instructions retired": "instructions",
    "cycles elapsed": "cycles",
}
ALLOC_METRICS = (
    "alloc_calls", "realloc_calls", "dealloc_calls", "requested_bytes",
    "peak_live_bytes", "final_live_bytes",
)
COMPILER_FILES = ("llm", "llm_compiler.py", "runtime.rs")
WORKLOAD_NAMES = ("http_logs", "csv_revenue", "word_frequency", "sensor_windows")
EXPOSED_NAMES = ("maintenance", "flood_map", "trace_spans", "tariffs")
EXPOSED2_NAMES = ("production_plan", "parcel_prefix", "template_expansion", "sparse_rank")
EXPOSED_SUITES = {
    "exposed": ("heldout", EXPOSED_NAMES),
    "exposed2": ("heldout2", EXPOSED2_NAMES),
}


def capture(*command, text=True):
    return subprocess.check_output(command, cwd=ROOT, text=text, timeout=60)


def digest(data):
    return sha256(data).hexdigest()


def prepare_baseline(revision, directory):
    directory.mkdir()
    revision = capture("git", "rev-parse", "--verify", revision + "^{commit}").strip()
    for name in COMPILER_FILES:
        (directory / name).write_bytes(capture("git", "show", f"{revision}:{name}", text=False))
    return revision


def build(source, binary, rustc, allocator):
    rust_file = binary.with_suffix(".rs")
    if allocator:
        source, count = re.subn(r"(?m)^fn main\(\) \{", "fn profile_workload_main() {", source)
        if count != 1:
            raise SystemExit(f"{binary.name}: cannot find exactly one Rust entry point to instrument")
        source += "\n" + allocator
    rust_file.write_text(source, encoding="utf-8")
    subprocess.run([rustc, *RUST_FLAGS, rust_file, "-o", binary], check=True, timeout=60)


def measure(command, fixture, stdin_path, label, allocator=False):
    with stdin_path.open("rb") as stdin:
        start = perf_counter_ns()
        completed = subprocess.run(command, stdin=stdin, capture_output=True, timeout=60)
        elapsed = perf_counter_ns() - start
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode:
        raise SystemExit(f"{label}: exit {completed.returncode}\n{stderr}")
    if completed.stdout != fixture.expected:
        raise SystemExit(f"{label}: expected {fixture.expected!r}, got {completed.stdout!r}")
    if allocator:
        match = re.fullmatch(r"llm-allocator((?: [0-9]+){6})\n", stderr)
        if not match:
            raise SystemExit(f"{label}: invalid allocator counters\n{stderr}")
        metrics = dict(zip(ALLOC_METRICS, map(int, match[1].split()), strict=True))
        if metrics["final_live_bytes"] > metrics["peak_live_bytes"] or (
            metrics["peak_live_bytes"] > metrics["requested_bytes"]
        ):
            raise SystemExit(f"{label}: inconsistent allocator counters\n{stderr}")
    else:
        metrics = {
            TIME_METRICS[name]: int(value)
            for value, name in re.findall(r"^ *([0-9]+) +([^\n]+)$", stderr, re.M)
            if name in TIME_METRICS
        }
        if set(metrics) != set(TIME_METRICS.values()) or metrics["instructions"] == 0 or metrics["cycles"] == 0:
            raise SystemExit(f"{label}: missing macOS process counters\n{stderr}")
        metrics["elapsed_ns"] = elapsed
    return {**metrics, "stderr": stderr}


def profile_workload(name, fixtures, args, directory, baseline, current, workloads):
    plain = {}
    instrumented = {}
    allocator = Path(__file__).with_name("allocator.rs").read_text(encoding="utf-8")
    for language, source in (
        ("baseline", capture(sys.executable, baseline / "llm", "emit", workloads / f"{name}.llm")),
        ("current", capture(sys.executable, current / "llm", "emit", workloads / f"{name}.llm")),
        ("rust", (workloads / f"{name}.rs").read_text(encoding="utf-8")),
    ):
        binary = directory / f"{name}_{language}"
        counted = directory / f"{name}_{language}_alloc"
        build(source, binary, args.rustc, None)
        build(source, counted, args.rustc, allocator)
        plain[language] = ["/usr/bin/time", "-l", binary]
        instrumented[language] = [counted]
    plain["python"] = ["/usr/bin/time", "-l", args.python, workloads / f"{name}.py"]
    cases = {}
    for index, label in enumerate(("small", "large") if args.scaling else ("large",)):
        fixture = fixtures[label]
        stdin_path = directory / f"{name}_{label}.stdin"
        stdin_path.write_bytes(fixture.stdin)
        samples = [
            {"round": round_number - 1, "language": language, **measure(
                command, fixture, stdin_path, f"{name}/{label}/{language}",
            )}
            for round_number, language, command in ordered_rounds(plain, args.repeats + 1, index)
        ]
        # Run separately so atomic bookkeeping is never included in the timing results.
        allocations = [
            {"round": round_number, "language": language, **measure(
                command, fixture, stdin_path, f"{name}/{label}/{language}/allocator", allocator=True,
            )}
            for round_number, language, command in ordered_rounds(instrumented, args.allocator_repeats, index)
        ]
        summary = {
            language: {
                key: median(sample[key] for sample in samples if sample["round"] and sample["language"] == language)
                for key in (*TIME_METRICS.values(), "elapsed_ns")
            }
            for language in plain
        }
        cases[label] = {
            "input_bytes": len(fixture.stdin),
            "input_sha256": digest(fixture.stdin),
            "expected_stdout": fixture.expected.decode("ascii"),
            "samples": samples,
            "allocations": allocations,
            "median": summary,
        }
        times = " ".join(f"{lang} {metrics['elapsed_ns'] / 1e6:.2f} ms" for lang, metrics in summary.items())
        print(f"{name}/{label}: {times}", file=sys.stderr, flush=True)
    return cases


def exposed_cases(names, suite_root, generate):
    locked = json.loads((suite_root / "FIXTURES.json").read_bytes())
    for name, cases in generate():
        if name in names:
            for label, fixture in cases.items():
                if (digest(fixture.stdin) != locked[name][label]["stdin"]
                        or digest(fixture.initial) != locked[name][label]["initial"]):
                    raise SystemExit(f"{name}/{label}: differs from the locked initial fixture")
            yield name, {label: Case(fixture.stdin, fixture.initial) for label, fixture in cases.items()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--baseline", default="273355e", help="reference compiler Git revision")
    cli.add_argument("--repeats", type=int, default=9, help="macOS counter samples after one warmup")
    cli.add_argument("--allocator-repeats", type=int, default=3, help="separate allocator-counter samples")
    cli.add_argument("--python", default="/opt/homebrew/bin/python3")
    cli.add_argument("--rustc", default=Path.home() / ".cargo/bin/rustc")
    cli.add_argument("--suite", choices=("development", *EXPOSED_SUITES), default="development")
    cli.add_argument("--workload", action="append", choices=WORKLOAD_NAMES + EXPOSED_NAMES + EXPOSED2_NAMES)
    cli.add_argument("--scaling", action="store_true", help="include the existing small input alongside each large case")
    cli.add_argument("--max-allocation-ratio", type=float, help="fail if large current allocation calls exceed this multiple of Rust")
    args = cli.parse_args()
    if args.repeats < 1 or args.allocator_repeats < 1:
        cli.error("repeat counts must be positive")
    if args.max_allocation_ratio is not None and (
        not isfinite(args.max_allocation_ratio) or args.max_allocation_ratio <= 0
    ):
        cli.error("allocation ratio must be finite and positive")
    if platform.system() != "Darwin":
        cli.error("hardware counters require macOS /usr/bin/time -l")
    if args.output.exists() or not args.output.parent.is_dir():
        cli.error("output must be a new file in an existing directory")

    suite, names = EXPOSED_SUITES.get(args.suite, (None, WORKLOAD_NAMES))
    selected = args.workload or names
    if not set(selected) <= set(names):
        cli.error("selected workloads must belong to the specified suite")
    if suite:
        generator = import_module(f"{suite}.datasets")
        suite_root = ROOT / suite
        workloads = suite_root / "workloads" / "initial"
        cases = exposed_cases(selected, suite_root, generator.datasets)
        seed = generator.SEED
    else:
        workloads, cases, seed = WORKLOADS, datasets().items(), SEED
    compiler = {name: (ROOT / name).read_bytes() for name in COMPILER_FILES}
    result = {
        "schema_version": 1,
        "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "current_revision": capture("git", "rev-parse", "HEAD").strip(),
        "current_compiler_sha256": {name: digest(source) for name, source in compiler.items()},
        "workload_sha256": {
            f"{name}.{extension}": digest((workloads / f"{name}.{extension}").read_bytes())
            for name in selected
            for extension in ("llm", "py", "rs")
        },
        "host": {
            "platform": platform.platform(),
            "processor": capture("sysctl", "-n", "machdep.cpu.brand_string").strip(),
            "compiler_python": sys.version.split()[0],
            "baseline_python": capture(args.python, "-c", PYTHON_VERSION).strip(),
            "rustc": capture(args.rustc, "-vV").strip(),
        },
        "method": {
            "suite": args.suite, "seed": seed, "stdin": "regular file", "samples": args.repeats, "warmups": 1,
            "allocator_samples": args.allocator_repeats, "rust_flags": RUST_FLAGS,
            "allocation_ratio_limit": args.max_allocation_ratio,
        },
    }
    with TemporaryDirectory(prefix="llm-profile-") as scratch:
        directory = Path(scratch)
        baseline = directory / "baseline"
        result["baseline_revision"] = prepare_baseline(args.baseline, baseline)
        current = directory / "current"
        current.mkdir()
        for name, source in compiler.items():
            (current / name).write_bytes(source)
        result["workloads"] = {
            name: profile_workload(name, fixtures, args, directory, baseline, current, workloads)
            for name, fixtures in cases
            if name in selected
        }

    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    if args.max_allocation_ratio is not None:
        failures = []
        for name, cases in result["workloads"].items():
            samples = cases["large"]["allocations"]
            calls = [
                median(sample["alloc_calls"] + sample["realloc_calls"] for sample in samples if sample["language"] == language)
                for language in ("current", "rust")
            ]
            if calls[0] > args.max_allocation_ratio * calls[1]:
                failures.append(f"{name}: current {calls[0]} calls, Rust {calls[1]}, limit {args.max_allocation_ratio:g}×")
        if failures:
            raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
