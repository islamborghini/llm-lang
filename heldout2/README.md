# Final held-out results

Across four new large workloads, frozen LLM ran **5.37× as fast as CPython**, and Rust ran **1.68× as fast as frozen LLM**. Frozen LLM beat Rust on production planning, tied on template expansion, and lost on parcel routing and sparse ranking under the preregistered 5% threshold. The result falls short of the goal of beating both baselines. Against archived LLM, frozen LLM reached **1.006×** in aggregate, with all four tasks classified as ties.

All 2,640 runtime invocations matched expected stdout byte for byte, including warmups, both source versions, and the pipe runs. The committed sources and fixtures match the manifest sealed before the final compiler revision was chosen. [Protocol](PROTOCOL.md), [task prompts](TASKS.md), [raw results](results.json).

## Initial large workloads

Primary transport used regular-file stdin. Wall times are median [minimum–maximum] in milliseconds over 12 samples.

| Task | Input bytes | Archived LLM | Frozen LLM | CPython | Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Production plan | 7,072,887 | 36.48 [35.97–37.07] | 36.54 [36.04–37.19] | 544.25 [539.68–548.32] | 46.32 [45.87–46.67] |
| Parcel prefixes | 5,811,671 | 172.17 [166.29–177.28] | 171.98 [167.96–174.71] | 639.46 [626.57–653.47] | 52.63 [49.60–54.35] |
| Template expansion | 20,752,138 | 120.25 [118.79–121.67] | 117.14 [115.92–119.72] | 572.28 [556.77–672.61] | 120.63 [119.80–122.04] |
| Sparse ranking | 21,343,732 | 263.87 [262.82–270.82] | 264.60 [263.77–267.07] | 810.90 [803.86–823.65] | 84.13 [83.13–85.95] |

The score is the equal-weight geometric mean of comparator median divided by target median across the four workloads. The 95% intervals resample paired rounds within each workload. They describe repeat-to-repeat variation on this host and fixed suite.

| Target vs comparator | Primary score | 95% interval | Wins / ties / losses | Pipe score |
| --- | ---: | ---: | ---: | ---: |
| Frozen LLM vs archived LLM | 1.006× | 1.001–1.012× | 0 / 4 / 0 | 1.007× |
| Frozen LLM vs CPython | 5.366× | 5.335–5.390× | 4 / 0 / 0 | 5.321× |
| Frozen LLM vs Rust | 0.597× | 0.594–0.600× | 1 / 1 / 2 | 0.601× |
| Archived LLM vs CPython | 5.336× | 5.301–5.362× | 4 / 0 / 0 | 5.285× |
| Archived LLM vs Rust | 0.594× | 0.590–0.596× | 1 / 1 / 2 | 0.597× |

The pipe run gave the same win, tie, and loss classifications as the primary run. On the primary transport, production planning was 1.27× as fast as Rust, template expansion ran within 3%, and Rust was 3.27× and 3.15× as fast on parcel prefixes and sparse ranking, respectively.

## CPU, memory, and source-level differences

The table shows the median of child user plus system CPU time in milliseconds and median peak RSS in MiB on each primary large case.

| Task | Archived LLM CPU / RSS | Frozen LLM CPU / RSS | CPython CPU / RSS | Rust CPU / RSS |
| --- | ---: | ---: | ---: | ---: |
| Production plan | 33.85 / 8.1 | 33.89 / 8.1 | 538.61 / 91.0 | 43.60 / 8.1 |
| Parcel prefixes | 168.72 / 12.7 | 168.46 / 12.7 | 633.37 / 65.5 | 49.44 / 12.6 |
| Template expansion | 117.43 / 29.9 | 114.32 / 29.8 | 566.54 / 186.7 | 118.30 / 29.4 |
| Sparse ranking | 260.73 / 30.1 | 261.40 / 30.1 | 804.66 / 89.4 | 81.43 / 29.8 |

The two Rust losses are also visible in child CPU time, while their peak RSS differs by at most 0.3 MiB. In generated Rust for parcel routing, each character access constructs a one-character string and then parses it as an integer. Handwritten Rust walks ASCII digits by byte. The generated sparse-ranking implementation copies fields into a reusable vector of owned strings, then indexes that vector in pairs. The Rust baseline consumes pairs directly from the split iterator. Production planning and template expansion both lower to loops over borrowed input lines, and the final template expansion borrows the variable name before insertion. These are code inspection findings. The measurement does not isolate the costs of individual operations.

## Follow-up edits

Wall-time medians in milliseconds on the primary large cases.

| Task | Archived LLM | Frozen LLM | CPython | Rust |
| --- | ---: | ---: | ---: | ---: |
| Production plan | 43.02 | 42.96 | 738.09 | 49.09 |
| Parcel prefixes | 172.84 | 170.69 | 653.83 | 51.54 |
| Template expansion | 124.02 | 120.07 | 587.62 | 121.20 |
| Sparse ranking | 264.68 | 265.03 | 812.49 | 84.52 |

The edited programs have the same classifications against CPython and Rust as the initial programs. The raw file includes the small and edge fixtures, runtime and build samples, and checksums of the input, output, and source files.

## Source size

Each cell reports initial source tokens / edited source tokens / edit token churn. The tokenizer is `o200k_base` in tiktoken 0.12.0. Churn counts inserted and deleted token IDs using `SequenceMatcher` with autojunk disabled. The counts describe these source files under one tokenizer.

| Task | LLM | Python | Rust |
| --- | ---: | ---: | ---: |
| Production plan | 142 / 269 / 135 | 97 / 173 / 116 | 179 / 284 / 155 |
| Parcel prefixes | 275 / 304 / 29 | 240 / 261 / 21 | 341 / 373 / 32 |
| Template expansion | 175 / 196 / 21 | 146 / 158 / 12 | 234 / 255 / 21 |
| Sparse ranking | 172 / 199 / 27 | 124 / 150 / 26 | 234 / 273 / 69 |
| **Total** | **764 / 968 / 212** | **607 / 742 / 175** | **988 / 1185 / 277** |

LLM used 23% fewer initial tokens and 23% less edit churn than Rust. CPython's source used 21% fewer initial tokens and 17% less edit churn than LLM.

## Reproduce

The run used an Apple M1 Pro with macOS 15.7.4, CPython 3.14.3 for the Python programs and compiler launcher, Rust 1.96.0 with `--edition=2021 -O`, and CPython 3.10.15 for the benchmark runner. Each wall-time sample includes child startup, stdin reading, computation, and stdout writing. The runner uses `wait4` to record per-child CPU time and peak RSS. It rotates implementation order, with one warmup and 12 recorded primary rounds per case and variant. The pipe comparison uses one warmup and eight recorded rounds per initial large case. Compilation is measured separately.

From the repository root, set `python_baseline` and `rust_compiler` to your CPython 3.14 and rustc executables.

```sh
scratch=$(mktemp -d)
git worktree add --detach "$scratch/archived" 6d0114a
git worktree add --detach "$scratch/frozen" ebd5ab3
python3 -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install tiktoken==0.12.0

(cd heldout2 && shasum -a 256 -c MANIFEST.sha256)
"$scratch/venv/bin/python" heldout2/run.py \
  --archived "$scratch/archived" --frozen "$scratch/frozen" \
  --python "$python_baseline" --rustc "$rust_compiler" \
  --output "$scratch/results.json"
```
