# K2 v29 • Exact per-matrix weight lookup

**The full model used 26.50% less simulated gas for the first prediction than the v25 hybrid.** The same local Anvil node returned that prediction in 32.23 seconds with v29 and 57.60 seconds with v25. The output token, rolling digest of layer states including the key/value cache, and digest of the full vocabulary scores matched. Both tests used a single eth_call after setup.

The [IFM/K2-Horizon-0.9B checkpoint](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f) still has 1,078,285,824 parameters. K2's 28 layers and 64,256 output scores remain in use. No student model, answer bank, approximate routing, pruning or retraining is involved. The math follows the v25 fixed-point implementation. Exact weight recovery and matched finite tests cannot establish all-prompt equivalence to a floating-point implementation.

These are local research results. No public deployment, wallet use, spending or changes to CASP3R production occurred.

## Storage and standard EVM

| Metric | [v25 hybrid](../v25/results/hybrid.json) | [v29 Twin](results/twin.json) |
| --- | ---: | ---: |
| Code pages for model data and tables | 63,210 | 62,167 |
| Page bytes, including STOP prefixes | 1,549,903,968 | 1,519,933,745 |
| Estimated deployment gas | 338,496,254,899 | 331,946,401,761 |
| Deployment at an illustrative 0.05 gwei | 16.925 ETH | 16.597 ETH |
| First prediction, inner gas | 62,294,439,593 | 45,784,522,662 |
| First prediction, seconds on one local node | [57.60](results/baseline.json) | 32.23 |

The page reduction is 29,970,223 bytes, or 1.93%. The [v26 layout](../v26/) is smaller at 1.433 GB and took 148.07 billion gas on this prompt. v29 improves the faster v25 hybrid. It does not set the smallest storage record.

At the assumed price, the 1 ETH goal requires another 93.97% cut in deployment gas. At this size a constant price of roughly 0.00301 gwei would put the modeled gas at 1 ETH. This scenario is not a live quote. The [v22 estimate](../v22/footprint.py) covers individual page creations plus actual private receipts for four controllers. The replay checks 17 sample creations against the formula, including a repeated first page. Ordinary deployment would assign different addresses. A production addressing scheme and its costs remain open.

The model resides in preloaded contract code on a private chain with ID 31337. Setup uses anvil_setCode for the data pages. The caller supplies only token IDs and a count from a clean standard-library subprocess. The model reads the resident pages and executes the inference loop in the EVM. Tokenization and display stay outside. The local node permits 900 billion gas per call. Public RPC feasibility and a mainnet deployment remain unverified.

### Why the layout works

1. [Survey](survey29.py) counts the exact BF16 patterns in all 197 projection matrices. A 2,015-entry table per matrix reduces the exceptional coefficients from 17,948,471 in v23 to 13,676,800. The global table maps each pattern to its exact signed integer after multiplication by 2⁴⁵.
2. The [encoder](codec.c) writes eight 11-bit indices in 11 bytes and reserves a zero contribution for exceptions. Each exception occupies three bytes carrying an 11-bit gap and a 13-bit global index. A zero index can extend a gap. This checkpoint needed no extensions.
3. [Twin](src/Twin.sol) loads the signed coefficients once per matrix into 32-byte memory words. It reads two 11-byte row segments per MLOAD and reuses the eight activations. The full projection still includes every correction. The controller and compressed embedding reader are unchanged from v25.
4. A separate [NumPy decoder](audit29.py) rebuilt the saved bytes, verified the directory and compared all 979,501,056 projection entries with the pinned BF16 file, byte for byte. The [audit record](results/audit.json) includes a digest across the reconstructed matrices. The v25 embedding and auxiliary commitments are unchanged.

The [six schedules](results/schedule.json) returned identical data on three matrix widths. The sum of the three probe costs fell from 698,244,624 gas with one row per loop to 523,962,086 with Twin. The [single-row end-to-end control](results/stock.json) took 60,467,107,240 gas. Matrix checks cover single inputs, paired inputs and forced fallback at each width. Substituting data in the dictionary, matrix directory, palette or projection stream led to a revert.

### Output checks

| Prompt or task | Result | Reference and verification |
| --- | --- | --- |
| Hello | Comma | Same-node v25 and v29, one token |
| Capital of Japan | Tokyo, | Stock Anvil, two tokens, matching [v23](../v23/results/full.json) |
| 17 + 28 | 45 | Stock Anvil, two tokens, matching v23 |
| Capital of Japan, longer run | Eight tokens | Custom revm, matching [v25](../v25/results/accelerated.json) |
| Complete a Python square function | `number * number` followed by a new definition | Five tokens matched both references |
| Continue 3, 6, 12, 24 | `48, ...` | Four tokens matched both references |

The last two prompts compare [original FP32 evaluation from BF16](results/cpu.json), [v25](results/previous.json) and [v29](results/current.json). Tokens matched across all three. The two EVM versions also matched all tested state and score digests. FP32 here checks generated IDs only. The prompts are short and the controller still has a 32-position window.

## Optional private interpreter

| Single local run | [Wide products](results/wide.json) | [Range checked](results/accelerated.json) |
| --- | ---: | ---: |
| Hello, one output | 3.03 s | 2.76 s |
| Japan, first output including prompt | 8.88 s | 8.06 s |
| Japan, mean of seven subsequent outputs | 2.00 s | 1.84 s |
| Japan, eight outputs total | 22.88 s | 20.94 s |

The Japan completion was “Tokyo, located in the Kanto region”. Both builds evaluated 9,597,616,128 projection coefficients and accounted for 429,959,049,748 inner gas. The checked version used narrower accumulation for 6,719,668,224 of those coefficients. This is a private in-process revm benchmark. The five-second target was reached for subsequent tokens here. First output on this prompt and the stock Anvil measurements remain above target.

The [Rust extension](src/lib.rs) pins the Twin bytecode hash. It replaces only the audited projection loop, preserving its gas accounting. The common weights share powers of two. Where the largest reduced weight times the sum of absolute inputs fits a signed 64-bit accumulator, the narrower path is exact even for partial sums. Otherwise the interpreter uses wider arithmetic. It restores the common scale before applying full-width corrections. The cache compares the complete relevant bytes and lives within the execution. Both interpreter builds check output bytes, status and gas against ordinary revm for 12 cases, including fallback and low gas. [Static gas audit](cost29.py) covers the pinned operation ranges. Re-audit after compiler, metadata or bytecode changes.

Wall times are individual local observations after setup. Other jobs overlapped parts of the Anvil and additional prompt runs. The two final interpreter builds ran sequentially after those jobs finished. Gas and byte counts are more reproducible than timings.

## Reproduce

Run the standard-library record checks with assertions enabled. They compare stored reports and references without rerunning inference.

~~~sh
python3 -B verify.py
~~~

For regeneration use a separate checkout. Follow the [v25 build setup](../v25/) through its stream build, with absolute K2CACHE, the original restored.safetensors, tokenizer, v23 stream and v17/v23/v25 Foundry artifacts. The Python environment used NumPy, PyTorch and tokenizers on Apple Silicon. Foundry was 1.8.5 with solc 0.8.30. The scripts write generated data to K2CACHE/v29 and replace local reports. Use only the private harness.

~~~sh
mkdir -p "$K2CACHE/v29"
cc -O3 -shared -fPIC codec.c -o "$K2CACHE/v29/codec.so"
python -Bu survey29.py
python -Bu build29.py
python -Bu audit29.py
python -B link29.py
forge build
python -B cost29.py
python -Bu schedule.py
python -Bu replay29.py
python -Bu final29.py
~~~

The optional private interpreter uses the v16 harness and the locked revm packages. The earlier v23 interpreter is required for the two additional v25 comparisons. Use separate Cargo target directories.

~~~sh
export CARGO_TARGET_DIR="$K2CACHE/target23"
(cd ../v23 && cargo build --release --locked)
python -Bu compare29.py cpu
python -Bu compare29.py previous
export CARGO_TARGET_DIR="$K2CACHE/target29"
cargo build --release --locked --features wide
python -Bu accelerated29.py --wide
cargo build --release --locked
python -Bu accelerated29.py
python -Bu compare29.py current
python3 -B verify.py
~~~

Only source and measurements are published. The checkpoint and generated data pages stay outside GitHub.
