# K2 v28 • How much behavior fits in an Ethereum contract?

**Keep the original K2 model.** A specialized student handled bounded addition and subtraction, and packing reduced its language inference gas by 70.1%. Even the strongest full-vocabulary experiment reproduced just 20 of 119 short K2 language continuations. No candidate met the combined storage and behavior goals. The [v25](../v25/) and [v26](../v26/) results still describe the exact EVM paths.

All runs used local hardware. The small student ran on a fresh private Anvil chain. The four larger alternatives ran on CPU only. No public chain, production service, wallet or paid GPU was used. Every ETH figure below uses **0.05 gwei** as a fixed scenario. None is a live quote.

## What the 119,814-byte student learned

[Teacher generation](teacher.py) used the pinned [IFM/K2-Horizon-0.9B checkpoint](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f) with 1,078,285,824 parameters. The first 16 greedy continuations matched the archived v27 CPU control. The 2,255 training prompts comprise 928 language and pattern examples plus 1,327 arithmetic examples. Each supplies up to four teacher tokens and the top eight scores per position. The [student](fit.py) sees 12 tokens, learns 16-dimensional embeddings and uses a 96-unit ReLU layer. A shared projection of the summed embeddings is folded into the position-specific weights. Its limited output layer has 761 token IDs. Unknown input IDs map to zero.

The [pilot](results/pilot.json) learned from K2. A corrected run supplied verified space and number tokens on arithmetic training examples and omitted following teacher tokens when that prefix changed. A linear readout and two learned score corrections provide [controls](results/assessment.json). The final [frequency-based readout](spectral.py) encodes numbers 0 through 63 as 32 pairs of sine and cosine coordinates. For each operator, it fits 32 small maps from products of the two input coordinates to the target coordinates. At prediction time it scores the 64 number embeddings. The learned coefficients occupy 512 bytes. This is a strong mathematical prior and a hand-specified routing rule. It does not establish general arithmetic reasoning.

| Numeric prefix, out of 64 | First operand below 32 | First operand 32–47 | First operand 48–61 |
| --- | ---: | ---: | ---: |
| K2 teacher | 55 | 48 | 52 |
| Teacher-only pilot with learned scores | 59 | — | — |
| Corrected student with learned scores | 64 | 38 | — |
| Corrected student with shared frequency maps | 64 | 64 | 64 |

The [192 examples](results/spectral.json) cover 96 operand pairs, both operators and neither order in training. The score checks the first two tokens against a space and the correct value. Tokens three and four come from the language layer and may be wrong. The first two splits informed design choices. The third checks a different interval. A separate legacy question, 2 + 3, brings the arithmetic route count to 193.

The [exhaustive replay](results/exhaustive.json) tests the exact six-token grammar with one token per unsigned operand. Of 8,192 triples, **4,160 produced the right numeric prefix**, including 1,327 training prompts. All 4,032 cases with negative or oversized answers bypassed the specialist on the first token. The neural fallback can still emit incorrect text. The gate uses inequalities to avoid modular wraparound. No test here licenses use as a general calculator. Ordinary integer operations would be simpler for a calculator.

## Local EVM results

[Replay](replay.py) deploys five STOP-prefixed data pages and one evaluator through normal local creation transactions. It checks the code bytes, rejects an incorrect digest, then sends only token IDs and a count to predict. One eth_call generates four tokens, with the model loaded and hashed inside each call. Tokenization and text display are external. The test uses a 50 million gas call ceiling. The local development chain has a higher block gas ceiling. Neither evaluator uses a custom interpreter or state overrides.

| Four-token median | [Scalar](results/evm.json) | [Packed](results/packed.json) |
| --- | ---: | ---: |
| Language, 71 cases | 19,323,386 gas | 5,783,701 gas |
| Language, local RPC | 13.55 ms | 4.42 ms |
| Arithmetic prefix plus language, 193 cases | 10,047,125 gas | 3,275,475 gas |
| Arithmetic prefix plus language, local RPC | 7.09 ms | 2.52 ms |
| Total deployment gas from six receipts | 27,173,828 | 27,342,971 |
| Illustrative deployment ETH | 0.00135869 | 0.00136715 |

Execution gas is measured inside predict and excludes transaction overhead. RPC latency includes the local round trip. The [packed evaluator](src/Packed.sol) and [scalar evaluator](src/Student.sol) each matched the integer CPU student's output on all 264 cases. This comparison checks implementation fidelity. The teacher comparison below is the separate quality test.

For the two language projections, each 32-byte weight word is separated into four groups of eight unsigned coefficients. Reversing the activation lanes puts the dot product in the top 32 bits of each EVM multiplication. The exporter checks a worst-case overlap of 1,084,147,800, below the 32-bit carry threshold. For weights shifted by 128 and activations shifted by d, the code subtracts d times the shifted weight sum and 128 times the original activation sum. The trusted export and its bounds are required. This proof applies to the student's int8 projections. K2's full-precision projections need a separate analysis.

## Does the full vocabulary fix language?

On the first 71 non-arithmetic prompts, 29 inputs contained an unknown token and 28 teacher continuations used at least one token the small language head could never emit. [Four alternatives](transfer.py) project K2's entire input and output vocabulary onto separate principal axes. A learned regularized linear map connects context to output. The interaction variant adds elementwise products between each position and the rest of its context. These experiments use the same 928 language training examples and no arithmetic specialist. They do not contain the original 28 transformer layers.

| CPU student | Weight bytes | Estimated data ETH | First token /119 | Four tokens /71 | Four tokens /48 new | Total /119 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compact, including arithmetic | 119,814 | see deployment above | 45 | 15 | 3 | 18 |
| [256 axes](results/transfer.json) | 33,685,504 | 0.367 | 44 | 11 | 3 | 14 |
| [256 with interaction](results/transfer256_cross.json) | 34,471,936 | 0.375 | 32 | 7 | 3 | 10 |
| [512 axes](results/transfer512.json) | 68,943,872 | 0.751 | 51 | 15 | 5 | 20 |
| [512 with interaction](results/transfer512_cross.json) | 72,089,600 | 0.784 | 47 | 15 | 4 | 19 |

The [48 new prompts](transfer_test.py) include 24 related to training and 24 more varied cases. All five students scored zero complete matches on those last 24. Agreement measures imitation, not factual accuracy. K2 itself makes mistakes, and distinct continuations can be reasonable. The two extra matches on 119 examples are weak evidence. The 48 new cases were scored on CPU only. The larger students' [estimates](results/footprint.json) cover code pages only, excluding an evaluator, indexing and setup. The [estimator](footprint28.py) reproduces all five actual student page gas receipts.

## Reproduce

Run the standard-library checks from this directory with Python assertions enabled. They check the published records for consistency. They cannot attest that the experiments were executed.

~~~sh
python3 -B verify.py
~~~

For a fresh replay, use a separate checkout and the [v15 checkpoint setup](../v15/REPLAY.md) through creation of restored.safetensors. Keep K2CACHE absolute and use a new cache directory for each independent run. The local environment used Apple Silicon, Python 3.9, NumPy 2.0.2, CPU PyTorch 2.7.1, tokenizers 0.21.4, Foundry 1.8.5 and Solidity 0.8.30. Generated tables and trained weights stay in the cache. Replaying regenerates local results and Layout.sol. Numerical libraries, CPU, scheduling and PCA choices can affect training, hashes and timings.

~~~sh
python -Bu teacher.py
python -Bu fit.py --pilot
python -Bu assess.py --pilot
python -Bu blind.py
python -Bu fit.py
python -Bu assess.py
python -Bu extra.py
python -Bu spectral.py
python -Bu export28.py
forge build
python -Bu replay.py
python -Bu exhaustive.py
python -Bu transfer_test.py
python -Bu transfer.py
python -Bu footprint28.py
python3 -B verify.py
~~~

The first 200 replay inputs are in assessment.json, in order. The final 64 are in the extra field of spectral.json. The full-vocabulary result files share the row order in transfer.json. The local harness depends on sibling v15, v22 and v27 sources. Model payloads and checkpoints are excluded from this repository.
