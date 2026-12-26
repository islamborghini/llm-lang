# Where the time and tokens go

The reference compiler is [273355e](https://github.com/islamborghini/llm-lang/tree/273355e). This review treats the existing workloads and agent trials as development data. They informed changes to the compiler. Independent tasks have a separate [protocol](../heldout/PROTOCOL.md).

## Three different budgets

### Editing

The [original trial](../trials/results.json) reports file sizes and changed tokens. Here is the change count broken down by task. Each number includes both added and removed tokens, using the same tokenizer and diff algorithm for all languages.

| Change | Python | Rust | llm-lang | Difference from Python |
| --- | ---: | ---: | ---: | ---: |
| Count stock items that ever ran short | 27 | 53 | 48 | +21 |
| Track tickets that reopened | 46 | 47 | 105 | +59 |
| Preserve outages across maintenance | 83 | 75 | 63 | −20 |
| Total | 156 | 175 | 216 | +60 |

The ticket change contributed 59 of the 60 **net** extra tokens versus Python. Python's solution used a set to represent open tickets. The follow-up introduced another set for history. The original llm-lang only had string-to-integer maps. Its solution introduced several state codes and changed both the update logic and the final count. The stock and outage differences almost cancel. This is evidence about the actual submitted programs. Different algorithms or naming choices could change those numbers.

A shorter guide alone did little for the submissions. Guide size fell from 795 to 280 tokens in the [follow-up](../trials/compact/results.json), while changed tokens rose from 216 to 223. Each trial had one session per language. Neither file length nor a token diff captures the model's hidden reasoning, prompt cache, retries or bill.

### Check and build latency

On the 19-line word counter, the median call to the already imported Python compiler took **0.321 ms**. Launching the checker as a command took **74 ms**. An empty Python process took **27.5 ms**, and a fresh emit command took **66.5 ms**. Each is a separate observation, with run-to-run noise. The warm call parses, checks and generates Rust in memory. The CLI also starts the interpreter, imports modules, parses arguments, reads files and produces output. Optimizing parsing alone could save very little for this program. The native executable starts independently of Python.

The [original native build measurements](../benchmarks/results/final.json) put the word counter at 310 ms to build through llm-lang versus 218 ms from handwritten Rust. The extra cost includes different generated code as well as the front end. Reuse the built executable for repeated evaluations. A multi-file checker sharing a process would be worth measuring on larger projects.

[Raw feedback samples](feedback.txt) preserve all seven batches and invocation details. Use CPython 3.14.3 and `python3 -m timeit -v` with the indicated batch size. Divide each batch duration by its call count before computing the median.

### Executable speed and the input harness

The [baseline rerun](piped-before.json) reproduced the slowdown on all four large inputs. The word counter took 192.5 ms versus Rust's 146.6 ms. To isolate input delivery, I ran the **same binaries** on the same 11,074,461 bytes, changing only how stdin was connected. Every output matched. Times in this separate nine-run experiment are medians in milliseconds.

| Program | Warm regular file | Python-fed pipe | Difference |
| --- | ---: | ---: | ---: |
| llm-lang | 112 | 197 | 85 |
| Handwritten Rust | 63.1 | 148 | 84.9 |
| System byte counter | — | 86.8 | — |

CPython's `subprocess.run(input=..., capture_output=True)` used a 512-byte write limit on this Mac. That requires at least 21,630 writes for the word fixture, plus readiness checks. The pipe is a useful end-to-end test, but its common cost compressed the apparent runtime gap from about 1.78× to 1.33×. The byte counter only establishes the scale of transport costs. Subtracting its time from every benchmark would ignore concurrent reading and processing.

[Transport samples](transport.txt) use the large fixture from `benchmarks.datasets.word_frequency(200000)`. To repeat, use the generated fixture's stdin bytes, compile both binaries with `rustc --edition=2021 -O` after emitting Rust for the .llm source, preload the bytes for the pipe runs, and pass a freshly opened binary file as stdin for each file run. The file and pipe series ran in blocks. Treat the difference as approximate.

## Memory behavior of the reference compiler

A fresh process with macOS hardware counters and a separate executable instrumenting Rust's global allocator answer different questions. Resident set size includes mapped pages and runtime overhead. Live requested bytes exclude allocator metadata. Cumulative requested bytes include a resize's new capacity, even if the allocator reused a block. These values cannot be added. [Raw development profiles](../profiling/results/before.json) include small and large inputs.

| Large input | llm-lang allocation + resize calls | Rust calls | llm-lang / Rust retired instructions, millions | llm-lang / Rust peak RSS, decimal MB |
| --- | ---: | ---: | ---: | ---: |
| HTTP logs | 39 | 27 | 459 / 235 | 21.2 / 21.2 |
| CSV revenue | 36 | 26 | 393 / 232 | 8.4 / 8.4 |
| Word counts | 412,447 | 41 | 1,191 / 601 | 33.2 / 32.3 |
| Sensor windows | 28 | 23 | 79 / 56 | 2.5 / 2.4 |

- **Word counts.** The reference emits a fresh inner `String` buffer on every outer iteration. It copies tokens into that buffer, looks them up to read a count, then looks them up again to write it. Sorting clones the unique keys, and iterating a named list clones the list again. The allocator counted 212,427 allocations and 200,020 resizes. Short-lived buffers disappear quickly, so this churn coexists with just 27.9 MB peak live heap versus 28.2 MB for Rust. The input and its lowercase copy dominate that peak. In the same case CPython reached about 118 MB RSS, with the whole word list materialized.
- **HTTP and CSV.** Allocation counts alone would suggest little room for improvement. The compiler already reused field buffers, but still copied the row and stored every field. Handwritten Rust scans slices and consumes only the fields the branch needs. The CPU still has to move bytes and write lengths when a copy fits inside existing capacity.
- **Sensor windows.** The 32 signed samples carry 256 bytes of payload. The generated ring is a vector, while the reference Rust uses a fixed array. More importantly, both read roughly 1 MB of input into a string before processing. A whole-input read makes peak memory grow with input size even when the algorithm's own state is fixed. Streaming would need to specify when UTF-8 errors, extra reads and side effects become visible.

[Stack samples](stacks.txt) contain the collapsed leaf counts from macOS `sample PID 2 1 -mayDie` on 16 concatenated copies of the word fixture. The baseline included 184 of 1,000 samples in the hash writer, 40 in memory movement and multiple allocator sites. Sampling starts after launch and both executables can finish early. Counts at individual symbols are suggestive, since optimized builds inline much of the loop. No cache-miss or bandwidth counters were collected.

## Two ways a small edit changes the algorithm

The [probe records](probes-before.txt) include each short source and three verified runs after warmup. Build each with `./llm build` and feed a regular file to `/usr/bin/time -l`. For indexed and iterated strings, supply the indicated number of copies of 猫 without a newline. Both programs must print that number. For named and direct iteration use the word fixture, expecting 10,874,461 characters excluding line endings.

1. Naming the list from `lines(read())` raised median RSS from 20.9 to 56.6 MB and instructions from 106 to 542 million. Materializing owned rows accounts for part of the difference. Copying the full list to protect iteration from mutation adds another cost.
2. A loop using `s[i]` restarts a UTF-8 scan at each index. Increasing input from 4,096 to 16,384 characters raised retired instructions from 35.7 to 326.8 million. Direct character iteration used 18.2 and 30.8 million respectively. The reference also materialized one string per character in that direct loop. Prefer sequential iteration when a numeric position is unnecessary.

These comparisons distinguish CPU work, requested heap storage and resident memory. They cannot establish universal performance or an inherent advantage over Rust, which can express the same code the compiler emits.

### Repeating the probes after the loop changes

[Revision e10cea7](https://github.com/islamborghini/llm-lang/commit/e10cea7) borrows an unmodified list while iterating and produces character slices directly. [Identical probe sources and inputs](probes-after.txt) gave the following medians. The indexed case is a control.

| Case | Instructions before → after, millions | RSS before → after, decimal MB |
| --- | ---: | ---: |
| Named list, 200,000 rows | 542 → 311 | 56.6 → 38.8 |
| Direct line loop, 200,000 rows | 106 → 96 | 20.9 → 20.9 |
| Character iteration, 16,384 characters | 30.8 → 15.3 | 2.08 → 1.41 |
| Indexed loop, 16,384 characters | 326.8 → 326.9 | 1.51 → 1.54 |

The named list still owns a copy of every row. Borrowing removed the second list, leaving the cost of making the first. The direct line loop avoids both lists, yet still retains the whole input. Character iteration avoids the vector of one-character strings. Random indexing still has a linear scan per access.

### What a language change bought on the ticket task

The compiler now supports [string sets](../docs/sets.md). An illustrative rewrite passed all ten original ticket cases. The initial program fell from 85 to 54 tokens, the edited program from 154 to 113, and the edit from 105 to 77 changed tokens. Python and Rust both required 46 changed tokens on the original trial. The feature closed some of the gap. It did not eliminate it.

For this [development replay](tickets/replay.json), a disposable checkout at `0d329cd` copied [initial.llm](tickets/initial.llm) and [edited.llm](tickets/edited.llm) over the two corresponding `trials/llm/<stage>/tickets.llm` paths. The JSON is the ticket submission extracted from `trials/check.py` with tiktoken 0.12.0. The source paths in that output refer to the disposable checkout. The original trial files and tokenizer are unchanged. The rewrite used known requirements and is excluded from the blind comparison.

## What changed in the first freeze

The [paired development measurements](../profiling/results/ablations.json) isolate individual changes. The [full profile](../profiling/results/after.json) alternates between the reference compiler, the optimized compiler, handwritten Rust and CPython. All figures in this table use that same full, file-fed run on the large inputs. Times include the timing wrapper. Counts are rounded to millions of instructions.

| Workload | Reference → optimized instructions | Rust instructions | Reference → optimized wall ms | Rust wall ms |
| --- | ---: | ---: | ---: | ---: |
| HTTP | 459 → 197 | 235 | 51.6 → 32.1 | 33.4 |
| Revenue | 396 → 168 | 233 | 55.3 → 31.6 | 44.7 |
| Words | 1,196 → 526 | 605 | 126.8 → 55.8 | 84.0 |
| Sensors | 79 → 55 | 56 | 12.0 → 9.7 | 9.6 |

- The compiler borrows read-only rows and words. A matching dictionary read plus addition and write can share a lookup on a hit. This preserves default evaluation and overflow behavior. On the word fixture the first change removed most of the heap churn. The lookup change provided a larger time saving. Allocator calls are not equally costly.
- Read-only split results with fixed small indices can borrow slices into the row. This avoids populating an owned list of fields. An ASCII delimiter can be located byte by byte without cutting a UTF-8 code point. Integer parsing first tries the original value, then falls back to trimming whitespace.
- An owned ASCII temporary can be lowercased in place. The isolated measurement cut peak live heap on the word workload from 27.9 MB to 17.2 MB. [Repeat stack sampling](stacks-after.txt) showed no allocator symbol above the five-sample display threshold. The program still allocated memory.

The word counter went from 412,447 allocation and resize calls to 8,310, a 98% reduction. Rust still needed only 41 calls. **The original 2× allocation-count check still fails.** The archived profile used a relaxed exploratory threshold of 250×. Its successful process exit does not satisfy the original check. See the [measurement notes](../profiling/measurement.md) for the command and counter definitions.

### Transport check

Running the original harness from each clean checkout with `python3 benchmarks/run.py --repeats 5 --build-repeats 1 --output NEW_FILE` reproduced the direction of the speedups. All 18 cases passed. Because the [before](piped-before.json) and [after](piped-after.json) files were collected separately, compare the same-run Rust column as well. These are development workloads. Their measurements provided feedback during optimization.

| Large input | Reference ms | Rust in reference run | Optimized ms | Rust in optimized run |
| --- | ---: | ---: | ---: | ---: |
| HTTP | 135.34 | 117.31 | 116.74 | 117.70 |
| Revenue | 93.38 | 81.35 | 83.97 | 85.49 |
| Words | 192.51 | 146.60 | 135.93 | 147.39 |
| Sensors | 17.16 | 15.08 | 15.25 | 15.51 |

### Why the gains did not transfer evenly

The [first sealed test](../heldout/README.md) used revision `6d0114a`. It won the interval merge against both baselines. The other three tasks exposed costs absent from the development set.

- **Tariffs** materialized 908,193 input lines for 8,192 tiers and 900,000 shipments. The frozen compiler allocated a vector of owned strings, then used a manual binary search for each shipment. Rust read slices and used `partition_point`. The llm-lang program needed 56.5 MB peak RSS versus Rust's 7.2 MB. Python used `bisect_right` and expressed the initial task in 85 tokens versus 154 for llm-lang.
- **Flood mapping** combines parsing with a traversal sensitive to data layout. The padded grid has 1,178,525 cells. An eight-byte integer representation requires about 9.4 MB of payload before accounting for capacity and the queue. Handwritten Rust stores each cell in a byte. Its queue retains capacity across components. The frozen compiler recreated a list for each region.
- **Trace analysis** borrowed split fields but turned a field back into an owned string as soon as it was assigned to a named local. A short lifetime can produce substantial allocation traffic without a large peak.

The sealed suite compared programs as written, including different library operations and representations. The results do not isolate the compiler from those choices. It became development data the moment its outcomes informed additional changes. Subsequent measurements on these four tasks are regression measurements.

## Replaying the exposed programs

The second compiler revision is [ebd5ab3](https://github.com/islamborghini/llm-lang/commit/ebd5ab3). The [paired profile](../profiling/results/exposed-after.json) records checkout `73615d4`, whose only change since that revision was to the README. All three compiler file hashes match. Each row below compares the same initial program compiled at `6d0114a` and `ebd5ab3` with the same handwritten Rust as before. Wall times are medians of seven rounds with regular-file stdin and the macOS timing wrapper. Compare within this table because the original blind runner used a different timer.

| Large task | Wall ms, first → second | Rust ms | Instructions, millions | Allocations + resizes | Peak RSS, decimal MB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Maintenance | 47.98 → 47.37 | 55.64 | 457 → 457 | 27 → 27 | 24.0 → 24.0 |
| Flood map | 37.51 → 28.93 | 19.51 | 285 → 199 | 125,154 → 66 | 24.5 → 21.8 |
| Trace spans | 75.52 → 46.32 | 59.06 | 721 → 376 | 800,029 → 29 | 22.3 → 22.3 |
| Tariffs | 127.92 → 62.62 | 39.06 | 1,331 → 466 | 908,266 → 69 | 56.6 → 14.7 |

All three allocator runs agreed on the counts. The revised compiler ran **1.45× as fast as the first freeze** on these four known cases, using the geometric mean of the median ratios. It beat Rust on two tasks and reached 0.89× Rust's speed overall. Maintenance provides a useful control because it already iterated over slices directly.

### Why memory moves differently in each program

- **Trace spans** now keeps a read-only local such as `event = fields[1]` as a borrowed slice. Eliminating 800,000 short-lived strings put the call count level with Rust. The input still dominates peak live storage at 16.8 MB. This explains why the instruction count nearly halved while peak RSS barely moved.
- **Tariffs** keeps one string and an array of line starts. The 908,193 offsets occupy 7.27 MB at eight bytes each before spare capacity. The new representation trades those offsets for constant-time access to an arbitrary row. Read-only uses of just `len` can count lines without an index. Mutable lists retain independent strings. Peak requested live heap fell from 38.3 to 16.9 MB. Rust uses 8.5 MB because its sequential traversal needs no row index. It also uses a library search over the thresholds. The revised program still retires 466 million instructions versus Rust's 334 million.
- **Flood map** reuses storage across one-element list assignments in a loop. The compiler evaluates the new element before clearing the list so that reading the previous value remains valid. Cumulative requested bytes fell from 58.8 to 42.0 MB, yet **peak requested live heap rose from 19.2 to 21.0 MB**. The index keeps the original input buffer alive and the queue retains capacity. Both can overlap the large grid. The combined run cannot apportion the increase between them. Rust needed 6.6 MB at peak. A byte grid could save about 8.25 MB of cell payload here, but ordinary `list[int]` must still accept any signed 64-bit value.

The [measurement notes](../profiling/measurement.md#exposed-regression-cases) distinguish OS resident memory from requested heap sizes. These results show why reducing the number of allocations alone is a poor target for memory usage.

### Remaining word-count allocations

A [repeat of the 2× check](../profiling/results/word-gate.json) at `ebd5ab3` exited with status 1. It counted 8,310 calls against Rust's 41. The [large fixture](../benchmarks/results/final.json) has 1,400,000 words and 4,133 distinct nonempty keys. The generated `llc_add_entry` makes an owned copy of each new key and `ll_keys` clones every key before sorting. That predicts 8,266 string allocations, or 99.5% of the observed calls. This attribution comes from reading the generated operations and checking their counts against the fixture. The allocator records aggregate counts. Reaching 82 calls would require addressing both sources of copying while preserving snapshot behavior when the dictionary changes.

## Final evaluation boundary

The [second protocol](../heldout2/PROTOCOL.md) was published at `8a67e9d` with all new tasks still sealed. The selected compiler is `ebd5ab35b9179159f3ffe43ecd11d92ac141727c` against `6d0114ac373331d9ff8dbf34ffc0a93db0a5a9b1`. This fixes the choice before revealing the suite. The revised compiler passed 18 unit and four integration tests, the original 18 development cases and all 50 initial and edited first-suite answers in a clean checkout. Both writing-trial replays reproduced the archived grading files byte for byte. The [portability check](../docs/portability.md) executed the WASI example and produced an Android ARM64 object. It did not link or run an Android application.

### What transferred to new tasks

On the [four fresh workloads](../heldout2/README.md), all 2,640 checks passed. Each large initial case was a tie against the previous compiler within the registered 5% band. The geometric mean was 1.006× the previous compiler's speed. The [raw results](../heldout2/results.json) give 5.366× versus CPython and 0.597× versus Rust. With piped input the corresponding figures were 5.321× and 0.601×. The remaining gap to Rust persists across transports.

The transfer result is consistent with the source. All four programs iterate over `lines(read())` directly, so none builds the named row index that helped tariffs. None resets a one-item queue in a loop. The revised compiler can borrow the prefix or template variable name as a local, but those assignments occur while loading definitions. Most rows are queries. A large improvement in one language construct can leave most of a different program unchanged.

The production task illustrates three different meanings of efficiency.

- **Execution.** The program computed the minimum cost across 1.1 million batches in 36.54 ms versus 46.32 ms for Rust. Its two state variables use constant space, but both programs read the full input.
- **Build and run.** Median native build time was 341.25 ms versus 199.62 ms for Rust. The build difference of 141.63 ms divided by a saving of 9.78 ms per large execution gives about 15 runs to recover that extra build time. This estimate combines separate medians and assumes reuse of the binary. Running `./llm run` repeatedly pays to recompile every time.
- **Editing.** Breaking ties by switch count changed 135 tokens in [llm-lang](../heldout2/workloads/edited/production_plan.llm), 116 in [Python](../heldout2/workloads/edited/production_plan.py) and 155 in Rust. Python can take the minimum of pairs. The llm-lang program spells out the comparisons and updates each scalar separately. This edit accounted for 19 of the 37 extra changed tokens versus Python across the final suite. All four edits together changed 212 tokens in llm-lang, 175 in Python and 277 in Rust. These differences do not establish a reduction in model usage or editing time.

## Why two fresh tasks lost to Rust

A [separate profile after reveal](../profiling/results/exposed2.json) uses the same source digests and compiler bytes as the final comparison. It adds instruction and Rust allocator counters to diagnose the result. Each row shows the final compiler followed by handwritten Rust. The allocator builds ran separately from the five timed rounds. The program source controls below are diagnostic rewrites and do not enter the blind scores.

| Initial large program | Retired instructions, millions | Allocation + resize calls | Peak requested live heap, MB |
| --- | ---: | ---: | ---: |
| Production planning | 328 / 405 | 26 / 26 | 8.40 / 8.40 |
| Parcel routing | 2,035 / 216 | 3,560,472 / 58 | 14.16 / 14.17 |
| Template expansion | 843 / 852 | 4,040 / 29 | 34.00 / 33.77 |
| Sparse scoring | 2,897 / 664 | 1,906,810 / 39 | 33.71 / 33.60 |

### Parcel routing

The [submitted program](../heldout2/workloads/initial/parcel_prefix.llm) finds the longest matching digit prefix using a tree. Each `int(row[i])` asks for a Unicode character by index, converts that character to an owned string and parses it back into a number. The helper `llc_char` starts from an end of the string on every call. Repeated forward indexing can be quadratic in string length. Here the inputs are at most twelve digits long, so the millions of short operations matter even with a small bound.

The [locked input](../heldout2/datasets.py) predicts the allocation count. Sum the lengths of the 18,000 rule prefixes. For each of the 650,000 addresses, count digits up to and including the first digit that leaves the tree, or all digits if the path exists. This gives **3,560,413 digit visits**. The [direct iteration control](../profiling/controls/parcel_prefix.llm) eliminated exactly **3,560,413 calls**, leaving 59. The compiler can now borrow one Unicode character slice at a time. The [control profile](../profiling/controls/parcel_prefix.json) shows only one byte of difference in peak live heap. That is consistent with repeatedly allocating a transient one-byte string.

The rewrite passed all six initial fixtures and cut source length from 275 to 271 tokens. In the two profiler runs median time went from 177.09 to 63.04 ms, against 54.44 and 54.91 ms for Rust. Both traversal and allocation changed together, so attributing the entire gain to the allocator would overstate the evidence. Direct iteration still parses a string for each digit. The Rust implementation subtracts the byte value for zero.

### Sparse scoring

The [submitted program](../heldout2/workloads/initial/sparse_rank.llm) asks for the length of each split list and reads positions that vary at runtime. This prevents the compiler's small fixed-field optimization. The generated `ll_split_into` reuses the vector, copies into existing string slots and truncates it on shorter rows. Truncation drops each surplus string and releases its storage. Wider rows then allocate fresh strings even when the vector has spare capacity.

The large fixture contains **5,274,024 fields** including the header and weight row. Starting with a previous width of zero, sum only positive increases in field count over consecutive lines. That predicts **1,648,446** new nonempty strings, accounting for all but ten of the **1,648,456** observed allocation calls. The separate **258,354** resize calls also contribute to the total. These counts explain how a program can spend most of its extra work on short-lived data while its peak live heap stays within 0.4% of Rust's.

The [direct-split control](../profiling/controls/sparse_rank.llm) consumes fields as they arrive and holds one pending index until its value arrives. All six locked initial answers matched. The [profile](../profiling/controls/sparse_rank.json) recorded **39 allocation and resize calls**, matching Rust. Retired instructions fell from 2,897 to 731 million and median wall time fell from 267.85 to 104.47 ms. Rust took 86.38 and 87.17 ms in the respective runs. Matching allocation counts left a measurable CPU gap.

The control also reveals an editing cost. Its source grew from 172 to 220 tokens to handle alternating fields and preserve the original failure on an incomplete pair. The special case for a missing value deliberately reproduces the out-of-bounds error. This is a diagnostic control. Generated input always contains complete pairs.

## Priorities from the evidence

1. **Make sequential access inexpensive in ordinary source.** Lower a proven read-only traversal over `range(len(text))` to a character iterator where the numeric index is only used to read that character. Reassignment, other uses of the index, early exits and the index value after the loop need explicit tests. Direct iteration already works when writing new code.
2. **Avoid copying fields that never escape a row.** A read-only split with variable positions could store borrowed slices, or consume pairs directly when ordering and errors are preserved. The sparse control shows how much the ownership choice costs. It also shows why asking every writer to manage alternating fields is a poor substitute for language support.
3. **Measure the edit loop separately.** The saved source deltas favor llm-lang over Rust on the final suite and favor Python over llm-lang. Check time, build time, number of fixes and billed tokens answer different questions. A study of model cost needs repeated independent writing sessions with actual usage records.

The [controls and commands](../profiling/measurement.md#second-revealed-suite) are available for diagnosis. The original sealed scores include the slower submissions in full. Neither control establishes performance on unseen tasks.
