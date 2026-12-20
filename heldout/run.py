"""Verify and measure the sealed held-out workloads."""

import argparse
from datetime import datetime, timezone
from difflib import SequenceMatcher
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
from random import Random
import signal
from statistics import median, quantiles
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from threading import Thread
from time import perf_counter_ns

from datasets import SEED, datasets

SUITE = Path(__file__).resolve().parent
RUST_FLAGS = ("--edition=2021", "-O")
VERSIONS = ("archived", "frozen", "python", "rust")


def hash_bytes(data):
    return sha256(data).hexdigest()


def capture(*command):
    return subprocess.check_output(command, text=True, timeout=30).strip()


def measure(command, stdin=None, pipe_data=None):
    def timeout(*_):
        raise TimeoutError(f"timed out: {command}")

    def feed(stream):
        try:
            with stream:
                for begin in range(0, len(pipe_data), 1_048_576):
                    stream.write(pipe_data[begin:begin + 1_048_576])
        except BrokenPipeError:
            return

    with TemporaryFile() as stdout, TemporaryFile() as stderr:
        if stdin is not None:
            stdin.seek(0)
        started = perf_counter_ns()
        with subprocess.Popen(
            command, stdin=subprocess.PIPE if pipe_data is not None else stdin,
            stdout=stdout, stderr=stderr,
        ) as child:
            writer = None
            alarm_before = signal.signal(signal.SIGALRM, timeout)
            signal.setitimer(signal.ITIMER_REAL, 60)
            try:
                if pipe_data is not None:
                    writer = Thread(target=feed, args=(child.stdin,))
                    writer.start()
                _, status, usage = os.wait4(child.pid, 0)
                elapsed = perf_counter_ns() - started
                child.returncode = os.waitstatus_to_exitcode(status)
            except BaseException:
                child.kill()
                child.wait()
                raise
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, alarm_before)
                if writer is not None:
                    writer.join()
        stderr.seek(0)
        if child.returncode:
            raise RuntimeError(f"{command!r} exited with {child.returncode}: {stderr.read()!r}")
        stdout.seek(0)
        return {
            "wall_ns": elapsed,
            "user_s": usage.ru_utime,
            "system_s": usage.ru_stime,
            "peak_rss_bytes": usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        }, stdout.read()


def ordered_rounds(commands, rounds, offset=0):
    names = list(commands)
    for number in range(rounds):
        start = (number + offset) % len(names)
        for name in names[start:] + names[:start]:
            yield number, name, commands[name]


def summarize(samples):
    return {
        name: {
            metric: {
                "min": min(values := [s[metric] for s in samples if s["implementation"] == name]),
                "median": median(values),
                "max": max(values),
            }
            for metric in ("wall_ns", "user_s", "system_s", "peak_rss_bytes")
        }
        for name in dict.fromkeys(s["implementation"] for s in samples)
    }


def git_state(root):
    return {
        "revision": capture("git", "-C", root, "rev-parse", "HEAD"),
        "status": capture("git", "-C", root, "status", "--porcelain"),
        "compiler_files": {
            name: hash_bytes((root / name).read_bytes())
            for name in ("llm", "llm_compiler.py", "runtime.rs")
        },
    }


def source_info(stem, encoder):
    info = {}
    for language, ext in (("llm", "llm"), ("python", "py"), ("rust", "rs")):
        paths = [SUITE / "workloads" / phase / f"{stem}.{ext}" for phase in ("initial", "edited")]
        sources = [path.read_bytes() for path in paths]
        tokens = [encoder.encode_ordinary(data.decode()) for data in sources]
        matcher = SequenceMatcher(None, *tokens, autojunk=False)
        churn = sum(i_end - i_start + j_end - j_start for tag, i_start, i_end, j_start, j_end
                    in matcher.get_opcodes() if tag != "equal")
        info[language] = {
            phase: {"bytes": len(data), "sha256": hash_bytes(data), "tokens": len(sequence)}
            for phase, data, sequence in zip(("initial", "edited"), sources, tokens)
        }
        info[language]["edit_token_churn"] = churn
    return info


def build_commands(stem, phase, args, directory):
    base = SUITE / "workloads" / phase / stem
    paths = {lang: directory / f"{stem}-{phase}-{lang}" for lang in ("archived", "frozen", "rust")}
    sources = {
        "archived": [args.archived / "llm", "build", base.with_suffix(".llm"), "-o", paths["archived"]],
        "frozen": [args.frozen / "llm", "build", base.with_suffix(".llm"), "-o", paths["frozen"]],
        "rust": [args.rustc, *RUST_FLAGS, base.with_suffix(".rs"), "-o", paths["rust"]],
    }
    commands = {lang: [paths[lang]] for lang in ("archived", "frozen")}
    commands["python"] = [args.python, base.with_suffix(".py")]
    commands["rust"] = [paths["rust"]]
    return sources, commands


def run_phase(stem, phase, cases, args, directory):
    builds, commands = build_commands(stem, phase, args, directory)
    build_samples = []
    for round_number, lang, command in ordered_rounds(builds, 3):
        metrics, _ = measure(command)
        build_samples.append({"round": round_number + 1, "implementation": lang, **metrics})
    result = {"build_samples": build_samples, "build_summary": summarize(build_samples), "cases": {}}
    for index, (label, fixture) in enumerate(cases.items()):
        expected = getattr(fixture, phase)
        transports = {"file": 12}
        if label == "large" and phase == "initial":
            transports["pipe"] = 8
        result["cases"][label] = {
            "input_bytes": len(fixture.stdin),
            "input_sha256": hash_bytes(fixture.stdin),
            "expected_stdout": expected.decode("ascii"),
            "runtime": {},
        }
        with TemporaryFile() as stdin:
            stdin.write(fixture.stdin)
            stdin.flush()
            for transport, repeats in transports.items():
                measurements = []
                for round_number, lang, command in ordered_rounds(commands, repeats + 1, index):
                    metrics, output = measure(
                        command, stdin if transport == "file" else None,
                        fixture.stdin if transport == "pipe" else None,
                    )
                    if output != expected:
                        raise ValueError(f"{stem}/{phase}/{label}/{lang}: {output!r} != {expected!r}")
                    measurements.append({
                        "round": round_number, "implementation": lang,
                        "stdout_sha256": hash_bytes(output), **metrics,
                    })
                warmups, samples = measurements[:len(commands)], measurements[len(commands):]
                result["cases"][label]["runtime"][transport] = {
                    "warmups": warmups, "samples": samples, "summary": summarize(samples),
                }
        print(f"Verified {stem}/{phase}/{label}", file=sys.stderr, flush=True)
    return result


def speed_scores(workloads, transport, comparator, target):
    cases = {name: task["initial"]["cases"]["large"]["runtime"][transport]
             for name, task in workloads.items()}
    ratios = {
        name: case["summary"][comparator]["wall_ns"]["median"] / case["summary"][target]["wall_ns"]["median"]
        for name, case in cases.items()
    }
    rounds = []
    for case in cases.values():
        by_round = {}
        for sample in case["samples"]:
            by_round.setdefault(sample["round"], {})[sample["implementation"]] = sample["wall_ns"]
        rounds.append(list(by_round.values()))
    rng = Random(SEED)
    resamples = []
    for _ in range(10_000):
        chosen = [rng.choices(group, k=len(group)) for group in rounds]
        resamples.append(math.exp(sum(
            math.log(median(pair[comparator] for pair in group) / median(pair[target] for pair in group))
            for group in chosen
        ) / len(chosen)))
    return {
        "geometric_mean": math.exp(sum(map(math.log, ratios.values())) / len(ratios)),
        "paired_round_bootstrap_95pct": [quantiles(resamples, n=40)[i] for i in (0, 38)],
        "case_ratios": ratios,
        "wins": sum(ratio > 1.05 for ratio in ratios.values()),
        "losses": sum(ratio < 1 / 1.05 for ratio in ratios.values()),
        "ties": sum(1 / 1.05 <= ratio <= 1.05 for ratio in ratios.values()),
    }


def main():
    from tiktoken import __version__ as tokenizer_version, get_encoding

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archived", type=Path, required=True)
    cli.add_argument("--frozen", type=Path, required=True)
    cli.add_argument("--python", type=Path, default=Path("/opt/homebrew/bin/python3"))
    cli.add_argument("--rustc", type=Path, default=Path.home() / ".cargo/bin/rustc")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    if args.output.exists():
        cli.error("output already exists")
    args.archived = args.archived.resolve()
    args.frozen = args.frozen.resolve()
    os.environ["PATH"] = os.pathsep.join((str(args.python.parent), str(args.rustc.parent), os.environ["PATH"]))
    encoder = get_encoding("o200k_base")
    manifest = (SUITE / "MANIFEST.sha256").read_bytes()
    for entry in manifest.decode("ascii").splitlines():
        digest, name = entry.split("  ", 1)
        if hash_bytes((SUITE / name).read_bytes()) != digest:
            raise ValueError(f"sealed file changed: {name}")
    fixture_lock = json.loads((SUITE / "FIXTURES.json").read_bytes())
    result = {
        "schema_version": 1,
        "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "manifest_sha256": hash_bytes(manifest),
        "revisions": {"archived": git_state(args.archived), "frozen": git_state(args.frozen)},
        "host": {
            "platform": platform.platform(),
            "processor": capture("sysctl", "-n", "machdep.cpu.brand_string")
            if sys.platform == "darwin" else platform.processor(),
            "logical_cpus": os.cpu_count(),
            "harness_python": f"{platform.python_implementation()} {platform.python_version()}",
            "baseline_python": capture(args.python, "--version"),
            "rustc": capture(args.rustc, "-vV"),
            "rustc_flags": RUST_FLAGS,
            "tokenizer": {"encoding": encoder.name, "tiktoken": tokenizer_version},
        },
    }
    with TemporaryDirectory(prefix="llm-heldout-run-") as scratch:
        directory = Path(scratch)
        result["workloads"] = {}
        for stem, cases in datasets():
            actual = {name: {key: hash_bytes(data) for key, data in vars(fixture).items()}
                      for name, fixture in cases.items()}
            if actual != fixture_lock[stem]:
                raise ValueError(f"generated fixtures changed: {stem}")
            result["workloads"][stem] = {
                "sources": source_info(stem, encoder),
                **{phase: run_phase(stem, phase, cases, args, directory) for phase in ("initial", "edited")},
            }
    result["scores"] = {
        transport: {
            f"{target}_vs_{comparator}": speed_scores(result["workloads"], transport, comparator, target)
            for target, comparator in (
                ("archived", "python"), ("archived", "rust"), ("frozen", "archived"),
                ("frozen", "python"), ("frozen", "rust"),
            )
        }
        for transport in ("file", "pipe")
    }
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
