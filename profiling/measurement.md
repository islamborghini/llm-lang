# Development profiling

From the repository root on macOS, run the profiler with a new output path.

```sh
python3 profiling/run.py --scaling --output /tmp/llm-development-profile.json
```

[Before](results/before.json) measures the original compiler at `273355e` and [after](results/after.json) measures `6d0114a` against the original compiler in the same run. Both use the existing small and large development generators with their independent exact stdout oracles. All programs receive the same regular file as stdin. Rust uses the development implementation built with `rustc --edition=2021 -O`. The Python baseline is Homebrew CPython 3.14.3. The JSON includes source and input identities, host and toolchain versions, and raw samples.

One warmup per program and dataset precedes nine timed samples. Program order rotates each round. Use the parent timer for elapsed time and `/usr/bin/time -l` for process RSS and footprint in bytes, page reclaims, page faults, instructions and cycles. Elapsed time includes process startup and the timing wrapper. File-fed input removes pipe delivery from the measurement and still includes reading the file.

The three allocator samples use separately compiled Rust binaries. Counts aggregate allocation and zero-filled allocation calls, with reallocations and frees listed separately. Requested bytes sum full requested sizes, including the full new size for reallocations. Peak live bytes are based on requested sizes for successful allocations. The allocator observes Rust global-allocator calls through the end of the workload and includes requests made by Rust's standard library. OS memory figures also reflect code, stack, mapped regions and allocator behavior. The allocator has no Python counterpart here, and instrumentation is excluded from elapsed time and process counter comparisons.

[Paired ablations](results/ablations.json) contain the raw timing, process and allocation samples for each retained change. Re-run an ablation by checking out the candidate compiler and using `--baseline <reference revision>` and the recorded workload and repeat counts. Round 0 is a warmup in the timed samples. Time ranges widened during the full final CSV and word runs. Consult the paired, narrower runs and retired instructions for attribution.

The original word program used 3,898 allocation or reallocation calls on 800 rows and 412,447 calls on 200,000 rows. The original large run exceeded a diagnostic limit of twice the Rust allocation count by more than two orders of magnitude. The reduced loop-copy stage dropped large calls to 12,445. The final run passes a deliberately loose diagnostic limit of 250 times Rust, with 8,310 versus 41 calls. Its peak requested live heap is 17.2 MB versus 27.9 MB for the original compiler and 28.2 MB for Rust. The remaining allocation-count gap includes owned keys and the sorted key list.

```sh
python3 profiling/run.py --workload word_frequency --scaling --repeats 2 \
    --allocator-repeats 1 --max-allocation-ratio 250 --output /tmp/llm-word-gate.json
```
