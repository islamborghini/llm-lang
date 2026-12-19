# llm-lang

llm-lang is an experimental language for testing how coding agents write and edit small programs with a restricted syntax and static types. Programs use Python-style indentation and the `.llm` extension. The compiler parses source with Python's `ast` module, checks types, and emits Rust 2021 for native compilation.

## Try it

Use Python 3.10 or later and a Rust toolchain with `rustc` on your `PATH`. No Python packages or Cargo project are required to use the compiler.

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
| `./llm run FILE` | Compile and execute a temporary binary with the current stdin and stdout. |
| `./llm build FILE -o PATH` | Write a native executable to `PATH`. |
| `./llm emit FILE` | Print the generated Rust source. |

## Language and experiments

The language covers typed functions, control flow, scalar values, homogeneous lists, and string-to-integer dictionaries. Its built-ins cover standard input, string processing, and printing. Python imports, classes, comprehensions, and Python library calls are outside the language. See the [quick reference](docs/guide.md) for syntax and built-ins.

The [benchmarks](benchmarks/) compare matched programs. The [authoring trial](trials/) uses matched prompts for initial implementations and follow-up edits.

Run the CLI integration tests with `python3 -m unittest discover -s integration`.
