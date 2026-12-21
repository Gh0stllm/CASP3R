# K2 v22 • One call from token IDs

The caller supplies token IDs and the number of predictions. An ordinary Solidity call to [Model.generate](src/Model.sol) handles the embedding lookup, all 28 layers, attention history, output scores, greedy selection and feedback. The [standalone client](client.py) has no model loader. No weights, proofs, attention tensors, positional coefficients or proposed tokens cross the RPC boundary during inference.

**Local prototype only.** A disposable Anvil node starts with a 900 billion gas block limit. Two local creation transactions install the vector and model contracts. The setup script uses anvil_setCode to place 7,002,976,135 bytes at 329,982 fixed addresses. This shortcut requires a private development chain. No mainnet deployment, ordinary public RPC performance or change to CASP3R chat is implied. The checkpoint must be available when building the fixture. The running node holds the full executable model.

## Measurements

The [main replay](results/full.json) used Anvil 1.8.5, with 27.03 seconds for fixture setup. Each six-ID prompt includes a beginning-of-text ID. Both two-token completions matched the CPU's greedy IDs. All 392 hidden-state and KV digests and all four full score arrays matched v20 by digest.

| Prompt | Generated text | Calls | Time | Gas inside generate | Last position gas |
| --- | --- | ---: | ---: | ---: | ---: |
| The capital of Japan is | ` Tokyo,` | 1 | 91.77 s | 117,406,960,542 | 17,801,112,853 |
| 17 + 28 = | ` 45` | 1 | 92.56 s | 117,414,362,078 | 17,801,023,846 |

A [fresh prompt](results/fresh.json) sent through the custom prompt path used four input IDs. The contract predicted token 294 (` the`) after `Paris is in` in 51.81 seconds. A [separate CPU run](results/fresh_cpu.json) then selected the same ID. This one-token continuation tests numerical agreement only. It does not answer the geography question.

The [v20 comparison](../v20/results/batch.json) used 3,276 calls, 294,276,990 raw bytes across requests and responses, and 18.63–18.82 seconds on the same two completions. Here the ABI input is 292 bytes and the return data is 256 bytes including the audit digests. The counts exclude JSON and HTTP overhead, provisioning, controls, and independent validation. The single call executes serially. It loses v20's concurrent RPC scheduling and paired prefill. All timing figures are single local observations.

The reported gas is the difference between gasleft() readings inside generate, including tile verification. The final position figure includes the last full forward pass with output head and greedy choice. Neither figure is the cost of deploying the model or a fee paid to a network. The high simulation ceiling is essential for these measurements.

## How the contract runs

1. The [v20 compiler](../v20/src/main.rs) streams 320,640 executable programs for 979,501,056 BF16 projection coefficients. It re-parses each program and checks each coefficient. The model verifies SHA-256 of all ordered EXTCODEHASH values against a fixed commitment before evaluating a prompt.
2. The auxiliary pages include 64,256 embedding rows, two RMS normalization vectors per layer plus the final vector, 32 positions of precomputed rotary coefficients, the matrix directory and integrity data. These tensors bring the parameter count to **1,078,285,824**. The model verifies the directory, the requested embedding page via an authenticated bucket, and each position table used. The [v17 vector contract](../v17/src/Vector.sol) checks the normalization proofs. Its runtime hash, including its normalization root, is pinned in the constructor.
3. Each matrix program computes 16 partial dot products. One lane uses signed Q64 activations and exact Q45 coefficients. Solidity adds Q109 partial sums, rounds at binary64 and binary32 precision and converts to signed 96-bit Q64. The vector contract handles normalization, rotation, grouped attention, gating and residuals. Memory for each layer's scratch work is released before the next layer.
4. The parent keeps K and V for each layer and processed position in memory. It computes all 64,256 scores for each prediction and chooses the lowest ID on ties. The next step uses that prediction without leaving the EVM. All history expires when the call returns. The client still handles text tokenization and display. Context is limited to 32 processed positions including the beginning token and any feedback. Generation is greedy for the requested count, with no automatic early stop.

## Accuracy and limits

The [control](fixture.py) reruns v20 and requires its projection digests and token IDs to match the published records. It saves the SHA-256 of each layer's packed hidden vector concatenated with the current key and value vectors. For each generated token it also hashes the entire packed output score array. The new contract folds these hashes in position and layer order, starting each accumulator at 32 zero bytes and hashing the previous accumulator concatenated with the next digest. Compare [control hashes](results/reference.json) with [execution results](results/full.json) using [verify.py](verify.py).

The fixtures preserve every original BF16 weight. Execution uses fixed-point arithmetic. Of 98,697,216 embedding values, 15 require rounding to the nearest Q64 unit, with ties to even. The [edge tests](edges.py) exercise all affected rows and address boundaries, 1,682 rounding cases, rejection of out-of-range conversion and 66 damaged embedding or bucket checks. The main replay rejects out-of-range token IDs, excessive length and a substituted projection program. The tests cover short completions. They cannot establish general reasoning parity, numerical equivalence on arbitrary prompts or long-context behavior.

## Storage cost

[footprint.py](footprint.py) processes every emitted program and data page. For a separate ten-byte deployment wrapper per page, the [estimate](results/footprint.json) is **1,529,711,457,703 gas** for page creation alone. Seventeen ordinary local creations including the highest estimated gas page matched the formula and returned the exact code. The other pages were priced analytically. This scenario excludes the two orchestrating contracts and the directory or address derivation needed to use real creation addresses. It is not a deployable mainnet quote. At a hypothetical effective 0.05 gwei, the arithmetic gives 76.49 ETH. The under-1-ETH target remains open.

The [v21 archive](../v21/) is much smaller. Its transaction inputs need an external reader to feed the contracts. This test accepts the higher state cost to remove that reader from the inference path.

## Reproduce

Start with the [v15 environment](../v15/REPLAY.md) through index generation and the pinned checkpoint and tokenizer. Use an absolute K2CACHE, Python with assertions enabled, Foundry with solc 0.8.30 and Cargo. Run from this directory on a machine with room for the complete model and node. No keys or public RPC endpoint are needed.

~~~sh
# Inspect the saved runs with standard Python.
python3 -B verify.py

# Build locally. The v20 compiler streams the executable weights during setup.
(cd ../v17 && forge build)
(cd ../v20 && forge build && cargo build --locked --release)
forge build
python -Bu edges.py
python -Bu generate.py --name reproduction
python -B verify.py reproduction
python -Bu generate.py --prompt 'Paris is in' --tokens 1 --name custom
NAME=custom PROMPT='<|begin_of_text|>Paris is in' STEPS=1 python -B ../v15/reference.py
~~~

The harness starts and stops a private loopback node. The client runs with Python -I -S in an empty temporary working directory. The benchmark harness decodes returned IDs and checks the digests after the call. The --prompt path accepts a new completion without reading the v22 reference. To regenerate the control run use python -Bu fixture.py in a scratch copy. To regenerate the storage estimate move its saved report out of that copy first and run python -Bu footprint.py. Model weights are excluded from this repository.
