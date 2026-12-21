# K2 v23 • Shared EVM code and lossless weight lookup

This local prototype reduces the executable weight and data pages from **7.003 GB to 1.618 GB** while retaining the same 1,078,285,824 parameters. One call supplies token IDs and a prediction count. All model data is in the node before inference starts. The model runs all 28 layers and scores every vocabulary token. There is no retrieval from a file server or second model during the call.

**The 1 ETH target remains open.** The smaller representation roughly doubled the simulated gas for the two short prompts. A private, accelerated revm interpreter achieved a 1.95-second mean for later tokens in an isolated test. Ordinary Anvil was far slower. All tests used private development state, no public network and no ETH. CASP3R's live site is unchanged.

## Storage and deployment arithmetic

| Item | v22 | v23 |
| --- | ---: | ---: |
| Projection pages, bytes including STOP where present | 6,804,144,809 | 1,418,747,162 |
| Lookup dictionary and directory, bytes | — | 73,180 |
| Other model pages, bytes | 198,831,326 | 198,831,326 |
| Total page bytes | 7,002,976,135 | 1,617,651,668 |
| Page count | 329,982 | 67,168 |
| Estimated separate page creation gas | 1,529,711,457,703 | 353,355,582,975 |
| Hypothetical page cost at 0.05 gwei | 76.49 ETH | 17.67 ETH |

Both page bytes and estimated gas fell **76.90%**. The [calculator](cost.py) processes every page. Twenty separate local creation receipts matched its formula and returned the exact code, including a maximum-cost page. See the [measurements](results/cost.json) and [v22 assumptions](../v22/footprint.py). The remaining pages are estimates. Three additional local contract creations used 3,245,987 gas combined. Page prices exclude those transactions, mapping real addresses and operational overhead. The benchmark uses anvil_setCode or an in-memory database to install pages at fixed addresses. Ordinary creation transactions produce different addresses. A deployable address scheme is still required.

At 0.05 gwei, 1 ETH pays for 20 billion gas, equivalent to **91.56 MB** at the measured average gas per page byte. That leaves about **0.68 bits per parameter** for all model data and requires another 94.34% reduction. Even the unchanged embedding pages exceed this budget. The empirical marginal entropy of the projection values is 10.506 bits per coefficient. This statistic describes an independent-symbol encoding and is not a general lower bound on compression. At the current size the effective price for a hypothetical 1 ETH page budget is approximately 0.00283 gwei, before overhead.

## What changed

The [encoder](codec.c) groups eight coefficients into eleven bytes. The most frequent 1,919 nonzero BF16 values have direct codes. Uncommon values contribute zero in the first pass and an exact correction from an explicit position and dictionary offset. [Layout construction](layout23.py) checks that every scaled coefficient is integral and that every packed group decodes back to its source values. Across 979,501,056 projection coefficients, 17,948,471 use the correction path. The original BF16 weights are preserved without pruning, approximate routing or a smaller vocabulary. The [layout record](results/layout.json) pins the checkpoint, dictionary and directory hashes.

The [Dense contract](src/Dense.sol) shares one multiply loop across all 197 matrices. It authenticates the signed Q45 lookup table and the matrix directory, then checks the rolling SHA-256 digest of each matrix's ordered groups before returning. The [Model contract](src/Model.sol) pairs adjacent prompt positions. An exact right shift allows two signed dot products to share one EVM word. If either input loses a bit, the contract runs the positions separately. Attention stays causal. The second position can see the first, and the first never sees the second. Feedback steps use one position at a time.

Embedding lookup, position tables, normalization, attention history, residuals, score calculation and greedy generation use the same conventions as [v22](../v22/). Text tokenization and display remain external. The limit is 32 processed positions. History lives only within the call. Fixed-point inference retains v22's rounding behavior. Matching a few prompts cannot establish reasoning parity across arbitrary inputs.

## Execution measurements

| Local configuration | Prompt | First prediction | Later mean | Whole call |
| --- | --- | ---: | ---: | ---: |
| [Stock Anvil](results/full.json) | Japan, two tokens | — | — | 260.28 s |
| Stock Anvil | Arithmetic, two tokens | — | — | 260.28 s |
| [Accelerated revm](results/short.json) | Japan, two tokens | 9.55 s | 2.01 s | 11.56 s |
| Accelerated revm | Arithmetic, two tokens | 8.88 s | 1.93 s | 10.81 s |
| [Accelerated revm under load](results/eight.json) | Japan, eight tokens | 13.18 s | 2.77 s | 32.57 s |
| [Accelerated revm in isolation](results/solo.json) | Japan, eight tokens | 8.71 s | 1.95 s | 22.34 s |

The two stock Anvil 1.8.5 requests ran concurrently on the same node and overlapped other research jobs. Each used one eth_call, 292 input bytes and 256 output bytes. Their overlapping wall times should not be added or interpreted as isolated latency. Each consumed about 234.52 billion gas inside generate, versus about 117.41 billion in v22. The simulation cap was 900 billion. The eight-token custom run consumed 591.46 billion simulated gas. These are local measurements with high gas ceilings and no public RPC performance claim.

The [optional Rust interpreter](src/lib.rs) uses the same deployed bytecode in an in-process revm 19.7.0 fixture. It replaces repeated opcode dispatch in a pinned Dense loop with native signed arithmetic and charges the corresponding opcode costs. It uses the system SHA-256 implementation on macOS. Acceleration requires this special node software. It does not lower on-chain gas. Timing probes observe existing GAS instructions with a local clock. The whole call returns once generation is complete, so a later-token interval is not a streaming latency. Setup and controls are excluded from the timed calls.

**Numerical checks.** The two stock calls returned “ Tokyo,” and “ 45”. Both matched v22's folded digests covering all 392 layer states with KV and four full score vectors. The custom interpreter matched the same tokens, digests and inner gas counts. Nine projection comparisons cover each width in one-lane, paired and fallback mode. Changed matrix data, directory and dictionary all reverted. Twelve custom-versus-unmodified revm comparisons cover return bytes, exit status and gas, including low-gas cases. Both eight-token runs matched the [v20 sequence](../v20/results/shape8.json) “ Tokyo, located in the Kanto region”. The eight-token internal digests agree between the two custom runs. Stock Anvil was only tested with two-token completions.

## Reproduction

From this directory, use Python with assertions enabled. For a consistency check of the published records without model files, run `python3 -B verify.py`. To execute the model, follow [v15 setup](../v15/REPLAY.md) through the pinned checkpoint and tokenizer. Set K2CACHE to an absolute path and use a separate build target for this version. The original environment was an Apple Silicon Mac with Foundry 1.8.5 and solc 0.8.30. The layout needs roughly 1.42 GB of temporary disk space beyond the checkpoint. Replays start a private loopback chain and need RAM for the complete model. Use unused record names.

~~~sh
(cd ../v17 && forge build)
forge build
cc -O3 -shared -fPIC codec.c -o codec.so
python -Bu layout23.py
python -Bu replay23.py --parallel --name my_stock
python -Bu replay23.py --prompt 'The capital of Italy is' --tokens 2 --name my_custom

# Optional private interpreter
export CARGO_TARGET_DIR="$PWD/target"
cargo build --release --locked
python -Bu fast.py --name my_short
python -Bu fast.py --long --name my_long
~~~

The interpreter uses the v16 harness via [build.rs](build.rs) and matches the exact Dense runtime. Recompiling modified Solidity or changing metadata requires a fresh audit of the instruction offsets, gas counts and runtime hash. Run cost.py in a scratch copy after moving the copy's cost.json out of results. No model weights are committed.
