# K2 v37 · Fixed scratch space for projections

The second stock read used **2,170,617,864 fewer gas units** than [v36](../v36/). The output tokens, hidden-state digests, KV continuation digests and score digests matched. Only the projection runtime changed. This experiment uses local preloaded EVM state and leaves public CASP3R untouched.

## Results

| Workload | v36 inner gas | v37 inner gas | Saving |
| --- | ---: | ---: | ---: |
| Stock Anvil, six input IDs and first prediction | 117,769,663,462 | 111,653,909,214 | 5.19% |
| Fresh stock Anvil, one new position | 39,164,981,598 | 36,994,363,734 | 5.54% |
| Accelerated two-turn chat | 2,593,055,064,513 | 2,457,906,393,513 | 5.21% |

The [stock test](results/stock.json) returned IDs 31028 and 13 for “The capital of Japan is” and rejected a damaged prefix on the second node. The calls took 96.58 s and 30.64 s, excluding model setup. Previous times were 95.20 s and 33.57 s. Runs overlapped other tests, so no speedup is established. Inner gas excludes transaction overhead, final ABI encoding and work outside the controller.

The [accelerated control](results/fast.json) matched stock inner gas and last-position gas on both requests. The [two-turn conversation](results/dialogue.json) matched the CPU reference by token digest across 35 generated IDs and v36 at all six call boundaries. [Additional continuations](results/continuations.json) matched the saved IDs, states and full score digests for addition, Python and a doubling sequence. These are short regression cases. They establish neither general reasoning ability nor floating-point equivalence on arbitrary prompts.

## Gas accounting for one decode

[The assembler](kernel37.py) verifies the v30 runtime digest, preserves all external branches and keeps the 6,481-byte runtime size. The kernel uses an unused 1 KiB interval at 122,880 between the global dictionary and the sparse adjustment table. It clears this range, accumulates 8 or 32 rows at constant addresses and copies only the completed rows back. The input end stays on the stack. All shifts, products and sums preserve the existing integer arithmetic.

Rare corrections use a running position in bytes. For position p and width w, the column byte offset is (32p) mod (32w). Rounding floor(32p / w) down to a multiple of 32 gives the row byte offset. The packed sum of four nonnegative gaps is checked against the group limit before any update. Literal handling remains unchanged.

| Component | Count | Gas saved per unit | Total saved |
| --- | ---: | ---: | ---: |
| 8 rows × 8 inputs | 3,440,640 | 150 | 516,096,000 |
| 32 rows × 8 inputs | 2,966,016 | 367 | 1,088,527,872 |
| Four sparse adjustments | 3,403,348 | 168 | 571,762,464 |
| Added setup and copy | 20,376 | −222 or −305 | −5,768,472 |

The net matches the independent stock measurement exactly. [Verification](verify.py) recomputes the counts from the shared layout. [NumPy reconstruction](audit37.py) checks the scaled addresses and all 979,501,056 projection weights against the original checkpoint. [15 stock buffer checks](results/compare.json) cover all three widths with single, paired, fallback, extreme and zero inputs.

## Scope and reproduction

Model pages stay at 1,508,837,691 bytes across 61,669 pages. Deployment cost is unchanged under the previous size estimate. Both stock nodes are private Anvil instances with a 900 billion gas call limit and code loaded at fixed addresses. The optional revm interpreter substitutes a host projection loop and charges modeled gas. The chat and additional continuations use that accelerator. No public deployment, public RPC performance test, transaction or wallet is involved.

Run the offline verification from this directory with Python. For live local reproduction, prepare the [v36 dependencies](../v36/README.md) and build its Hybrid first. Use the same model files and K2CACHE. The optional accelerator needs its own target directory.

~~~sh
python3 -B verify.py
python3 -B kernel37.py
python3 -Bu audit37.py
python3 -Bu compare.py
python3 -Bu stock37.py
export CARGO_TARGET_DIR="$K2CACHE/target37"
cargo build --release --locked
python3 -Bu accelerated37.py
python3 -Bu continuations.py
python3 -B verify.py
~~~
