# K2 v27 • Can a learned generator replace the weights?

**Keep the existing model.** All three compact generators fit inside the illustrative data budget, but every one failed all 16 four-token continuation tests. Restoring the exact checkpoint took over 1.4 GB in every experiment. The best lossless result came from predicting a distribution for each weight and storing enough information to identify the actual value.

This is a local CPU experiment on [IFM/K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f), with 1,078,285,824 parameters. It did not change CASP3R, deploy contracts, rent GPUs or spend ETH. No new on-chain execution speed is claimed. The [v26 reference](../v26/) remains available for the previous EVM results.

## What the smaller files actually produced

| Representation | Generator bytes | Data cost in ETH | First token matched | All four matched | Bytes with exact recovery |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Rank 44](results/rank.json) | 88,739,472 | 0.9692 | 0/16 | 0/16 | 1,496,299,480 |
| [Shared patterns](results/vectors.json) | 88,798,236 | 0.9698 | 0/16 | 0/16 | 1,442,952,705 |
| [Rank 8 plus patterns](results/combined.json) | 87,938,076 | 0.9604 | 3/16 | 0/16 | 1,452,098,876 |

On “The capital of Italy is” the original continued with “ Rome, located in”. The shared-pattern model repeated “zh”. The combined model emitted four spaces. All three of its first-token matches were spaces. The [complete results](results/answers.json) include a mix of factual, code, arithmetic, Ethereum and everyday prompts. Each candidate generated its own next four tokens greedily, with no teacher forcing. First-token KL is the mean divergence from the original next-token distribution in nats. These are regression checks against one model, not scores for general intelligence.

[Training](train.py) uses the frozen checkpoint only. The rank generator stores two BF16 factors per matrix from a randomized projected SVD with two subspace iterations. The vector generator learns nine dictionaries, one for each projection family plus input and output embeddings. Each dictionary has 512 length-16 centroids fitted by 12 signed nearest-centroid updates. A 10-bit latent index selects a centroid and sign. Sixteen indices share an 8-bit amplitude and a BF16 unit per matrix. The combined generator uses rank 8 and 128 centroids per dictionary, then assigns 8-bit signed codes to residual vectors using dictionaries trained on normalized weight blocks. All models retain all 57 normalization vectors. [Expansion](generate.py) reads the generator alone. The [CPU evaluation](evaluate.py) uses the inherited K2 forward pass, batched with right padding and causal attention. Its reference tokens were checked against prior geography, arithmetic and Japan records.

## Lossless alternative

[Correction coding](repair.py) conditions a byte-rANS stream on a predicted magnitude bucket and sign. It codes the original upper bits in that context and stores the four lower bits directly. This charges for uncertainty even when a weight was predicted poorly. A separate pass decodes every chunk, compares every recovered word and checks the entire safetensors digest. The three point generators above used 14-bit frequency tables. The best one reduced correction storage by 73,009,024 bytes against the [unconditional control](results/none_repair.json), which was less than its own 88,798,236-byte cost.

The smaller [distribution model](spread.py) learns a row and column log scale from empirical second moments. The corresponding multiplicative model for a weight's RMS is the row RMS times the column RMS divided by the matrix RMS. It uses one signed byte per row or column, 1,006,080 bytes total. A 32-way context selects the distribution used to read the exact BF16 value. The predictor by itself cannot answer prompts.

| Frequency model | Total archive bytes including model | Estimated ETH for data |
| --- | ---: | ---: |
| [14-bit, unconditional](results/none_repair.json) | 1,427,163,493 | 15.586 |
| [14-bit, learned scales](results/spread_repair.json) | 1,416,235,626 | 15.467 |
| [15-bit, unconditional](results/precise_control_repair.json) | 1,422,994,997 | 15.541 |
| [15-bit, learned scales](results/precise_repair.json) | **1,414,569,055** | **15.448** |

The [15-bit version](precise.py) allocates integer frequencies by largest marginal likelihood gain. The learned model saves 8,425,942 bytes (0.59%) against its matched control. The result is 4,565,557 bytes smaller than the [v25 archive](../v25/results/layout.json), which also provides 16-row random access. The v27 archive is sequential and uses 262,144-word chunks. It has no Solidity reader or on-chain generation benchmark.

[Standalone restoration](restore.py) takes just the 1,006,080-byte profile and the 1,413,562,975-byte correction stream as model inputs. The test used a separate input directory, the 15-bit native decoder, Python and NumPy. It [recreated the full 2,156,600,968-byte checkpoint](results/restore.json) in 10.22 seconds on the test Mac. The recovered SHA-256 was `6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365`. All [64 output tokens](results/recovered.json) matched the original. Restoration time is separate from inference time.

## Cost assumptions

[Page estimates](common.py) use separate 24,575-byte payloads with STOP prefixes, init code, transaction input and creation costs under the [v22 formula](../v22/footprint.py). The assumed constant fee is 0.05 gwei. The compact numbers cover the generator files alone. The lossless numbers cover both data files. Neither includes the program, address directory or verification machinery needed to run a deployed model. There were no deployment receipts in v27. The best archive needs another 93.53% reduction in estimated data creation gas to fit 1 ETH at that price. These tests rule out the measured configurations only.

## Reproduction

Use `python3 -B verify.py` for a standard-library consistency check of the committed records. For full reproduction, start from the [v15 setup](../v15/REPLAY.md) through the pinned BF16 file and tokenizer. Use a scratch checkout, assertions enabled, an absolute K2CACHE, a little-endian CPU, a C compiler and at least 24 GB of free scratch space. The original machine ran Apple Silicon with CPU PyTorch 2.7.1. Linear algebra and rounding may vary across builds. The compact model and its correction stream must come from the same fit. The decoder checks the predictor digest.

~~~sh
# From v27 in a scratch copy
cc -O3 -shared -fPIC repair.c -o narrow.so
cc -O3 -shared -fPIC -DPREC=15 repair.c -o wide.so
for mode in vectors rank combined
do
    python -Bu train.py "$mode"
    python -Bu generate.py "$mode"
done
python -Bu evaluate.py
python -Bu spread.py
python -Bu repair.py none vectors rank combined spread
python -Bu precise.py --control
python -Bu precise.py
d="$K2CACHE/v27"
mkdir "$d/standalone"
ln "$d/spread.bin" "$d/standalone/spread.bin"
ln "$d/precise.repair" "$d/standalone/precise.repair"
env -u K2CACHE python -Bu restore.py "$d/standalone" "$d/recovered.safetensors"
python -Bu recovered.py
python3 -B verify.py
~~~

The scripts are for the trusted, pinned local checkpoint and generated files. Model weights and generated payloads are excluded from GitHub.
