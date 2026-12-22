# K2 v31 • 3D weight compression, simulated qubits and trees

**The best complete archive is 1,412,508,746 bytes.** It preserves the entire [IFM K2-Horizon-0.9B checkpoint](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f), including all 1,078,285,824 parameters, in 10.4797 bits per parameter including metadata. The [restoration](results/pruned_restore.json) reproduced the original SHA-256 over 2,156,600,968 bytes. The [CPU regression](results/recovered.json) matched 64 of 64 free-running tokens across the 16 earlier prompts. These tests measure fidelity to the reference. They cannot establish the correctness of the model's answers.

This experiment reduced the [previous v27 archive](../v27/results/precise_repair.json) by 2,060,309 bytes, or 0.146%. The 3D tree itself contributed just 6,566 bytes. The simulated qubit transforms increased the measured prefix length and were left out of the final encoder.

## Combined experiment

[simulate.py](simulate.py) samples 64 blocks without replacement within each of 49 groups. Every group contains four consecutive layers for one projection family. Each block uses four layers, eight rows and eight columns, giving 256 signed coefficients. We treated these as amplitudes indexed by eight simulated qubits on the Mac. Six bits select rows and columns and two select layers.

We used integer sums and differences for Hadamard gates, tracking the common normalization implicitly. Every transform was inverted and checked against the exact Q45 input. A Huffman tree was fitted to the pooled symbols separately for each gate mask. The [record](results/simulation.json) reports the prefix payload only, optimistically charging zero bytes for each transform's dictionary.

| Gates on address bits | Bits per weight | Distinct coefficients |
| --- | ---: | ---: |
| None | 10.560 | 3,750 |
| Layers | 14.128 | 82,395 |
| Rows | 15.481 | 138,139 |
| Columns | 15.484 | 137,961 |
| All three axes | 19.525 | 738,456 |

All seven nonempty choices increased the measured length on the same 802,816 values. The transforms created many distinct sums and differences. All 3,136 normalized blocks had numerical rank 16 across the tested 4-bit versus 4-bit split at threshold 1e-10. The rank test used floating point for diagnosis only. It does not exclude structure in other bases, partitions or larger blocks. No quantum hardware or quantum speedup was involved.

## Full-checkpoint experiment

We then tested a different role for the tree. Instead of changing the values, it selects probability tables for encoding the original BF16 words. A four-layer by 32-row by 32-column region can split into eight equal children twice, down to a single layer by eight by eight. The tree covers the 880,803,840 coefficients of the repeated layer projections. The embedding and output matrices use their row and column scales. Normalization vectors use a fixed context.

| Complete archive | Bytes | Change vs matched control |
| --- | ---: | ---: |
| [Same coder without a tree](results/plain_archive.json) | 1,412,515,312 | 0 |
| [Gaussian cost per node](results/tree_archive.json) | 1,412,516,219 | +907 |
| [Higher charge for scale changes](results/sparse_archive.json) | 1,412,526,273 | +10,961 |
| [Prune using measured frequency costs](results/pruned_archive.json) | **1,412,508,746** | **−6,566** |

[prune.py](prune.py) scores local scale changes with the frequency table learned by the matched control, tests nearby shifts and selects subtrees from the leaves up. The final tree has 589 splits and occupies 1,806 bytes after compression. It changes the coding context for 618,048 values. All weights retain their original bits. The archive includes its own tables, scales and tree. The decoder needs none of the fitting inputs.

[archive.py](archive.py) and [coder.c](coder.c) use 64 conditional distributions with 16-bit frequency precision. The sign and four low bits are stored directly. Byte rANS encodes the other 11 magnitude bits. Metadata uses zlib. The new coder, finer scales and compressed metadata together account for 2,053,743 bytes of savings versus v27 before the tree. Every measured archive was decoded in a separate process and checked by hashing the entire reconstructed checkpoint.

## Deployment boundary

The [data-only estimate](results/cost.json) is 57,478 code pages and 308,519,064,301 creation gas. At a fixed 0.05 gwei that would be 15.426 ETH before any decoder or address directory. The tree does not reduce the page count compared with the matched control. The [v27 estimator](../v27/common.py) assumes 24,575-byte payloads, a STOP byte, and individual page creation. This is a hypothetical price scenario.

The archive is sequential and has a CPU decoder. [v30](../v30/) remains the tested smaller version of the fast EVM layout. Its inference timings cannot be transferred to v31. No public RPC, Ethereum transaction, remote GPU or production service was used.

## Reproduce

Run the stored-record checks from this directory using Python 3 with assertions enabled.

~~~sh
python3 -B verify.py
~~~

For regeneration, use a separate checkout and the [v27 environment](../v27/) with an absolute K2CACHE, restored.safetensors, tokenizer.json and the original v27/spread.bin. The commands below use little-endian macOS, Clang, NumPy, PyTorch and tokenizers. The scripts only process trusted local project fixtures. They write archives under K2CACHE/v31 and replace reports under results.

~~~sh
mkdir -p "$K2CACHE/v31" results
clang -O3 -dynamiclib coder.c -o "$K2CACHE/v31/coder.so"
python -Bu simulate.py
python -Bu octree.py tree
python -Bu octree.py sparse
for mode in plain tree sparse
do
    python -Bu archive.py encode "$mode"
    python -Bu archive.py verify "$mode"
done
python -Bu prune.py
python -Bu archive.py encode pruned
python -Bu archive.py verify pruned
python -Bu cost.py
python -Bu recovered.py pruned
python3 -B verify.py
~~~

The CPU replay writes a temporary checkpoint from the winning archive and opens that file for the evaluation. It removes the temporary file after the test. The published repository includes code and measurements. Model data stays outside GitHub.
