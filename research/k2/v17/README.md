# K2 v17 • Fewer Ethereum read calls

The local accelerator reproduced the [eight-token Japan completion](results/tight8.json) in **18.23 s** after setup, averaging **2.28 s per generated token**. All eight greedy IDs matched the [float32 CPU reference](../v16/results/extended_cpu.json) from the original BF16 checkpoint. The first token took 5.17 s including the projection audit. The short tests still exceed five seconds to first output.

These are local measurements. The fast path requires the custom interpreter described below. The mainnet CASP3R deployment and website are separate. No weights or code were installed on mainnet.

## Results

The two-token cases use six input positions including the start token. The table shows wall time after initialization, including prompt processing, verification and decoding. The arithmetic response starts with a space. Its visible answer, 45, requires the second token.

| Implementation and workload | eth_call requests | HTTP POSTs | Total wall time | Per output token |
| --- | ---: | ---: | ---: | ---: |
| [v16 arithmetic, first repeat](../v16/results/memo1.json) | 1,824 | 764 | 6.89 s | 3.45 s |
| [v17 packing pilot, arithmetic](results/trial.json) | 1,240 | 764 | 10.45 s | 5.22 s |
| [v17 wide, arithmetic](results/wide.json) | 1,570 | 624 | 8.16 s | 4.08 s |
| [v17 tight, arithmetic](results/tight.json) | 1,100 | 624 | 7.26 s | 3.63 s |
| [v17 tight, Japan](results/tight.json) | 1,100 | 624 | 6.70 s | 3.35 s |
| [v16 Japan, eight tokens](../v16/results/memo8.json) | 4,944 | 2,636 | 20.63 s | 2.58 s |
| [v17 tight, Japan, eight tokens](results/tight8.json) | 3,560 | 2,496 | 18.23 s | 2.28 s |

The two-token cases use 39.7% fewer requests and 18.3% fewer POSTs. Subsequent tokens use 410 requests each, down from 520. The eight-token replay reduced request and response body bytes from 1,298,052,376 to 1,068,083,608 and simulated aggregate gas from 694,363,837,067 to 684,828,991,272. All counts exclude setup. Each attention step retains the full preceding key and value history within this fixture's limit.

Treat timings as individual observations on Apple Silicon. The arithmetic run was slightly slower than the v16 repeat even though there were fewer calls. The eight-token improvement needs confirmation on broader workloads. The JSON field seconds measures computation before auditing. first_wall includes earlier prompt chunks, verification and decoding. wall_seconds spans all output tokens. File recording between tokens is included when enabled.

## Longer input

A new [20-position prompt](results/bag.json) read “A bag contains 3 blue balls and 5 red balls. The total number of balls is”. The model generated “ 8. If 2 balls are”. Generation stopped at the requested eight tokens. All eight matched the [independent CPU run](results/bag_cpu.json). This is a greedy completion, so it continued after answering.

Four prompt passes handled 6, 6, 6 and 2 positions. The first output was whitespace at 22.93 s. The visible 8 appeared at about 25 s. Total time was 39.00 s for eight outputs including audits, averaging 4.87 s per token after setup. It took 5,352 individual requests across 3,420 HTTP POSTs. Subsequent computation averaged 2.25 s per step. The first response remains the bottleneck. These few matching examples do not establish parity on all tasks.

## Standard EVM control

A separate [unmodified Anvil 1.8.5 replay](results/standard.json) ran the tight profile with ordinary opcode dispatch. It took **154.51 s for two tokens** on the arithmetic case after 14.64 s of initialization. The first token was a space after 97.01 s. The visible 45 came with the second token. Its projection hashes, token IDs, raw payload lengths and inner projection gas matched the corresponding fast run. [The Anvil pilot](results/anvil.json) took 150.03 s. Both were slower than the [v15 Anvil baseline](../v15/) on this example. Fewer, heavier calls left less independent work for concurrent requests. This test does not isolate all sources of timing variation.

Anvil received one HTTP POST per eth_call. The local accelerated provider batches them. The two engines also differ in interpreter, transport and setup, so the timing ratio is specific to the complete test paths. The five-second goal on unmodified Ethereum software remains open.

## How it works

- [Pack.sol](src/Pack.sol) sends bounded groups of read-only STATICCALLs to two local accounts. The host still supplies the original activation pairs and weight membership proofs. Each individual subcall verifies its inputs. A revert, unexpected result length or out-of-range compact value reverts the group. Paired projection results preserve all 256 bits. Single-lane results and vector outputs drop redundant sign extension only after an exact range check.
- [Vector.sol](src/Vector.sol) keeps the fixed-point formulas, order of operations and ABI of the v15 nonlinear functions. It uses bounded loops for normalization, rotation, attention, gating, residuals and argmax. The host constructs causal prefixes before packing attention requests and compares each grouped projection input to the original per-matrix request. There is no model pruning, new quantization, reduced vocabulary or answer cache.
- The pilot packs up to 54 pages using the v15 feature code. The wide profile uses Vector with direct 32-page projections to allow greater parallelism. The tight profile combines Vector with 54-page packs, each composed of calls of at most 27 pages. The projection bytecode stays pinned across all three. The 500 million gas ceiling is local. A tight request exceeded 466 million gas in the benchmark.
- The Anvil backend uses standard Ethereum bytecode and direct HTTP requests against a temporary unmodified node. During setup, the harness loads weight shards directly into development state using anvil_setCode. Stock mode uses ordinary revm dispatch behind the v16 loopback provider. Fast mode adds local native acceleration for the pinned matrix loop and optional system hashing. The [adapter](src/lib.rs) isolates activations between calls. Rust builds reuse v16 source via [build.rs](build.rs).
- The host handles tokenization, embeddings, scaling, position coefficients, dispatch, KV state, output reconstruction and auditing. The local fixture uses up to 32 processed positions. No public node was benchmarked. Even a successful read-only replay provides no consensus record or mainnet deployment estimate.

## Reproduce

For offline record checks in this directory, use `python3 -B verify.py`. This checks saved evidence only. For execution, first follow the [v15 setup](../v15/REPLAY.md) through index generation. Keep K2CACHE absolute, activate that Python environment and run the following from v17. Use Solidity 0.8.30 and keep Python assertions enabled. The model is downloaded separately.

```sh
(cd ../v15 && forge build && python -B index.py)
forge build
python -B differential.py
python -Bu run.py --engine anvil --profile tight --case math --name local
```

The optional custom interpreter requires Rust and Cargo. Keep its target directory separate from v16 because the two builds share a library name. The recorded fast runs used the macOS immutable page digest cache. Only an exact match of every input byte can reuse a digest. Other platforms use the default precompile.

```sh
export CARGO_TARGET_DIR="$PWD/target"
cargo build --release --locked
cargo test --release --locked
export RAYON_NUM_THREADS=9 MEMO_PAGES=1
python -B nested.py
python -Bu run.py --engine fast --profile tight --name local_fast
python -Bu run.py --engine fast --case japan --tokens 8 --name local_eight
python -Bu run.py --engine fast --prompt 'The capital of Japan is' --tokens 8
```

Use an unused name to save a record. Omit --name to avoid saving prompt text to results. The --prompt path takes arbitrary raw completions within the test context. It does not read expected answers to select the next token.

## Additional checks

The Anvil differential test checked 35 feature cases against v15, including proof rejection, signed input bounds, maximum attention length and argmax ties. It also exercised two successful packs and six expected reverts. The [nested comparison](results/nested.json) checked 15 cases with fast and standard revm dispatch. The checks require identical output bytes, gas and execution status for all three matrix widths, including two distinct activation buffers, a corrupt second proof, a 15 million gas limit and a nonzero upper lane in single mode.

To repeat the longer case and its independent CPU control, run from this directory with the same environment as above.

```sh
q='A bag contains 3 blue balls and 5 red balls. The total number of balls is'
PROMPT="<|begin_of_text|>$q" STEPS=8 NAME=local_bag python -Bu ../v15/reference.py
python -Bu run.py --engine fast --prompt "$q" --tokens 8 --name local_bag
```
