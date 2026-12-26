# Development profiling

From the repository root on macOS, run the profiler with a new output path.

```sh
python3 profiling/run.py --scaling --output /tmp/llm-development-profile.json
```

[Before](results/before.json) measures the original compiler at `273355e` and [after](results/after.json) measures `6d0114a` against the original compiler in the same run. Both use the existing small and large development generators with their independent exact stdout oracles. All programs receive the same regular file as stdin. Rust uses the development implementation built with `rustc --edition=2021 -O`. The Python baseline is Homebrew CPython 3.14.3. The JSON includes source and input identities, host and toolchain versions, and raw samples.

One warmup per program and dataset precedes nine timed samples. Program order rotates each round. Use the parent timer for elapsed time and `/usr/bin/time -l` for process RSS and footprint in bytes, page reclaims, page faults, instructions and cycles. Elapsed time includes process startup and the timing wrapper. File-fed input removes pipe delivery from the measurement and still includes reading the file.

The three allocator samples use separately compiled Rust binaries. Counts aggregate allocation and zero-filled allocation calls, with reallocations and frees listed separately. Requested bytes sum full requested sizes, including the full new size for reallocations. Peak live bytes are based on requested sizes for successful allocations. The allocator observes Rust global-allocator calls through the end of the workload and includes requests made by Rust's standard library. OS memory figures also reflect code, stack, mapped regions and allocator behavior. The allocator has no Python counterpart here, and instrumentation is excluded from elapsed time and process counter comparisons.

[Paired ablations](results/ablations.json) contain the raw timing, process and allocation samples for each retained change. Re-run an ablation by checking out the candidate compiler and using `--baseline <reference revision>` and the recorded workload and repeat counts. Round 0 is a warmup in the timed samples. Time ranges widened during the full final CSV and word runs. Consult the paired, narrower runs and retired instructions for attribution.

The original word program used 3,898 allocation or reallocation calls on 800 rows and 412,447 calls on 200,000 rows. The reduced loop-copy stage dropped large calls to 12,445. The final result remains above the original diagnostic limit of twice Rust's allocation count, with 8,310 versus 41 calls. The archived final run records an exploratory 250× threshold. Peak requested live heap fell to 17.2 MB versus 27.9 MB for the original compiler and 28.2 MB for Rust. The remaining allocation-count gap includes owned keys and the sorted key list.

```sh
python3 profiling/run.py --workload word_frequency --scaling --repeats 2 \
    --allocator-repeats 1 --max-allocation-ratio 2 --output /tmp/llm-word-gate.json
```

## Exposed regression cases

After the first blind evaluation locked at compiler `6d0114a`, its four initial programs became development inputs. [Before](results/exposed-before.json) reproduces their allocation and instruction costs at the freeze. [After](results/exposed-after.json) compares the revised compiler with the freeze in the same run. The profiler reads the unchanged initial program sources and independently generated fixtures. It verifies input and expected-output digests against the original lock, then checks each measured program's stdout byte for byte. The revised measurements are post-reveal regression evidence.

```sh
python3 profiling/run.py --suite exposed --baseline 6d0114a --scaling \
    --repeats 7 --output /tmp/llm-exposed-profile.json
```

The exposed before run used five timed samples per workload and fixture size. The exposed after run used seven. Both include one warmup and three separately instrumented allocator runs per Rust-based implementation. The original blind protocol also measured pipe input, build times, and follow-up edits. This profiler measures file input on the initial small and large cases.

| Large workload | Freeze (ms) | Revised (ms) | Rust (ms) | Python (ms) | Freeze → revised allocation and reallocation calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Maintenance | 47.98 | 47.37 | 55.64 | 406.47 | 27 → 27 |
| Flood map | 37.51 | 28.93 | 19.51 | 295.10 | 125,154 → 66 |
| Trace spans | 75.52 | 46.32 | 59.06 | 361.51 | 800,029 → 29 |
| Tariffs | 127.92 | 62.62 | 39.06 | 391.10 | 908,266 → 69 |

Compact line indexes eliminated one allocation per materialized row. The tariffs case fell from 56.56 MB to 14.71 MB peak RSS, with 900,000 indexed shipment rows still going through bounds-checked line access. Borrowed aliases removed nearly all trace-span string allocations. Singleton list capacity reuse removed the recurring flood-map queue allocations. Flood map's peak RSS fell from 24.46 MB to 21.77 MB while peak live requested heap rose from 19.19 MB to 21.02 MB because input backing storage and reusable capacity are retained. The handwritten Rust version uses one-byte grid elements and the language's `int` values use eight bytes. Rust remains faster overall on these four cases by a factor of 1.12.

## Second revealed suite

[Post-reveal counters](results/exposed2.json) cover the second suite's unchanged initial programs. The run uses the locked inputs and outputs generated with seed `20261226` and compares the final compiler with `6d0114a`. It follows the regular-file method above with five timed samples after one warmup and three separate allocator samples. The blind results use the sealed suite's own runner and protocol.

```sh
python3 profiling/run.py --suite exposed2 --baseline 6d0114a --scaling \
    --repeats 5 --output /tmp/llm-exposed2-profile.json
```

### Parcel prefix source control

The [control source](controls/parcel_prefix.llm) replaces the two indexed digit scans with direct character iteration. Its exact stdout matched all six locked initial fixtures on the frozen compiler. The [control profile](controls/parcel_prefix.json) records those fixture hashes and the raw small and large samples. Its `current` column uses the same frozen compiler as the original post-reveal profile. The median for the large case fell from 177.09 ms to 63.04 ms, instructions from 2.03 billion to 420 million, and allocation and reallocation calls from 3,560,472 to 59. These are separate profiling runs. Peak live requested heap was about 14.16 MB in both runs.

Run the control in a disposable clone from a checkout that contains the archived control source.

```sh
parcel_control=$(mktemp -d)
git clone --quiet --local . "$parcel_control/repo"
cp profiling/controls/parcel_prefix.llm "$parcel_control/repo/heldout2/workloads/initial/parcel_prefix.llm"
python3 "$parcel_control/repo/profiling/run.py" --suite exposed2 --baseline 6d0114a \
    --scaling --repeats 5 --workload parcel_prefix --output "$parcel_control/control.json"
```

### Sparse rank source control

The [control source](controls/sparse_rank.llm) reads weights and scores index-value pairs by iterating over split fields directly. Only the header keeps a named field list. The dangling-index error path still checks the weight index before raising the missing-value bounds error. Both programs matched all six locked initial fixtures and produced the same diagnostics on four malformed inputs.

The [control profile](controls/sparse_rank.json) includes both sizes, fixture hashes, and five timed samples per workload size and implementation after one warmup. On the same frozen compiler, the large-case median fell from 267.85 ms to 104.47 ms, retired instructions from 2.90 billion to 731 million, and combined allocation and reallocation calls from 1,906,810 to 39. Peak live requested heap fell from 33.71 MB to 33.60 MB. Rust took 87.17 ms and made 39 allocator calls in the control run. The source comparison uses separate post-reveal runs.

```sh
sparse_control=$(mktemp -d)
git clone --quiet --local . "$sparse_control/repo"
cp profiling/controls/sparse_rank.llm "$sparse_control/repo/heldout2/workloads/initial/sparse_rank.llm"
python3 "$sparse_control/repo/profiling/run.py" --suite exposed2 --baseline 6d0114a \
    --scaling --repeats 5 --workload sparse_rank --output "$sparse_control/control.json"
```
