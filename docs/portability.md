# Portability of emitted Rust

On Apple silicon macOS with Rust 1.96.0 and Wasmtime 45.0.1, `./llm emit examples/log_counts.llm` produced Rust that built for `wasm32-wasip1` and `aarch64-linux-android`. Wasmtime ran the WASI Preview 1 module and printed `info 1` and `warn 2` on separate lines. The Android output was a 64-bit ARM AArch64 relocatable ELF object.

## Reproduce

Run this in Bash from the repository root. Use a rustup-managed stable toolchain with its channel manifest and a Wasmtime CLI on `PATH`. Set `RUSTC` to use a different Rust compiler path. The script verifies each standard library archive against the installed toolchain manifest and keeps the cross-compilation sysroot in a temporary directory.

```bash
set -euo pipefail
rustc=${RUSTC:-"$HOME/.cargo/bin/rustc"}
toolchain=$("$rustc" --print sysroot)
manifest="$toolchain/lib/rustlib/multirust-channel-manifest.toml"
host=$("$rustc" -vV | awk '$1 == "host:" { print $2 }')
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
sysroot="$scratch/sysroot"
mkdir -p "$sysroot/lib/rustlib"
ln -s "$toolchain/lib/rustlib/$host" "$sysroot/lib/rustlib/$host"

for target in wasm32-wasip1 aarch64-linux-android; do
    read -r url sha < <(awk -F'"' -v section="[pkg.rust-std.target.$target]" '
        $0 == section { found = 1; next }
        found && /^\[/ { exit }
        found && /^xz_url / { url = $2 }
        found && /^xz_hash / { print url, $2; exit }
    ' "$manifest")
    archive="$scratch/$target.tar.xz"
    package="$scratch/$target"
    mkdir "$package"
    curl --fail --silent --show-error --location --retry 3 "$url" -o "$archive"
    printf '%s  %s\n' "$sha" "$archive" | shasum -a 256 -c -
    tar -xJf "$archive" --strip-components 1 -C "$package"
    ln -s "$package/rust-std-$target/lib/rustlib/$target" "$sysroot/lib/rustlib/$target"
done

"$rustc" -V
wasmtime --version
./llm emit examples/log_counts.llm > "$scratch/log_counts.rs"
"$rustc" --edition=2021 -O --sysroot "$sysroot" --target wasm32-wasip1 \
    -o "$scratch/log_counts.wasm" "$scratch/log_counts.rs"
printf 'WARN: disk full\nINFO: started\nWARN: retrying\n' |
    wasmtime run "$scratch/log_counts.wasm" > "$scratch/actual"
printf 'info 1\nwarn 2\n' > "$scratch/expected"
diff -u "$scratch/expected" "$scratch/actual"
cat "$scratch/actual"
"$rustc" --edition=2021 -O --sysroot "$sysroot" --target aarch64-linux-android \
    --emit=obj -o "$scratch/log_counts.o" "$scratch/log_counts.rs"
file "$scratch/log_counts.wasm" "$scratch/log_counts.o"
```

## Scope

- The WASI module needs a host that provides WASI Preview 1 imports. Browser use would need an embedding that provides those imports and connects standard input and output. [Rust WASI target documentation](https://doc.rust-lang.org/rustc/platform-support/wasm32-wasip1.html)
- The Android check ends at object generation. An Android app also needs an NDK toolchain for linking, app packaging, and execution on a device or emulator. [Rust Android target documentation](https://doc.rust-lang.org/rustc/platform-support/android.html)
- The emitted runtime uses Rust's standard library for collections, string storage, and I/O. Bare-metal targets that require `no_std` need a different runtime.
