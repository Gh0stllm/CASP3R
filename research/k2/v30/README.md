# K2 v30 • Exact corrections in two bytes

The v30 projection contract reduced the v29 executable layout by **13,164,557 bytes and 553 pages**. It also reduced simulated inference gas by 1.44–1.45% across three replay tests. All 197 projection matrices and every tested output matched the earlier representation.

The model is still [IFM K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f) with 1,078,285,824 parameters. These are local research results. CASP3R production, Ethereum mainnet and user funds were untouched.

## What changed

[v29](../v29/) uses an 11-bit index for a common coefficient and a three-byte correction for rare values. Here, each matrix gets an additional table of 127 signed shifts plus zero. The encoder searches combinations of a common coefficient and a shift that exactly equal the required coefficient. It chooses offsets greedily using the count of still-uncovered weights.

The [fit](results/fit.json) covers 13,567,329 of 13,676,800 rare values with a short adjustment. The remaining 109,471 use exact literals. Each group has two big-endian 16-bit byte lengths before the interleaved 11-bit base stream. Each short correction has a 9-bit row-major gap and a 7-bit shift index. Zero shifts allow longer gaps and padding to groups of four. Each literal has a 16-bit absolute position and a 16-bit byte offset into the global coefficient table.

[Span.sol](src/Span.sol) accumulates the base projection and then adds each input multiplied by its correction. Four gaps fit in four 16-bit lanes. Their sum is at most 2,044. A single bounds check suffices for all four increasing or equal positions. The [five schedules](results/schedule.json) matched the output hashes of v29 on three widths. The selected schedule used 515,481,239 gas in that test versus 523,962,086 for v29. The first v30 attempt used 526,886,556.

[Independent NumPy reconstruction](audit30.py) parses every group without the C codec. It compares all 979,501,056 restored projection weights byte for byte to the checkpoint, checks the exact Q45 conversion and verifies the rolling digests and directories. The [projection digest](results/audit.json) matches v29. The embedding stream and other data pages come from the same v25 implementation.

## Full inference

| Measurement | [v29 Twin](../v29/results/twin.json) | [v30 Span](results/span.json) |
| --- | ---: | ---: |
| Model data pages | 62,167 | 61,614 |
| Bytes including STOP prefixes | 1,519,933,745 | 1,506,769,188 |
| Estimated creation gas | 331,946,401,761 | 329,097,582,302 |
| At a fixed 0.05 gwei | 16.597 ETH | 16.455 ETH |
| Hello, one token, inner gas | 45,784,522,662 | 45,125,897,572 |
| Japan, two tokens, inner gas | 172,021,599,214 | 169,525,488,291 |
| Addition, two tokens, inner gas | 172,029,469,957 | 169,533,359,034 |

Each standard replay used one eth_call for the requested tokens. The caller supplied token IDs and a count. All model data was resident in the private Anvil state. The controller ran all 28 layers and scored the full vocabulary. Token IDs, the state digest including KV data, and the score digest matched the v29 fixed-point implementation. The [two additional tests](results/current.json) matched v29 and the saved float32 tokens for a Python continuation and a number sequence. These checks cover particular prompts and do not establish equivalence to floating point for every possible input.

## Time on the Mac

| Back-to-back trial | v29 | v30 |
| --- | ---: | ---: |
| [Standard Anvil](results/paired.json), Hello, one token | 40.94 s | 44.48 s |
| [Private interpreter](results/paired_fast.json), Japan, first of eight tokens | 8.34 s | 8.80 s |
| Private interpreter, mean of seven later tokens | 1.86 s | 2.02 s |

The smaller layout reduced gas but took longer on both comparisons. The standard test replaced the model pages on one node between calls. The private interpreter test ran each version in its own process using the same prompt. Each comparison ran v29 first. These are single observations on one machine, with setup excluded. Earlier runs had different wall times and some involved concurrent work. For example, the initial [v30 interpreter trial](results/accelerated.json) averaged 2.37 seconds for later tokens. Use v29 when prioritizing the measured latency.

The optional accelerator replaces a specific loop in a pinned private runtime. The eight-token call evaluated 9,597,616,128 coefficients and used 423,508,918,935 simulated inner gas versus 429,959,049,748 for v29. The [wide control](results/wide.json) and checked implementation agree on outputs and gas. The later-token target of five seconds was met in this private interpreter. The standard EVM test remains above target.

The stock node runs on chain ID 31337 with a custom cap of 900 billion gas per call. Data pages are installed with anvil_setCode at synthetic addresses. The estimate uses the [page creation formula](../v22/footprint.py) checked against 17 local sample receipts, plus actual private creation receipts for the four executable contracts. Ordinary deployment would require addressing changes and additional cost analysis. At the assumed price, the target of 1 ETH needs another 93.92% reduction. [v26](../v26/) remains a smaller executable alternative with much higher inference gas. No public RPC performance or current fee quote is implied.

## Reproduction

Run the consistency checks without a node or checkpoint using Python 3 with assertions enabled.

~~~sh
python3 -B verify.py
~~~

For full regeneration, first prepare the [v29 fixtures](../v29/) including the survey, table, projection, Foundry artifacts and earlier v25 dependencies. Use the same absolute K2CACHE and Python environment. Use a separate checkout because the scripts regenerate reports. The commands below use macOS, Clang, Foundry 1.8.5, Solidity 0.8.30 and a private Anvil instance launched by each test.

~~~sh
mkdir -p "$K2CACHE/v30" results
clang++ -O3 -std=c++17 -dynamiclib cover.cpp -o "$K2CACHE/v30/cover.so"
clang -O3 -dynamiclib codec.c -o "$K2CACHE/v30/codec.so"
python -Bu fit30.py
python -Bu build30.py
python -Bu audit30.py
python -B variants.py
forge build
python -B cost30.py
python -Bu schedule30.py
python -Bu replay30.py
python -Bu replay30.py --span
python -Bu compare_stock.py
~~~

The optional accelerator reuses the private v16 harness. It verifies the deployed runtime hash and stack and memory layout. The checked path uses 64-bit partial accumulation only where the maximum coefficient magnitude times the input L1 norm fits. The wide control skips that optimization. Twelve controls compare gas, status and bytes with the unmodified interpreter across single, paired, fallback and gas-limited calls. The full comparison also needs the ordinary v29 build in K2CACHE/target29.

~~~sh
export CARGO_TARGET_DIR="$K2CACHE/target30"
cargo build --release --locked --features wide
python -Bu accelerated30.py --wide
cargo build --release --locked
python -Bu accelerated30.py
python -Bu compare30.py
python -Bu compare_fast.py
python3 -B verify.py
~~~

Only source and measurements are published. The generated pages and checkpoint stay outside GitHub.
