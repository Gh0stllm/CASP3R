# K2 v18 • Faster projections on stock Anvil

The scheduled kernel runs standard EVM bytecode on unmodified Anvil 1.8.5. The two-token arithmetic replay took **46.66 seconds** after setup. The same prompt on the [v17 stock backend](../v17/results/standard.json) took 154.51 seconds. The v18 run used more requests than v17 to expose more work to concurrent execution. Against the faster [v15 baseline](../v15/results/rpc.json), v18 reduced both computation time and the number of requests.

These measurements are from a private Ethereum development state. The checkpoint and transformed projection data were provisioned locally. No signing, spending, mainnet installation, custom precompiles, native projection helpers or modifications to the execution client are involved. Public Ethereum RPC performance remains untested. The five-second target remains open on standard clients.

## Measurements

All entries use six prompt positions including BOS and two generated tokens. Computation time sums the two model steps. Wall time also includes projection audits and client feedback after setup. Each individual eth_call was sent using one HTTP POST. Initialization and preflight control calls are excluded.

| Case | Call cap | Read calls | First step | Second step | Compute | Wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v15 arithmetic | 500M | 6,610 | 45.69 s | 23.50 s | 69.18 s | — |
| v17 arithmetic | 500M | 1,100 | 96.72 s | 57.43 s | 154.15 s | 154.51 s |
| [v18 Solidity, arithmetic](results/stripes.json) | 500M | 3,444 | 34.28 s | 15.83 s | 50.10 s | 50.30 s |
| [v18 scheduled, arithmetic](results/scheduled.json) | 500M | 3,444 | 31.62 s | 14.84 s | 46.46 s | 46.66 s |
| v15 Japan | 500M | 6,610 | 54.41 s | 31.58 s | 85.98 s | — |
| [v18 scheduled, Japan](results/scheduled.json) | 500M | 3,444 | 37.93 s | 19.17 s | 57.10 s | 57.41 s |

The arithmetic result begins with whitespace, so the visible 45 arrived at the second step. The other result was “ Tokyo,”. With the same 12-page limit as v15, the scheduled path cut computation time by 32.84% and 33.59% respectively. Both two-token measurements used 174,922,069,152 gas **inside the projection routines**, down 34.25% from 266,021,923,384. These sums exclude other contracts, transaction overhead and deployment. They are simulated gas accounting across many calls. Each prompt was measured once per configuration. Timing differences reflect the whole harness, including call scheduling, client workload and the v17 vector code.

## Alternative request sizes

The [isolated 50 million gas run](results/isolated50.json) used eight pages per projection request and split large feature packs. The arithmetic answer took 63.72 s across 4,660 successful reads. Model steps took 63.39 s, down 32.69% from 94.17 s for [v15 at the same cap](../v15/results/custom.json). The older run needed 10,046 reads. Every v18 inference request here was submitted with a gas field of 50 million. A public RPC may still enforce tighter constraints, and would need the actual state.

The [isolated load-balancing run](results/isolatedBalance.json) varied projection group size by matrix. It used **2,692 calls** at the higher ceiling and finished in **63.88 s**. It cut requests by 59.27% relative to v15. The fixed 12-page schedule was faster in this set of trials, making it the preferred latency configuration. The parameter --pages is an upper bound in balanced mode.

The [first cap test](results/cap50.json) and [first load-balancing test](results/balance.json) overlapped on the same computer. They are retained as correctness controls only. Their elapsed times are excluded. The two configurations ran again sequentially.

## What changed

1. [layout.py](layout.py) checks the pinned IFM/K2-Horizon-0.9B checkpoint, v15 index hash and all 8,028 original page hashes. It rearranges each page into groups of eight adjacent columns across rows. Each original BF16 pattern maps to a two-byte offset into a 54,256-byte dictionary of signed integers scaled by 2^45. All 6,782 distinct encodings convert exactly. The builder reconstructs and compares all 979,501,056 source projection entries before finishing. The projection payload remains 1,959,002,112 bytes.
2. The new layout has a **different Merkle root**. Both commitments appear in the [manifest](results/layout.json). Solidity verifies the new root and dictionary on read. The offline conversion check establishes correspondence with the original checkpoint. The new membership proof alone cannot establish that correspondence.
3. [Stripes.sol](src/Stripes.sol) loads eight input words once per strip, reuses them across all rows, then accumulates into the destination vector. A verified offset directly addresses a dictionary entry. The EVM packs two signed lanes with 128-bit separation as in v15. Each input magnitude is below 2^61 and each decoded weight below 2^48. Even a 5,120-term sum is bounded by 2^122. The existing host carry correction restores the two signed outputs.
4. [schedule.py](schedule.py) emits the same inner loop using ordinary EVM instructions. It keeps all eight inputs on the stack and removes redundant swaps and spills. It only accepts one known compiler runtime hash and keeps all outside jump destinations fixed. The base Solidity runtime and the scheduled runtime have separate hashes. A compiler, source, metadata or path change may require a fresh audit before rebuilding the scheduled version.
5. The runner retains the 28 layers, BF16 checkpoint, full output head and previous fixed-point feature arithmetic. It imports the v17 vector and transport harness in Anvil mode. The host supplies tokenization, embeddings, positional coefficients, numerical packing and scaling, KV history, audit logic and orchestration. No custom revm library is loaded. The read phase checks that the local block number stays fixed.

Matching projection digests and greedy IDs on these prompts is a regression test. It does not establish general model quality, exact equivalence of all fixed-point operations to a floating-point model or long-context performance.

## Reproduction

Use the pinned [v15 setup](../v15/REPLAY.md) through index generation in the sibling v15 directory. Keep its virtual environment active and K2CACHE set to the absolute data directory. The original setup used little-endian Apple Silicon, Foundry 1.8.5, solc 0.8.30, Python 3.9, NumPy 2.0.2, CPU PyTorch 2.7.1 and tokenizers 0.21.4. Allow about 2 GB of extra disk space for converted pages, plus the source model, build products and free RAM for a temporary node. Build each version from its own directory to keep Solidity metadata consistent. Use a fresh process per timing run and keep Python assertions enabled.

```sh
(cd ../v15 && forge build && python -B index.py)
(cd ../v17 && forge build)
forge build
python -B layout.py
python -B differential.py
python -Bu benchmark.py --case math --name my_solidity
python -Bu benchmark.py --case both --kernel scheduled --name my_scheduled
python -Bu benchmark.py --case math --kernel scheduled --cap 50 --pages 8 --name my_small
python -Bu benchmark.py --case math --kernel scheduled --balance --pages 32 --name my_balanced
```

The benchmark requires a fresh result name so a rerun cannot silently replace a published record. It uses an ephemeral loopback Anvil node, installs data using anvil_setCode, and shuts the process down on exit. The two prompts come from the v15 test records. The runner feeds the first prediction back into the model and compares records after each step. No wallet or funded account is needed. To inspect the scheduled runtime independently, run `python3 -B schedule.py` after building Solidity. It prints the full runtime in hex.

## Verification

Run `python3 -B verify.py` from this directory to reconcile saved records offline. Use the full procedure above to check actual execution. The [differential test](differential.py) covered a full or partial page of each of seven distinct shapes, 296 rows in total. It compared every output word for both EVM kernels against scalar arithmetic on the original checkpoint with signed boundary inputs. All 44 rejection checks passed for corrupt membership proofs, out-of-range activations and a modified dictionary. The [per-shape record](results/differential.json) lists input dimensions, output digests and inner gas for each implementation.

The compiler consumes absolute memory addresses for the lookup table. The memory guard rejects an incompatible memory layout. The scheduled version additionally pins the entire runtime before replacing a code block. Keep these guards in place when changing compiler flags or adapting the kernel. Neither the experiments nor the checking scripts constitute an independent audit.
