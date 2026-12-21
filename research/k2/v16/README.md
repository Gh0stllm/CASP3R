# v16 • Loop optimization for the local K2 Ethereum experiment

This branch of the experiment uses a custom revm 19.7.0 interpreter over loopback HTTP. It is a read-only benchmark with a private development state. The public CASP3R site is unchanged.

The v15 Pages contract runtime remains byte-for-byte identical. For this specific runtime, a Rust routine executes the repeated 32-term EVM loop with two native signed 128-bit integer accumulators. It reads the same activation buffer, hash-verified dictionary and weight page, accounts for EVM gas and resumes at the loop exit test. All other code uses normal revm dispatch. The Solidity Bundle contract groups fixed-size feature calls. Requests are counted individually even when they share an HTTP POST.

This optimization requires custom local software. The timed execution uses native arithmetic inside that interpreter. Results are specific to this fixture. They do not imply ordinary node speed, permanent mainnet storage or a proof of execution.

The [page cache experiment](#faster-first-token-on-macos) averaged **2.58 seconds per generated token** on the [eight-token replay](results/memo8.json). The first token took 5.26 s before auditing. Later steps averaged 2.13 s. The total after setup was 20.63 s including audits. A reliable five-second first response remains open.

## What the measurements show

The following table uses the original path without the optional page cache. Single observations after initialization on Apple Silicon. The wall average includes prompt evaluation, output feedback and projection audits. The first-token and later-token columns use the model step timer before the audit. Setup for the grouped two-prompt test was 2.02 s, excluding builds, downloads and process startup.

| Run | Tokens | Individual eth_call requests | HTTP POSTs | First token | Later mean | Wall time per token |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Arithmetic, stock revm dispatch](results/control.json) | 2 | 1,824 | 764 | 60.65 s | 32.41 s | 46.71 s |
| [Arithmetic, optimized](results/system.json) | 2 | 1,824 | 764 | 5.50 s | 2.21 s | 3.96 s |
| [Japan, optimized](results/system.json) | 2 | 1,824 | 764 | 5.78 s | 2.20 s | 4.10 s |
| [Japan, extended](results/extended.json) | 8 | 4,944 | 2,636 | 5.27 s | 2.35 s | 2.76 s |

The arithmetic prompt first emits a space. The visible 45 arrived on the second token, about 7.92 s into the optimized run. The stock control took 93.43 s in total and matched the optimized token IDs, projection digests and 271,039,728,413 aggregate gas across the simulated calls. This is a runtime speedup with the same gas accounting. The 500 million gas limit per call is a private fixture setting.

The eight-token completion was “ Tokyo, located in the Kanto region”. All eight greedy IDs match the [independent float32 reference](results/extended_cpu.json) using the original BF16 checkpoint. A [seven-position Ethereum prompt](results/custom.json) split across two passes matched the [v14 record](results/v14_split.json) through three generated tokens. Its first token required both passes. No layers were pruned or weights requantized. These checks cover a few prompts and cannot establish general reasoning parity.

The host handles tokenization, embeddings, scaling, KV history and orchestration. The local provider executes the projection and feature calls. The [parallel attention experiment](results/parallel.json) cut HTTP POSTs to 624 but slowed both short examples, so it remains optional.

## Reproduce

Run from this directory with Python, CPU PyTorch, tokenizers, NumPy, Foundry, Solidity 0.8.30, Rust and Cargo. The sibling v15 directory contains the model loader, contracts and baseline. Use the same pinned checkpoint and recover the index as documented in [the v15 instructions](../v15/REPLAY.md). Set K2CACHE to the absolute model directory. Avoid Python optimization flags, which disable checks.

```sh
(cd ../v15 && forge build && python -B index.py)
forge build
cargo build --locked --release
RAYON_NUM_THREADS=9 FULL=1 PAGES=32 NAME=trial32 python -Bu bench.py
```

The program creates the v15 contracts on ephemeral Anvil during initialization and then closes it. It loads their bytecode, the fixed dictionary and model into an immutable local revm database. The RPC fixture accepts only the required eth_call subset. It is bound to loopback and closes when the benchmark finishes. STOCK=1 selects unmodified dispatch. FULL=1 adds success, revert and out-of-gas comparisons with stock revm. The bench checks every supplied v15 projection digest and greedy token before recording it.

## Grouped requests and system SHA-256

speed.py sends sibling projections that share an activation in a single HTTP batch. Each remains a separate eth_call. On macOS, the optimized path uses CommonCrypto for Ethereum's existing SHA-256 precompile, with the same per-word charge. Other platforms keep revm's implementation. All weight proofs are still checked. The test fixture accepts only its own canonical JSON-RPC batch format.

```sh
RAYON_NUM_THREADS=9 FULL=1 PAGES=32 NAME=trial python -Bu speed.py
```

The saved system.json records 1,824 eth_call requests in 764 HTTP batches per two-token example. v15 used 6,610 requests. The two initial completions matched v15, including the exact projection digests. The first tokens still took over five seconds. The historical test32.json was captured before the grouped requests and system hash implementation.

Run `python3 -B verify.py` for offline record comparisons. For a fresh replay use a working copy, as recording custom prompts replaces results/custom.json. The CLI accepts up to 32 processed positions including the start token and previously generated tokens. This is a harness limit. Keep assertions enabled.

```sh
export RAYON_NUM_THREADS=9
STOCK=1 CASES=0 STEPS=2 NAME=trial_control python -Bu speed.py
CASES=1 STEPS=8 NAME=trial_extended python -Bu speed.py
PROMPT='<|begin_of_text|>The capital of Japan is' STEPS=8 NAME=trial_extended python -Bu ../v15/reference.py
PARALLEL=1 FULL=1 NAME=trial_parallel python -Bu speed.py
python -Bu ask.py 'The native currency of Ethereum is' --tokens 3 --record
```

## Faster first token on macOS

The optional MEMO_PAGES mode computes digests of immutable state pages at setup. A length and prefix lookup narrows the candidates. Reuse requires equality of **every byte** across all shards. A miss or a prefix collision falls back to ordinary hashing. Merkle verification, gas charges, layer count, model inputs and sampling stay the same. No prompts, model outputs or activations are cached by this change. The Rust test mutates inputs at the shard boundary and final byte and checks insufficient gas.

After a [pilot](results/memo.json), three fresh processes ran both short prompts with the optional cache and full controls. The [first](results/memo1.json), [second](results/memo2.json) and [third](results/memo3.json) runs used 1.87–1.92 s of setup each. Medians across the six completions were 4.79 s for the first token, 1.93 s for the second and 3.46 s per generated token including audits after setup. First-token computation took 4.74–4.92 s. With its audit, this rose to 4.91–5.09 s, with three of six above five seconds. For the arithmetic example, the first token is whitespace and the visible answer takes both steps.

To reproduce with the existing checkpoint on macOS, run the following from v16 after building. Use a fresh process for each trial. See verify.py for checks across all recorded runs.

```sh
cargo test --release --locked
export RAYON_NUM_THREADS=9 MEMO_PAGES=1
for n in 1 2 3; do FULL=1 NAME=repeat$n python -Bu speed.py; done
CASES=1 STEPS=8 NAME=repeat8 python -Bu speed.py
python -Bu ask.py 'The capital of Japan is' --tokens 8
unset MEMO_PAGES
```
