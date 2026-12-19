# Benchmarks

These workloads compare executable programs that read the same generated input and produce byte-for-byte identical output. The dataset generator computes the expected result before timing. It uses the generated records directly for the log and revenue answers, sort-and-group for the word counts, and an explicit sum for each sensor window. Hand-written cases cover empty input, missing final newlines, blank rows, HTTP 499 and 500, refunds and payment state, word-frequency ties, and incomplete and negative sensor windows.

| Workload | Task | Small input | Large input |
|---|---|---:|---:|
| HTTP logs | Count requests, 5xx responses, and bytes sent in those responses | 2,000 requests | 300,000 requests |
| CSV revenue | Count paid orders and their units and sum revenue after refunds in integer cents | 2,000 orders | 300,000 orders |
| Word frequency | Count total and distinct words, and find the most frequent word with lexical tie-breaking | 800 rows | 200,000 rows, 1.4 million words |
| Sensor windows | Count complete 32-reading windows, count averages at or above 50, and report the peak floor-rounded average | 2,000 readings | 300,000 readings |

The synthetic inputs use a fixed seed. Log fields use single spaces, the revenue CSV uses unquoted fields without embedded commas, and the word-frequency text uses ASCII words separated by spaces or newlines. All programs read all their input before processing. The handwritten Rust baselines borrow fields from the input and use the same edition and optimization level as the compiler backend. The Python word counter uses the standard library’s `Counter`.

## Reproduce

From the repository root, with Python 3 and Rust installed:

```sh
python3 benchmarks/run.py --output /tmp/llm-benchmark.json
```

Use a new output path for each run. The harness keeps the raw sample order, compiler and interpreter versions, host details, build times, runtime times, source and input SHA-256 digests, and expected stdout for every case. Use `--baseline-only` to run Python and Rust on their own, or set `--repeats` and `--build-repeats` to change the sample counts. Use `--python` to run the Python workloads with a different interpreter from the harness.

To include source token counts, install the optional tokenizer in a temporary virtual environment:

```sh
bench_env=$(mktemp -d)
python3 -m venv "$bench_env"
"$bench_env/bin/python" -m pip install tiktoken==0.12.0
"$bench_env/bin/python" benchmarks/run.py --tokens --output /tmp/llm-benchmark-tokens.json
```

The tokenizer counts the exact UTF-8 workload files using `o200k_base`. These counts compare source length under one encoding. Model API billing also depends on prompts, reasoning, generated output, caching, and the model’s pricing.

## Timing

The harness runs one warmup and nine timed runs per language and case by default, rotating the language order between rounds. Runtime is elapsed wall-clock time for a fresh child process with piped stdin and stdout. It includes launch, input reading, parsing, computation, and output. The empty cases show the fixed costs for these particular programs. Timings depend on the host, interpreter, and compiler versions. Within one run, each program is built before its runtime samples. The default three build samples measure the whole build command, including compiler startup. Python runs directly and has no separate build sample.

## Recorded results

The final run verified all 18 cases for all three implementations on an Apple M1 Pro with macOS 15.7.4, CPython 3.14.3 for the Python workloads, and Rust 1.96.0. The preliminary run used the same workload sources and inputs on the first working compiler, with three runtime samples per case and one build sample per native implementation. Both files retain sample order, warmups, and the exact revisions. [Final raw samples](results/final.json), [preliminary raw samples](results/preliminary.json).

### Runtime

Final median wall time in milliseconds.

| Workload | Input | LLM | CPython | Rust |
|---|---|---:|---:|---:|
| HTTP logs | small | 3.64 | 20.83 | 4.06 |
| HTTP logs | large | 105.84 | 222.86 | 91.93 |
| CSV revenue | small | 3.14 | 20.70 | 3.56 |
| CSV revenue | large | 72.95 | 231.00 | 63.46 |
| Word frequency | small | 3.37 | 20.37 | 3.71 |
| Word frequency | large | 153.62 | 216.53 | 119.77 |
| Sensor windows | small | 2.65 | 20.02 | 2.98 |
| Sensor windows | large | 12.98 | 152.48 | 12.12 |

On the large inputs, LLM was 1.41–11.75× as fast as CPython and took 1.07–1.28× the wall time of handwritten Rust. The first working LLM compiler took 1.85–2.80× the final LLM wall time on those same inputs. The small-input medians are close to their empty-input medians, so their ratios mainly reflect process startup and other fixed costs.

### Build time

Final median wall time in milliseconds over three builds per source file.

| Workload | LLM | Rust |
|---|---:|---:|
| HTTP logs | 270.33 | 174.10 |
| CSV revenue | 273.15 | 170.03 |
| Word frequency | 309.84 | 217.65 |
| Sensor windows | 243.81 | 168.84 |

### Source tokens

Counts use the exact workload files and `o200k_base` from `tiktoken` 0.12.0.

| Workload | LLM | Python | Rust |
|---|---:|---:|---:|
| HTTP logs | 96 | 80 | 160 |
| CSV revenue | 115 | 113 | 211 |
| Word frequency | 124 | 80 | 201 |
| Sensor windows | 164 | 140 | 213 |
| **Total** | **499** | **413** | **785** |
