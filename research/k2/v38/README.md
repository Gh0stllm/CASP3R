# K2 v38 · All 2,048 lookup slots and shorter corrections

This local experiment stores **3,723,239 fewer bytes across 153 fewer pages** than [v37](../v37/). The weight representation changes, while the checkpoint, 28 layers, vocabulary, arithmetic and chat interface stay fixed. No public RPC, wallet, public transactions or changes to production CASP3R were involved.

## Results

| Measurement | v37 | v38 | Reduction |
| --- | ---: | ---: | ---: |
| Model page bytes including STOP prefixes | 1,508,837,691 | 1,505,114,452 | 0.25% |
| Model pages | 61,669 | 61,516 | 153 pages |
| Three-page upload batches | 20,557 | 20,506 | 51 batches |
| Estimated gas for data batches | 329,240,497,006 | 328,420,793,039 | 0.25% |
| Stock EVM inner gas, six input IDs | 111,653,909,214 | 110,993,594,166 | 0.59% |
| Stock EVM inner gas, next position | 36,994,363,734 | 36,759,489,305 | 0.63% |
| Accelerated two-turn chat, modeled inner gas | 2,457,906,393,513 | 2,443,314,738,858 | 0.59% |

[Stock Anvil](results/stock.json) returned IDs 31028 and 13 for “The capital of Japan is” with matching state, score and KV continuation digests. A second process resumed from the client cache. It rejected a damaged prefix. The two local calls took 97.62 s and 31.60 s excluding setup, compared to 96.58 s and 30.64 s previously. Workloads overlapped, so these are observations only. Inner gas excludes final ABI output, transaction overhead and client work.

The [deployment estimate](results/footprint.json) uses the actual byte count, zero-byte count, number of contracts and batch count for both layouts. [footprint.py](footprint.py) reproduces the exact v32 batch digest, subtracts code deposit, input data, transaction base and CREATE costs from the measured local v32 page receipts, and scales the remaining overhead by page bytes. Only the data batches are included. Public deployment still requires address adaptation, a factory, executable contracts and a new rehearsal. The 1 ETH target has not been reached.

## Representation

* [Survey](results/survey.json) compared 20 fixed-width correction options with v37's 2,016-entry palettes and eight-byte alignment. The 8-bit gap and 6-bit selector pair used the least space in that survey. The final format fits new palettes and aligns to 14-byte groups.
* [Fit](fit38.py) includes 32 additional frequent values per matrix. A 64-entry signed adjustment table covers 12,272,152 exceptions. Another 339,171 use exact literals. The previously unused portion of the original adjustment buffer holds the extra coefficients. [codec38.c](codec38.c) emits eight consecutive 14-bit adjustments in 14 bytes. Zero selectors encode long-gap extensions and padding.
* [kernel38.py](kernel38.py) pins the old executable, binds the new matrix directory hash and checks record alignment. It saves the first 1,024 bytes of memory in an unused region, loads the extra coefficients there, then restores the original memory before the correction loop. No allocator or external call runs during that interval. The 11-bit lookup still costs 2,177 or 8,200 gas per eight inputs. An eight-record correction costs 964 gas versus 1,088 for two v37 groups of four.
* [Separate NumPy decoder](audit38.py) checks the packed payload against the original BF16 checkpoint and the exact fixed-point representation. [All 979,501,056 projection weights](results/audit.json) across 197 matrices matched. Embeddings, position tables, normalization data and remaining programs are reused. [15 stock comparisons](results/compare.json) cover three widths, including paired, fallback and extreme inputs. Negative tests changed a palette value and truncated a record, then restored each page and checked the original result.
* The [optional local revm accelerator](src/lib.rs) reproduced the two stock inner gas measurements exactly. It replaces the projection loop with native code and charges modeled gas. [Two chat turns](results/dialogue.json) matched the CPU token digests across 35 generated IDs and v37 at all six state, continuation and score boundaries. [Three more continuations](results/continuations.json) matched the earlier addition, Python and number sequence tests. These finite checks cannot establish quality on all prompts.

## Reproduction

Run the saved-result verifier with standard Python from this directory. To regenerate results, use the pinned model cache and compiled contracts from [v37](../v37/), including v29 histograms, v30 data, the v36 controller and a local Foundry Anvil. The v38 fixture uses synthetic addresses on a private chain with a 900 billion gas read ceiling. It does not demonstrate public RPC feasibility. The builder retains large temporary files only in K2CACHE. Commands below target macOS.

~~~sh
python3 -B verify.py
mkdir -p "$K2CACHE/v38" results
clang++ -O3 -std=c++17 -dynamiclib ../v30/cover.cpp -o "$K2CACHE/v38/cover.so"
clang -O3 -dynamiclib codec38.c -o "$K2CACHE/v38/codec.so"
python3 -Bu survey.py
python3 -Bu fit38.py
python3 -Bu build38.py
python3 -Bu audit38.py
python3 -B kernel38.py
python3 -Bu footprint.py
python3 -Bu compare.py
python3 -Bu stock38.py
export CARGO_TARGET_DIR="$K2CACHE/target38"
cargo build --release --locked
python3 -Bu accelerated38.py
python3 -Bu continuations.py
python3 -B verify.py
~~~
