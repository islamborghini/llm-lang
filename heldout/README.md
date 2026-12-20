# Held-out results

Frozen LLM ran **1.45× as fast as archived LLM** and **5.80× as fast as CPython** across the four initial large workloads. Rust was **1.67× as fast as frozen LLM** in aggregate. Frozen LLM beat Rust on maintenance interval merging and lost on flood mapping, trace spans, and tariff lookup. The evaluation fell short of the preregistered goal of beating both baselines by more than 5%.

All 2,744 runtime invocations matched expected stdout byte for byte, including warmups, the 25 fixtures for each source version, and the secondary pipe run. The workload sources and generated fixture digests match the manifest published after compiler freeze. [Preregistered protocol](PROTOCOL.md), [task prompts](TASKS.md), [raw results](results.json).

## Initial large workloads

Primary transport used regular-file stdin. Wall times are median [minimum–maximum] in milliseconds over 12 samples.

| Task | Input bytes | Archived LLM | Frozen LLM | CPython | Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Maintenance | 14,156,081 | 81.10 [79.20–83.11] | 46.21 [44.83–156.25] | 407.66 [397.34–499.36] | 53.64 [52.96–54.88] |
| Flood map | 2,348,351 | 57.49 [56.91–58.83] | 33.20 [32.21–33.90] | 285.10 [283.50–294.56] | 16.82 [16.46–18.89] |
| Trace spans | 12,408,592 | 102.42 [100.59–103.74] | 71.81 [70.47–72.61] | 361.48 [350.42–371.91] | 55.01 [54.56–57.83] |
| Tariffs | 5,614,289 | 127.42 [121.33–161.76] | 124.94 [119.12–131.18] | 369.65 [361.51–405.16] | 35.39 [34.90–38.52] |

Each ratio divides the comparator's median by the target's median. The equal-weight geometric mean aggregates the four workload ratios. Wins and losses use the 5% threshold. The 95% bootstrap intervals resample timed rounds within each fixed case. They describe variation in this run and do not estimate performance on other workloads or hosts.

| Target vs comparator | Geometric mean | 95% interval | Wins / ties / losses |
| --- | ---: | ---: | ---: |
| Frozen LLM vs archived LLM | 1.450× | 1.442–1.462× | 3 / 1 / 0 |
| Frozen LLM vs CPython | 5.795× | 5.760–5.847× | 4 / 0 / 0 |
| Frozen LLM vs Rust | 0.598× | 0.594–0.604× | 1 / 0 / 3 |
| Archived LLM vs CPython | 3.997× | 3.972–4.021× | 4 / 0 / 0 |
| Archived LLM vs Rust | 0.412× | 0.410–0.415× | 0 / 0 / 4 |

In the secondary pipe run, frozen LLM reached 1.434× versus archived LLM, 5.715× versus CPython, and 0.601× versus Rust. The case outcomes were the same as in the primary comparison. The 156.25 ms frozen maintenance sample remained in the primary measurement. That process used 45.94 ms of child CPU time.

## CPU, memory, and remaining gaps

The table shows median total child CPU milliseconds (user plus system) and median peak RSS in MiB for primary large runs. The raw samples retain separate user and system times.

| Task | Archived LLM CPU / RSS | Frozen LLM CPU / RSS | CPython CPU / RSS | Rust CPU / RSS |
| --- | ---: | ---: | ---: | ---: |
| Maintenance | 78.70 / 22.9 | 44.12 / 22.9 | 401.25 / 100.2 | 51.38 / 22.9 |
| Flood map | 55.87 / 23.2 | 31.61 / 23.2 | 282.27 / 33.9 | 15.24 / 4.7 |
| Trace spans | 100.42 / 21.2 | 69.88 / 21.2 | 358.05 / 104.9 | 53.02 / 21.2 |
| Tariffs | 124.94 / 53.9 | 122.72 / 53.9 | 365.97 / 74.6 | 33.30 / 6.8 |

The frozen compiler borrows rows and fixed-position fields in maintenance and trace spans. It still allocates an owned event string per trace row. The flood map now iterates over borrowed cell fields and copies each neighbor offset individually, avoiding a collection clone in the inner loop. The handwritten Rust flood map uses byte-sized grid values and reuses its breadth-first search queue between regions. Tariff lookup allocates a vector of owned input lines in generated Rust and uses generic signed indexing and floor division in its manual binary search. The handwritten Rust parser iterates over borrowed lines and looks up each tier with `partition_point`. These differences are visible in emitted code and source. The timings do not isolate their individual contributions.

The follow-up edits preserved the same four winners in the primary large comparisons against CPython and Rust. Frozen LLM's edited wall medians in task order were 45.46, 34.08, 71.46, and 124.92 ms. The raw file includes all initial and edited cases, per-transport samples, and separate build measurements.

## Source size

Counts are initial source tokens / edited source tokens / edit token churn using `o200k_base` in tiktoken 0.12.0. Churn sums token IDs inserted and deleted by `SequenceMatcher` with autojunk disabled. The counts measure these specific source files under one tokenizer.

| Task | LLM | Python | Rust |
| --- | ---: | ---: | ---: |
| Maintenance | 100 / 130 / 30 | 98 / 117 / 19 | 168 / 197 / 29 |
| Flood map | 242 / 292 / 50 | 208 / 251 / 43 | 344 / 396 / 52 |
| Trace spans | 157 / 221 / 68 | 117 / 154 / 41 | 173 / 227 / 58 |
| Tariffs | 154 / 175 / 21 | 85 / 108 / 49 | 194 / 219 / 29 |
| **Total** | **653 / 818 / 169** | **508 / 630 / 152** | **879 / 1039 / 168** |

## Reproduce

Recorded on an Apple M1 Pro with macOS 15.7.4, CPython 3.14.3 for the Python cases and compiler launcher, Rust 1.96.0 with `--edition=2021 -O`, and CPython 3.10.15 for the runner. The same LLM sources were built at both clean compiler revisions. Each runtime sample launched a new child. Processes read all UTF-8 input from stdin. The runner starts wall timing before launch and stops when `wait4` returns, recording per-child CPU time and peak RSS. The 12 primary rounds and eight secondary rounds rotate implementation order, with one warmup before each case and transport. The measurements cover a single host and synthetic fixtures of 2.35–14.16 MB for the large cases.

From the repository root, set `python_baseline` and `rust_compiler` to the paths of your CPython 3.14 and rustc executables.

```sh
scratch=$(mktemp -d)
git worktree add --detach "$scratch/archived" 273355e
git worktree add --detach "$scratch/frozen" 6d0114a
python3 -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install tiktoken==0.12.0

(cd heldout && shasum -a 256 -c MANIFEST.sha256)
"$scratch/venv/bin/python" heldout/run.py \
  --archived "$scratch/archived" --frozen "$scratch/frozen" \
  --python "$python_baseline" --rustc "$rust_compiler" \
  --output "$scratch/results.json"
```
