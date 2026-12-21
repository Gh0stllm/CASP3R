# v16 • Loop optimization for the local K2 Ethereum experiment

This branch of the experiment uses a custom revm 19.7.0 interpreter over loopback HTTP. It is a read-only benchmark with a private development state. The public CASP3R site is unchanged.

The v15 Pages contract runtime remains byte-for-byte identical. For this specific runtime, a Rust routine executes the repeated 32-term EVM loop with two native signed 128-bit integer accumulators. It reads the same activation buffer, hash-verified dictionary and weight page, accounts for EVM gas and resumes at the loop exit test. All other code uses normal revm dispatch. The Solidity Bundle contract groups fixed-size feature calls. Requests are counted individually even when they share an HTTP POST.

This optimization requires custom local software. The timed execution uses native arithmetic inside that interpreter. Results are specific to this fixture. They do not imply ordinary node speed, permanent mainnet storage or a proof of execution.

## Reproduce

Run from this directory with Python, CPU PyTorch, tokenizers, NumPy, Foundry, Solidity 0.8.30, Rust and Cargo. The sibling v15 directory contains the model loader, contracts and baseline. Use the same pinned checkpoint and recover the index as documented in [the v15 instructions](../v15/REPLAY.md). Set K2CACHE to the absolute model directory. Avoid Python optimization flags, which disable checks.

```sh
(cd ../v15 && forge build && python -B index.py)
forge build
cargo build --locked --release
RAYON_NUM_THREADS=9 FULL=1 PAGES=32 NAME=test32 python -Bu bench.py
```

The program creates the v15 contracts on ephemeral Anvil during initialization and then closes it. It loads their bytecode, the fixed dictionary and model into an immutable local revm database. The RPC fixture accepts only the required eth_call subset. It is bound to loopback and closes when the benchmark finishes. STOCK=1 selects unmodified dispatch. FULL=1 adds success, revert and out-of-gas comparisons with stock revm. The bench checks every supplied v15 projection digest and greedy token before recording it.

## Grouped requests and system SHA-256

speed.py sends sibling projections that share an activation in a single HTTP batch. Each remains a separate eth_call. On macOS, the optimized path uses CommonCrypto for Ethereum's existing SHA-256 precompile, with the same per-word charge. Other platforms keep revm's implementation. All weight proofs are still checked. The test fixture accepts only its own canonical JSON-RPC batch format.

```sh
RAYON_NUM_THREADS=9 FULL=1 PAGES=32 NAME=system python -Bu speed.py
```

The saved system.json records 1,824 eth_call requests in 764 HTTP batches per two-token example. v15 used 6,610 requests. The two initial completions matched v15, including the exact projection digests. The first tokens still took over five seconds. The historical test32.json was captured before the grouped requests and system hash implementation.
