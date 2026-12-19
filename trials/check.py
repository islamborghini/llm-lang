#!/usr/bin/env python3
"""Grade archived trial submissions and report individual outcomes as JSON."""

import argparse
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


TRIALS = Path(__file__).resolve().parent
ROOT = TRIALS.parent
EXTENSIONS = {"python": "py", "rust": "rs", "llm": "llm"}


def execute(command, timeout, input_text=None):
    try:
        result = subprocess.run(
            command,
            input=input_text.encode("utf-8") if input_text is not None else None,
            stdin=subprocess.DEVNULL if input_text is None else None,
            capture_output=True,
            cwd=ROOT,
            timeout=timeout,
        )
        return {
            "exit_code": result.returncode,
            "stdout": result.stdout.decode("utf-8", errors="replace"),
            "stderr": result.stderr.decode("utf-8", errors="replace"),
        }
    except subprocess.TimeoutExpired as error:
        return {
            "error": f"timed out after {timeout} seconds",
            "stdout": (error.stdout or b"").decode("utf-8", errors="replace"),
            "stderr": (error.stderr or b"").decode("utf-8", errors="replace"),
        }
    except OSError as error:
        return {"error": str(error)}


def grade(language, source, executable, fixtures):
    cases = [
        {"name": case["name"], "stdin": case["stdin"], "expected_stdout": case["stdout"]}
        for case in fixtures
    ]
    if not source.is_file():
        for case in cases:
            case["status"] = "missing_source"
        return {"build": None, "cases": cases}

    if language == "python":
        build = None
        command = [sys.executable, source]
    elif language == "rust":
        build = execute(["rustc", "--edition=2021", "-O", source, "-o", executable], 60)
        command = [executable]
    else:
        build = execute([ROOT / "llm", "build", source, "-o", executable], 60)
        command = [executable]

    for case in cases:
        if build is not None and build.get("exit_code") != 0:
            case["status"] = "build_error"
        else:
            actual = execute(command, 5, case["stdin"])
            if actual.get("exit_code") != 0:
                status = "execution_error"
            elif actual["stdout"] != case["expected_stdout"]:
                status = "wrong_output"
            else:
                status = "pass"
            case.update(status=status, actual=actual)
    return {"build": build, "cases": cases}


def tokenizer():
    try:
        import tiktoken

        return tiktoken.get_encoding("o200k_base"), None
    except (ImportError, OSError, ValueError) as error:
        return None, str(error)


def measure(path, encoding):
    if not path.is_file():
        return None, None
    data = path.read_bytes()
    stats = {"bytes": len(data)}
    tokens = None
    if encoding is not None:
        try:
            content = data.decode("utf-8")
        except UnicodeDecodeError:
            return stats, None
        tokens = encoding.encode(content, disallowed_special=())
        stats["tokens"] = len(tokens)
    return stats, tokens


def token_edit(initial, edited):
    if initial is None or edited is None:
        return None
    removed = added = 0
    for tag, old_start, old_end, new_start, new_end in difflib.SequenceMatcher(
        None, initial, edited, autojunk=False
    ).get_opcodes():
        if tag != "equal":
            removed += old_end - old_start
            added += new_end - new_start
    return {"removed": removed, "added": added, "total": removed + added}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compact", action="store_true", help="grade the compact-reference follow-up")
    compact = parser.parse_args().compact
    cargo_bin = str(Path.home() / ".cargo" / "bin")
    os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), cargo_bin])
    fixtures = json.loads((TRIALS / "fixtures.json").read_text(encoding="utf-8"))
    encoding, tokenization_error = tokenizer()
    guide, _ = measure(ROOT / "docs" / ("agent.md" if compact else "guide.md"), encoding)
    report = {"encoding": encoding.name if encoding else None, "guide": guide, "submissions": []}
    if tokenization_error:
        report["tokenization_error"] = tokenization_error

    with tempfile.TemporaryDirectory(prefix="llm-trials-") as directory:
        extensions = {"llm": "llm"} if compact else EXTENSIONS
        for language, extension in extensions.items():
            archive = TRIALS / ("compact" if compact else language)
            for task in fixtures["initial"]:
                submission = {"language": language, "task": task}
                tokenized = {}
                for stage, task_cases in fixtures.items():
                    source = archive / stage / f"{task}.{extension}"
                    executable = Path(directory) / f"{language}-{stage}-{task}"
                    stats, tokenized[stage] = measure(source, encoding)
                    submission[stage] = {
                        "source": str(source.relative_to(ROOT)),
                        "size": stats,
                        **grade(language, source, executable, task_cases[task]),
                    }
                submission["token_edit"] = token_edit(tokenized["initial"], tokenized["edited"])
                report["submissions"].append(submission)

    print(json.dumps(report, indent=2))
    return int(any(
        case["status"] != "pass"
        for submission in report["submissions"]
        for stage in fixtures
        for case in submission[stage]["cases"]
    ))


if __name__ == "__main__":
    sys.exit(main())
