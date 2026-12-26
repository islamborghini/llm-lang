# llm-lang

llm-lang is an experimental language for coding agents writing and editing small programs. It aims for compact source, a small set of language rules, and short feedback loops from source-located diagnostics and function outlines. Programs use Python-style indentation and the `.llm` extension. The compiler parses source with Python's `ast` module, checks types, and emits Rust 2021 for native compilation.

## Try it

Use Python 3.10 or later. For `run` and `build`, install a Rust toolchain with `rustc` on your `PATH` or at `~/.cargo/bin/rustc`. The compiler uses the Python and Rust standard libraries. [Cross-compilation notes](docs/portability.md).

```python
def count_at_least(values: list[int], minimum: int) -> int:
    count = 0
    for value in values:
        if value >= minimum:
            count += 1
    return count

print(count_at_least([7, 12, 19], 10))
```

```sh
./llm check examples/primes.llm
./llm run examples/primes.llm
printf 'WARN: disk full\nINFO: started\nWARN: retrying\n' | ./llm run examples/log_counts.llm
```

The log example prints each normalized level and its count, sorted by level.

```text
info 1
warn 2
```

## Commands

| Command | Behavior |
| --- | --- |
| `./llm check FILE` | Check source and report diagnostics. Add `--json` for machine-readable diagnostics. |
| `./llm outline FILE` | Print compact JSON with function signatures and source line ranges. See [outline format](docs/outline.md). |
| `./llm run FILE` | Compile and execute a temporary binary with the current stdin and stdout. |
| `./llm build FILE -o PATH` | Write a native executable to `PATH`. |
| `./llm emit FILE` | Print the generated Rust source. |

## Language

The language has typed functions, control flow, scalar values, homogeneous lists, [string sets](docs/sets.md), and string-to-integer dictionaries. Variables keep their first assigned type. Updates such as `+=` are supported. The `int` type is signed 64-bit, and arithmetic wraps on overflow. Integer `//` rounds toward negative infinity, `%` uses the divisor's sign for a nonzero remainder, and division by zero fails at runtime. Built-ins cover stdin, string processing, and printing. Python imports, classes, comprehensions, and Python library calls are outside the language. See the [language guide](docs/guide.md) and the [compact agent reference](docs/agent.md).

## Evaluation

The [performance diagnosis](diagnosis/README.md) traces source edits, compiler startup, input delivery, CPU instructions and heap allocations. The [profiling notes](profiling/measurement.md) explain how to reproduce the measurements and which builds include allocator instrumentation.

### Held-out workloads

**llm-lang beat CPython on all eight initial large tasks. Handwritten Rust was faster overall in both evaluations.** Each suite tested four different tasks with a follow-up edit for each. All measured runs and warmups matched the expected output.

| Evaluation | Compiler | Correct invocations | Speed vs CPython | Speed vs Rust | Wins / ties / losses vs Rust |
| --- | --- | ---: | ---: | ---: | ---: |
| [First](heldout/README.md) | `6d0114a` | 2,744 / 2,744 | 5.795× | 0.598× | 1 / 0 / 3 |
| [Final](heldout2/README.md) | `ebd5ab3` | 2,640 / 2,640 | 5.366× | 0.597× | 1 / 1 / 2 |

Speed is the geometric mean of comparator time divided by llm-lang time, using median wall times for the four initial large inputs on one Apple M1 Pro. A ratio above 1.05 counts as a win. Build times are separate. The [first suite replay](diagnosis/README.md#replaying-the-exposed-programs) showed a 1.45× speedup after optimization. The [final comparison](heldout2/results.json) measured both compiler revisions on fresh tasks and found a 1.006× speedup, within the tie range.

The final suite used 764 initial source tokens and 212 tokens added or removed for llm-lang, compared with 607 and 175 for Python and 988 and 277 for Rust. These are counts for matched implementations. The separate writing trial below measures independently submitted programs.

### Original writing and editing trial

In one blind trial, an agent per language wrote and revised three stdin/stdout programs. Every language passed all 30 cases across both stages.

| Language | Initial source tokens | Edited source tokens | Added + removed tokens |
| --- | ---: | ---: | ---: |
| Python | 176 | 308 | 156 |
| Rust | 358 | 513 | 175 |
| llm-lang | 229 | 395 | 216 |

The llm-lang agent received the 795-token language guide separately. These counts measure source and edits under `o200k_base` for one submission per language. Model API usage also includes prompts, reasoning, and output. A separate llm-lang session used the 280-token reference and passed all 30 cases. See the [trial method and raw results](trials/README.md) and the [compact-reference follow-up](trials/README.md#compact-reference-follow-up).

### Archived development benchmarks

These measurements predate the compiler optimizations. Each cell shows median wall time in milliseconds on an Apple M1 Pro, including process startup and piped I/O. See the [original method and full results](benchmarks/README.md) and the [before and after comparison](diagnosis/README.md#transport-check).

| Workload | llm-lang | CPython | Rust |
| --- | ---: | ---: | ---: |
| HTTP logs | 105.84 | 222.86 | 91.93 |
| CSV revenue | 72.95 | 231.00 | 63.46 |
| Word frequency | 153.62 | 216.53 | 119.77 |
| Sensor windows | 12.98 | 152.48 | 12.12 |

## Tests

```sh
python3 -m unittest discover -s tests
python3 -m unittest discover -s integration
```
