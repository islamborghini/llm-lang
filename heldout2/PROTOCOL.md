# Final held-out evaluation protocol

Sealed manifest SHA-256: `add11302f5afb2937c808098627910049cd204f845b80ef579cd542cfa0a49ce`.

The 29-entry manifest covers four new prompts, four follow-up edits, 24 sources, a deterministic generator, generated fixture and answer digests, and the runner including its shared dependency. The fixture lock covers 24 inputs and 48 expected outputs. The sealed materials stay outside the shared working tree until the final compiler revision is fixed. The sources use the language documented at `6d0114a`. Archived LLM, CPython, and handwritten Rust matched all expected outputs in an untimed check. This is the final held-out suite regardless of the result.

## Comparison and measurements

This run uses the [first held-out protocol](../heldout/PROTOCOL.md) and measurement harness with new cases and a new archived revision. Build the same LLM source files with the clean archived compiler at `6d0114a` and the final frozen compiler. Use the same rustc version and `--edition=2021 -O` flags for both compilers and handwritten Rust. Run Python sources under CPython 3.14. The programs use matched algorithms and stdin semantics and idiomatic standard libraries.

Check all stdout byte for byte against the expected output. Primary measurements use a regular file for stdin, with one warmup and 12 timed rounds per case and source version. Initial large cases also use pipe-fed stdin, with one warmup and eight timed rounds. Rotate implementation order, launch a fresh child for every sample, record wall time and per-child user CPU, system CPU, and peak RSS with `wait4`, and measure three native builds separately. Retain raw observations and per-case ranges.

The primary score is the equal-weight geometric mean of the comparator's large-case wall median divided by frozen LLM's large-case wall median over the four initial workloads. Ratios in `[1/1.05, 1.05]` are ties. Report each task and aggregate against archived LLM, CPython, and Rust, with paired within-case bootstrap intervals. Aggregate outperformance requires all outputs to match and a primary score above 1.05 against each of CPython and Rust. Edited workload timings, smaller inputs, CPU, memory, and pipe timings are descriptive. Report total initial and edited source tokens and edit token churn separately using the same `o200k_base` tokenizer and `SequenceMatcher` settings as the first evaluation.

Report all outcomes and leave the sealed tasks, sources, and method fixed after the final compiler is chosen.
