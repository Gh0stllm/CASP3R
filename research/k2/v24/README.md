# K2 v24 • Can simulated qubits compress the checkpoint?

We tested three ways to represent K2 weights with simulated quantum states. None met the 1 ETH storage goal while preserving the checkpoint. **Keep v23 as the inference baseline.** This was an offline experiment on a CPU. No model, contract or live site was changed.

## Scope and budget

The input was the [v23 checkpoint](../v23/results/full.json). We divided all 198 two-dimensional tensors into 16,452 nonoverlapping 256 × 256 blocks, including embeddings and the output head. That covers 1,078,198,272 values. The remaining 87,552 normalization values were excluded. Each block defines a real 16-qubit state after dividing by its Euclidean norm. Exact recovery would also require retaining the norm.

The illustrative 1 ETH budget at 0.05 gwei buys 20 billion gas. Scaling by the [v23 average page cost](../v23/results/cost.json) gives about 91.56 MB. Actual gas depends on the encoding and the loader. We gave the weight representation the whole budget, ignoring overhead for the program, norms, normalization vectors and addresses.

## Experiments

1. **Matrix product state (MPS).** The first eight bits address rows and the other eight address columns. For each normalized block, [state.py](state.py) computes the singular values across that split in float64. A chain with a middle bond dimension D can represent a matrix of rank at most D. The sum of the first D squared singular values bounds the squared overlap obtainable with a normalized rank-D approximation. This is the best case for that split alone, before imposing other bonds or rounding factors.
2. **Reversible circuit layouts.** [circuits.py](circuits.py) chooses one fixed tile near the center of each matrix. It tests eight reversible permutations of the 16 address bits, including bit interleaving, XOR and Gray coding. All 1,584 sampled matrices still had full numerical rank. The [record](results/circuits.json) covers this sample only.
3. **Hadamard transform.** [hadamard.c](hadamard.c) simulates a Hadamard on each of the 16 qubits. Global scale factors are carried implicitly. Each BF16 input becomes an exact integer after scaling by 2^71. Signed 128-bit additions and subtractions implement the butterflies. Applying the transform twice gives 65,536 times the input numerator. [gates.py](gates.py) verifies every numeric value after inversion, plus uniform-state and single-basis-state controls. A full sweep left **all 1,078,198,272 coefficients nonzero**. The [counts](results/gates.json) show no final sparsity gain. This alone cannot rule out other ways of coding the transformed coefficients.

## What fits

For one independent dense open-boundary MPS per block with uniform cap D, use bond sizes r(i) = min(2^i, 2^(16−i), D). The core arrays require the sum of 2 × r(i) × r(i+1) real numbers over the 16 sites. At two bytes per real coefficient, cap 11 costs 80,812,224 bytes across all blocks. Cap 12 costs 93,973,824 bytes.

The [full scan](results/ranks.json) found **16,421 of 16,452** blocks at numerical rank 256. The minimum was 84, using a threshold of 256 times double machine epsilon times the largest singular value. Even at the most favorable continuous precision, cap 11 retains at most **19.97% of the squared weight norm** under best rank-11 projection, weighted by original block energy. Keeping 99% of each block's squared norm requires a mean middle rank of 191.8. These are representation metrics. They do not measure accuracy or intelligence. No truncated model was substituted or run.

This rules out these particular choices for lossless storage. It says little about other circuit families, shared factors, nonuniform ranks or models specifically trained to have compact structure. Any proposed generator must count its parameters and every correction needed to restore the original weights.

## Reproduce

Run from this directory with the v23 checkpoint at K2CACHE/restored.safetensors, NumPy, Python with assertions enabled and a C compiler supporting 128-bit integers. Numerical ranks can vary with the linear algebra backend. Replays replace the corresponding reports, so use a scratch copy.

~~~sh
python3 -B verify.py
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -Bu state.py
python -Bu circuits.py
cc -O3 -shared -fPIC hadamard.c -o hadamard.so
python -Bu gates.py
python -B verify.py
~~~

The verifier checks report consistency without the checkpoint. The experiments require the original weights. For background see [matrix product states and entanglement](https://arxiv.org/abs/0812.2903) and [quantum state preparation](https://arxiv.org/abs/1003.5760).
