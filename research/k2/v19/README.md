# K2 v19 • Compiling exact weights into standard EVM code

The goal is to speed up the IFM K2-Horizon-0.9B checkpoint while holding the v18 numerical path fixed. Each of 197 dense matrices, including the language head, is compiled offline into ordinary EVM bytecode. A stock Anvil 1.8.5 development node executes the bytecode using eth_call. No native projection functions, modified interpreter, custom precompiles, GPU or paid transactions are involved.

## Results

All timings are local. Setup includes loading and checking the checkpoint and installing the contracts in a disposable fixture. It excludes the offline compiler and preflight probes. Wall time after setup includes the projection audits, feedback of predicted IDs and RPC overhead. The first output includes processing six input positions. Each run used a single local node, with a fresh process for each configuration. Treat small timing differences cautiously.

| Two-token run | First compute | Next compute | Wall after setup | Reads | Projection gas for second token |
| --- | ---: | ---: | ---: | ---: | ---: |
| [v18 scheduled](../v18/results/scheduled.json), math | 31.62 s | 14.84 s | 46.66 s | 3,444 | 46.02B |
| v18 scheduled, Japan | 37.93 s | 19.17 s | 57.41 s | 3,444 | 46.02B |
| [Signed tiles](results/compiled.json), math | 15.25 s | 6.93 s | 22.40 s | 3,142 | 17.59B |
| Signed tiles, Japan | 15.23 s | 6.96 s | 22.38 s | 3,142 | 17.59B |
| [Signed tiles, shape schedule](results/tuned.json), math | 12.63 s | 4.78 s | 17.64 s | 4,172 | 17.86B |
| Signed tiles, shape schedule, Japan | 13.42 s | 5.00 s | 18.65 s | 4,172 | 17.86B |

The arithmetic prediction was a space followed by 45. The first visible number therefore required both steps. The other two-token completion was “ Tokyo,”. All four v19 completions matched v18 across the projection audit digests and emitted token IDs. The signed shape schedule reduced second-step projection gas by 61.2% but increased requests. The simpler signed schedule reduced the second step from 994 to 927 reads and reduced projection gas by 61.8%. Setup was 21.72 s and 22.03 s for the signed and signed shape runs, respectively.

### Sustained decoding

The longer test feeds back each prediction for eight successive tokens, continuing the Japan prompt. All eight IDs and all projection digests must equal the [v17 reference](../v17/results/tight8.json). The resulting text was “ Tokyo, located in the Kanto region”. Follow-up times below include all seven steps after the first token, including audit and feedback.

| Eight-token run | Setup | First wall | Mean next wall | Total wall after setup | Reads per next token |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Signed, balanced](results/balanced8.json) | 24.34 s | 15.20 s | 6.14 s | 58.17 s | 1,330 |
| [Uniform, shape](results/uniform8.json) | 25.02 s | 12.77 s | 5.03 s | 47.94 s | 1,442 |
| [Uniform, balanced](results/uniformBalanced8.json) | 29.35 s | 15.26 s | 5.78 s | 55.71 s | 1,330 |

The fastest long run took 47.94 seconds for eight tokens including prompt processing, or 5.99 s per generated token after setup. The seven later steps ranged from 4.55 to 5.59 s of computation before audits. Sustained delivery under five seconds remains open. The shape schedule used 12,824 calls in total, compared with 11,340 for balanced. Each configuration was timed once, so timings do not isolate CPU load or thermal effects.

## Execution boundary

- [tiles.py](tiles.py) checks the original checkpoint SHA-256, v15 index, all 8,028 source page hashes and shapes. [src/main.rs](src/main.rs) emits 478,272 straight-line programs of 16 rows by 128 columns. An independent parser in the compiler decodes the instructions and compares every one of the 979,501,056 coefficients with the original BF16 value scaled by 2^45. Each row factors out a common power of two. All shifts are exact.
- Signed tiles reuse up to 15 activations from the EVM stack. ADD preserves the sign carried by the previous partial sum. SUB computes product minus previous sum and flips that sign. A final negation when needed and a left shift restore the row. Uniform tiles add a row bias B so the inner instructions always use ADD. The tile sums the inputs as it removes them from the stack and subtracts B times that sum once per row before rescaling. The bias cancels exactly in modular arithmetic.
- [Tiles.sol](src/Tiles.sol) checks the actual EXTCODEHASH values of all programs for a group of 64 rows, the width and the combined group and tile index against a 13-level SHA-256 Merkle path. It then uses STATICCALL on each authenticated tile, checks output lengths and sums the partial results. Packed inputs use 128-bit lane spacing. A full row sum has absolute value below 5120 × 2^61 × 2^48, less than 2^122. The inherited decoder corrects the low-lane sign carry. See [signed](results/layout.json) and [uniform](results/uniform.json) commitments. For the uniform run the harness checks the original runtime hash and replaces only the single PUSH32 root literal. The offline compiler checks establish how these commitments relate to the source checkpoint.
- The v17 vector and packing runtimes are unchanged. The host still handles embeddings, tokenization, numerical scaling, positional coefficients, KV history, transport, proof construction and audits. Every inference call is a separate HTTP POST to loopback. The harness checks that the block number stays unchanged during inference. This measures standard EVM computation in a private state provisioned with anvil_setCode. It does not demonstrate mainnet installation, end-to-end decentralized serving or performance on public RPC providers.
- The simple schedule groups up to twelve 64-row groups per request with nine workers and a 500M gas cap. The other schedules use ten workers and a 50M cap per eth_call. They split projection and feature work according to matrix shape. Balanced uses fewer packets for the smaller features and larger chunks for some projections. Gas totals count only gas measured inside project across all calls. They exclude other contracts, intrinsic gas and deployment. They are simulated gas units, with no ETH spent.
- Storage is the main drawback. v18 stores 1.96 GB of projection data plus a 54 KB dictionary. Signed tiles occupy 6.86 GB and uniform tiles 7.49 GB before account overhead. The largest tiles were 15,707 and 16,679 bytes respectively. The faster representation increases the cost of a hypothetical deployment. Keep the compact path for storage-sensitive experiments.
- This is regression evidence on two short prompts. The model architecture, BF16 weights, layer count, feature arithmetic and full output head are retained. These tests cannot establish unchanged reasoning across arbitrary prompts, exact equivalence to every floating-point implementation or long-context throughput.

## Reproduce

Use the [v15 setup](../v15/REPLAY.md) through index generation with an absolute K2CACHE and the same Python environment. Use separate build directories for Foundry, Rust with Cargo.lock, and Python with assertions enabled. Allow 15 GB of extra disk for both generated representations plus temporary rebuild space, and enough RAM for an Anvil process holding the chosen representation. The generated code stays in the local cache. Run from this directory.

~~~sh
python3 -B verify.py
(cd ../v15 && forge build && python -B index.py)
(cd ../v17 && forge build)
forge build
cargo build --locked --release
unset K2_UNIFORM
python -B tiles.py
python -B negative.py
python -Bu replay.py --case both --name my_compiled
python -Bu replay.py --case both --schedule shape --name my_shape
python -Bu replay.py --case long --schedule balanced --name my_balanced8
export K2_UNIFORM=1
python -B tiles.py
python -B negative.py
python -Bu replay.py --case long --schedule shape --name my_uniform8
python -Bu replay.py --case long --schedule balanced --name my_uniform_balanced8
~~~

The offline verifier checks published records only. Actual replay requires the model and the builds. The runner rejects an existing record name. Its three preflight tests compare paired inputs including near-boundary values with scalar arithmetic and require a modified proof to revert. The separate negative test checks changed code, changed starting tile, an out-of-range input and restoration of the original code.
