# K2 v25 • Exact prediction and random access

We tested whether one short rule could regenerate K2 weights cheaply. The best storage result in this experiment comes from **encoding the corrections efficiently**. The fitted rule itself saved only 4,231,656 bytes (0.297%) over the equivalent single-table archive. A separate hybrid run kept v23's fast projection lookup and compressed just the input embeddings.

This is a private model experiment with [IFM/K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f). The checkpoint has 1,078,285,824 parameters. The original BF16 file rebuilt byte for byte. No weights were retrained, pruned or requantized. CASP3R production was unchanged.

## Storage and execution

The ETH column assumes a constant **0.05 gwei per gas** for the whole deployment. Page bytes include data, directories and STOP prefixes. Estimated deployment gas includes the creation of the controller contracts as well as the data pages. The last two columns use one read on stock Anvil 1.8.5 with the same two input IDs and one output token.

| Layout | Page bytes | Creation gas estimate | ETH scenario | First prediction | Simulated inner gas |
| --- | ---: | ---: | ---: | ---: | ---: |
| [v23 baseline](results/stock23.json) | 1,617,651,668 | 353,358,828,962 | 17.668 | 63.66 s | 62,266,726,003 |
| [v25 hybrid](results/hybrid.json) | 1,549,903,968 | 338,496,254,899 | 16.925 | 69.16 s | 62,294,439,593 |
| [v25 full](results/trial.json) | 1,422,162,164 | 310,612,397,617 | 15.531 | 518.24 s | 723,941,267,016 |

Reconstructing the entire stream inside the EVM used 11.63 times the simulated gas of v23 for the same prediction. The hybrid saves 4.19% of page storage. The full stream saves 12.08%. At the assumed price, 1 ETH buys 20 billion gas, about 91.6 MB at this fixture's average creation cost. The full layout would need another **93.56%** reduction in deployment gas. Its break-even price for 1 ETH is about 0.00322 gwei with these assumptions.

All pages were installed with an Anvil state override on private chain 31337. The cost calculation applies the [v22 creation formula](../v22/footprint.py) to each page and uses measured local deployment receipts for executable contracts. Seventeen sample creation receipts matched the page formula. Normal creation would assign different addresses. A mainnet release also needs a deployable addressing scheme and its costs. No public transaction was sent. No funds were spent.

The simulation used a 900 billion gas limit. The standard-library client sends token IDs and a count in 164 bytes of calldata. After setup the model reads its own weights from contract code. No client-supplied weights or proofs enter the call. The input tokenizer and final text rendering stay outside the EVM. Single-call execution with this ceiling has only been demonstrated locally. The harness limits the full stream test to at most two prompt IDs and one output. The underlying model controller has a 32-position window.

## What prediction buys

[Survey](results/survey.json) covers 198 matrices. Row and column offsets predict unsigned BF16 magnitude codes. We retain the sign separately and store the exact modular difference. Only 1,034,183 of 1,078,198,272 matrix values matched outright, including the sign. Measured marginal entropy fell from 10.5096 to 10.4970 bits per value. Adjacent and previous-layer XOR both increased it on their matched samples. These measurements describe these predictors only.

[Build](build.py) tries both raw codes and predictions for every matrix, charging two bytes for every retained row and column coefficient. Prediction wins on 162 matrices. Each 16-row group starts an independent byte-rANS stream. The low four magnitude bits and sign are stored directly in the coder. Two shared tables of 16,384 entries handle the high bits. Table entries carry the symbol, frequency and position within the frequency interval. [Generator.sol](src/Generator.sol) authenticates code pages against its immutable root, restores groups, and applies the v23 fixed-point scale for dot products.

| Archive component | Bytes |
| --- | ---: |
| Compressed groups | 1,417,068,540 |
| Fitted coefficients | 1,579,008 |
| Tables, descriptors and offsets | 282,640 |
| Original header and 57 normalization vectors | 204,424 |
| **Total** | **1,419,134,612** |

The no-prediction comparison uses the measured raw group lengths, one table and the same descriptors, offsets and appendix. It totals 1,423,366,268 bytes. The [v21 sequential archive](../v21/results/archive.json) is 238,213 bytes smaller than the new archive. The new stream allows the contract to read a small group independently. On-chain inference also needs page authentication, an execution plan, positional data and normalization access.

[Sign experiment](results/signs.json) fits a binary outer product to each matrix using four alternating majority updates. With bit packing and zlib level 1, the signs alone used 134,769,046 bytes. Corrections plus predictors used 134,559,920 bytes. Even those signs exceed the entire deployment budget in this representation. A different model or codec could behave differently.

## What we verified

The native decoder checked every matrix element and reconstructed the SHA-256 of the original 2,156,600,968-byte checkpoint including its header and vectors. Solidity returned the expected bytes on 205 group probes spanning every matrix. Checks also covered all 197 projection types against integer arithmetic, four embedding lookups, three damaged pages at different directory levels, and two out-of-range queries. The latter five calls reverted.

The short test uses the beginning-of-text ID and Hello. The [FP32 CPU reference](results/hello_cpu.json) selected a comma. The full and hybrid Solidity runs matched v23 on the selected token and both internal digests. The state digest covers both positions across 28 layers and the cached keys and values. The score digest covers the whole output vector. This is a regression check. It cannot establish general reasoning quality.

The [accelerated hybrid](results/accelerated.json) uses the existing v23 custom revm kernel only for the unchanged projection loop. The new reader runs as bytecode at a separate fixture address. One short prediction took 4.07 seconds. The [eight-token v23 control](../v23/results/solo.json) and hybrid both produced “ Tokyo, located in the Kanto region” with matching state and score digests. The hybrid took 28.81 seconds including prompt processing, or 3.60 seconds per output averaged over the call. All tokens arrive together. It consumed 591,637,746,113 simulated gas, up 0.030% from the control. This is a custom in-process interpreter test. There is no demonstrated five-second standard RPC path here. Timings exclude setup, use single samples and overlap other local workloads. Gas is more reproducible than wall time.

## Reproduce

Run `python3 -B verify.py` to check consistency of the published records. It requires only the standard library. For an independent replay use a scratch checkout and follow the [v15 setup](../v15/REPLAY.md) through checkpoint, tokenizer and index generation. Keep the absolute K2CACHE path. Use an assertion-enabled Python environment and a little-endian machine. The original environment was Apple Silicon, Foundry 1.8.5 and solc 0.8.30. Allow several GB for weights, streams, toolchains and private node memory. Use loopback only.

~~~sh
# Run inside v25 in the scratch checkout. Preserve the supplied records.
mkdir -p saved
mv results/{trial,hello_cpu,stock23,control23,hybrid,accelerated}.json saved/
(cd ../v17 && forge build)
(cd ../v23 && forge build && cc -O3 -shared -fPIC codec.c -o codec.so && python -Bu layout23.py)
python -B link_model.py
python -B link_hybrid.py
forge build
cc -O3 -shared -fPIC codec.c -o codec.so
python -Bu survey.py
python -Bu signs.py
python -Bu build.py
NAME=hello PROMPT='<|begin_of_text|>Hello' STEPS=1 python -B ../v15/reference.py
(cd ../v23 && python -Bu replay23.py --name comparison25 --prompt Hello)
mv ../v23/results/comparison25.json results/stock23.json
python -Bu trial.py --name trial --prompt Hello

# Reproduce the accelerated control and hybrid runs.
export CARGO_TARGET_DIR="$PWD/target23"
(cd ../v23 && cargo build --release --locked)
python -Bu control23.py
python -Bu hybrid.py
python -Bu accelerated.py
python3 -B audit.py
python3 -B verify.py
~~~

After the build, `python3 -B audit.py` checks the full and embedding-only stream commitments, page sizes and payload creation estimates against the records. It needs the local stream and the standard library only.

The optional custom backend depends on the pinned v23 Dense runtime. To run just the stock hybrid without Rust, retain the published control23.json for comparison. The generated model files can be recreated from the sibling v23 sources with the two linking scripts. No model files are distributed here.
