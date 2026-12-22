# K2 v26 • Factoring the weights

We tested two exact representations on the pinned IFM/K2-Horizon-0.9B checkpoint. Binary factorization took too much space. Splitting a coefficient into a signed integer and a power of two yielded a useful middle ground between the two v25 implementations.

**Decision.** Keep the v25 hybrid for latency. Use v26 for experiments where saving another 116.46 MB matters. The 1 ETH deployment goal remains open. This work used local fixtures, with no public transactions, training, external inference server or changes to CASP3R.

## Matched one-token experiment

Each run used stock Anvil, the beginning-of-text ID and Hello, with one output token. The models selected the same comma and returned matching digests of all layer states with KV and the complete score vector. Times are individual observations after setup. Other local jobs overlapped some runs. The simulated gas counts provide a more reproducible comparison.

| Layout | Code and data pages | Creation estimate at 0.05 gwei | Simulated inner gas | Wall time |
| --- | ---: | ---: | ---: | ---: |
| [v25 hybrid](../v25/results/hybrid.json) | 1,549,903,968 bytes | 16.925 ETH | 62,294,439,593 | 69.16 s |
| [v26 paired scales](results/full.json) | 1,433,442,262 bytes | 15.654 ETH | 148,068,778,277 | 122.30 s |
| [v25 full](../v25/results/trial.json) | 1,422,162,164 bytes | 15.531 ETH | 723,941,267,016 | 518.24 s |

Against v25 full, v26 used 0.79% more space and 79.55% less simulated gas. Against v25 hybrid, it saved 7.51% of the space and cost 2.38 times the simulated gas. It remains above five seconds per first prediction on stock Anvil.

The [stock test](replay26.py) installs 58,469 pages with private Anvil state overrides on chain 31337. The model loads all parameters from that state and runs all 28 layers inside one eth_call. The standalone caller supplies only token IDs and a count, using 164 bytes of calldata. Text tokenization and final rendering stay outside the call. The 32-position window is inherited from v25. A public RPC with this capacity has not been demonstrated.

The creation estimate of 313,080,601,426 gas applies the [v22 formula](../v22/footprint.py) to each page and adds actual local receipts for four controller contracts. Nine sampled page creation receipts matched the formula. Ordinary creation produces different addresses, so a deployable address scheme and its costs remain unresolved. The fee scenario uses a constant illustrative price. To reach 1 ETH at that price, this layout needs a further 93.61% cut in creation gas. The simulations used no ETH.

## Experiment 1 • Binary matrix factors

[planes.c](planes.c) decomposes each 64 × 64 tile into 16 Boolean matrices, then builds a row basis and verifies every row by XOR reconstruction. For each rank r, a dense basis and selector matrix cost 128r bits. We take the cheaper of that cost and 4,096 raw bits. This favors factorization by excluding format tags, indexes, normalization vectors and the program.

Across all 263,232 tiles, the [rank histograms](results/planes.json) imply 1,647,515,472 bytes before those costs. The top exponent bit is constant throughout, while the sign and many low bits usually need nearly the whole raw plane. This result applies to this specific two-factor layout. It gives no general lower bound on lossless model size.

## Experiment 2 • Dyadic matrix products

For these 979,501,056 BF16 projection coefficients, the Q45 integer equals the signed significand multiplied by two raised to the stored exponent minus 89. The [packer](pack.c) stores the sign and seven fraction bits in one byte per weight. The omitted leading one is implicit. The [scale table](scale.py) learns frequencies of adjacent pairs of exponents across the 197 matrices. For each candidate number of frequent pairs we build a Huffman tree, charge the remaining pairs for a literal escape, and require all prefixes to fit in a 12-bit lookup. The winning table has 108 frequent pairs and one escape. There were 1,846,181 literal pairs. Each literal stores both scale offsets in full.

Each group contains a length, signed significand codes in strips of eight columns, and a separate scale stream. The encoder independently decodes every group and checks every recovered BF16 word against the pinned source before accepting it. The [layout](results/layout.json) totals 1,302,269,743 bytes for projections, or 10.636 bits per coefficient including group headers and padding. It also records the stream digest. We reuse the [v25 embedding reader](../v25/src/Reader.sol), its verified compressed embedding data, the normalization data, and the [v25 controller](../v25/src/Hybrid.sol). Together the projection weights, 98,697,216 embedding weights and 87,552 normalization values account for all 1,078,285,824 parameters.

[Dense.sol](src/Dense.sol) checks its directory and scale table and verifies a rolling digest over each matrix. It applies shifts and multiplies directly to the signed input lanes without materializing the BF16 matrix. We tested nine projection cases across three widths, five embedding lookups and rejection of three altered inputs. The controller and Dense use the same paired arithmetic and exact fallback as v23.

## Separate custom interpreter

The optional [Rust path](src/lib.rs) accelerates the inner loop for the pinned Dense runtime in the private revm fixture. It charges the opcode costs, including a variable contribution for literal pairs. Twelve comparisons with unmodified revm covered all widths, single and paired inputs, fallback and insufficient gas. Return bytes, status and gas agreed. The one-token replay also matched stock Anvil on internal gas and digests.

The [eight-token call](results/accelerated.json) returned “ Tokyo, located in the Kanto region” in 38.56 seconds. The first prediction finished internally at 12.85 seconds. The next seven averaged 3.67 seconds each. The caller receives the entire result together. All eight tokens, state and score digests agreed with the [v23 trace](../v23/results/solo.json). The call needed 1,432,166,216,578 simulated inner gas. The initial 900 billion gas ceiling was insufficient. We used a 2 trillion gas limit only for this private long run. Stock Anvil and the other examples retained a 900 billion limit.

Two additional [custom predictions](results/comparison.json) matched the first two tokens of the CPU references on [Italy](results/geography_cpu.json) and [addition](results/arithmetic_cpu.json). These are regression tests. They cannot establish reasoning quality on arbitrary questions or long contexts.

## Reproduction

Use Python with assertions enabled. Run `python3 -B verify.py` for a consistency check of the committed records. To reproduce the measurements, use a scratch checkout on a little-endian machine. Follow the [v15 environment guide](../v15/REPLAY.md) through the checkpoint, tokenizer and index. Use an absolute K2CACHE. The original run used Apple Silicon, Foundry 1.8.5 and solc 0.8.30. Keep several GB of RAM and disk free. No weights are committed.

~~~sh
# Run from v26 in a scratch checkout with the Python environment active.
mkdir -p saved
mv results/*.json saved/
(cd ../v17 && forge build)
(cd ../v25 && forge build && cc -O3 -shared -fPIC codec.c -o codec.so && python -Bu build.py)
cc -O3 -shared -fPIC planes.c -o factors.so
cc -O3 -shared -fPIC pack.c -o pack.so
python -Bu planes.py
python -Bu paired.py
python -B link.py
forge build
python -Bu replay26.py --name full

# Optional in-process interpreter, using a separate target directory.
export CARGO_TARGET_DIR="$PWD/target"
cargo build --release --locked
python -Bu accelerated26.py
NAME=geography PROMPT='<|begin_of_text|>The capital of Italy is' STEPS=2 python -B ../v15/reference.py
NAME=arithmetic PROMPT='<|begin_of_text|>2 + 3 =' STEPS=2 python -B ../v15/reference.py
python -Bu compare.py
python3 -B verify.py
~~~

The custom interpreter depends on the exact Dense runtime hash, opcode offsets, stack layout and gas costs. Recheck these before using a different compiler or program. It is a local performance experiment and must stay separate from public infrastructure.
