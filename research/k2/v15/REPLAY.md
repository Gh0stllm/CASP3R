# Running the local v15 experiment

The examples run on an ephemeral development chain bound to 127.0.0.1. The chain is destroyed on exit. The scripts create no mainnet signatures, use no wallet or remote Ethereum node, and require no paid GPU. During setup, the harness uses Anvil's local state editing method to load data. Do not point it at a live chain. A fresh process reloads the data.

## Inspect without model files

From the extracted folder, with assertions enabled, run

```sh
python3 verify.py
```

This checks the included run records, their v14 references, the input/output sequences and the Merkle index when present. It cannot attest to the underlying execution without a replay. Make a separate copy to run the commands below, which will regenerate the logs.

## Reproduce on a dedicated development node

The original setup used a little-endian Apple Silicon Mac, Python 3.9, CPU PyTorch, Foundry 1.8.5, Solidity 0.8.30 and eight client threads. Keep several GB of RAM free and install the platform-appropriate versions of Python packages, Foundry and curl. The default model location below is private to this reproduction folder.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.0.2 torch==2.7.1 tokenizers==0.21.4
export K2CACHE="$PWD/data"
forge build
python fetch.py
test -e "$K2CACHE/restored.safetensors" || ln "$K2CACHE/model.safetensors" "$K2CACHE/restored.safetensors"
python -Bu index.py
python -Bu live.py
python -Bu validate.py
sh small.sh
python verify.py
```

fetch.py downloads the 2.16 GB BF16 checkpoint and tokenizer from the pinned IFM/K2-Horizon-0.9B repository revision. It verifies both SHA-256 values. No code from the checkpoint repository is executed. The original runs used an exact copy of the checkpoint obtained by lossless reconstruction. The hard link gives the same input bytes on a fresh machine. The model is omitted from this archive.

## Try another prompt

```sh
python -Bu ask.py '17 + 28 =' 'The capital of Japan is' --tokens 2
PAGES=5 CALL_CAP=50000000 python -Bu ask.py 'The native currency of Ethereum is' --tokens 3
```

The CLI prints the growing completion and handles multiple prompts on a single loaded node with separate attention histories. It does not need the expected answers from prior tests. The beginning-of-text token is added automatically. The limit is 32 processed positions, including prompt and all outputs fed back. The last prediction does not count as a processed position. The CLI stops at the requested token limit or end-of-text. The optional --record flag stores raw input and results in results/custom.json, replacing the smaller-batch example. Omit this flag for private prompts.

## What to inspect

- live.py loads the development state, builds Merkle proofs and submits independent read calls through loopback HTTP. The arithmetic and geography cases use the same runtime and reuse the same weight data. The test harness reads prior transcripts to supply prompts and compare results. The reusable ask.py path accepts user text.
- src/Pages.sol checks membership for every projection page on each call. It also verifies the SHA-256 digest of a fixed conversion table. The table maps the two raw BF16 bytes to a signed integer scaled by 2^45. validate.py checks every distinct value used in the matrices against an independent floating-point decode.
- A pair of activation vectors occupy two signed 128-bit lanes. Each input magnitude is below 2^61, each converted weight below 2^48 and the maximum width is 5,120. The sum fits in a signed 128-bit lane. The host corrects the carry from a negative low lane before rescaling, and rejects inexact input scaling.
- src/Features.sol and src/Nonlinear.sol perform normalization, position rotation, grouped causal attention, softmax, gating, residuals and score selection using fixed-point arithmetic. The host supplies embeddings and positional coefficients, manages the key/value cache, converts data types and selects score subsets for a second Solidity argmax. The host checks the winning token against the returned scores.
- The prior v14 projection digests are in results/bos_probes.json. They cover one list of 196 projection records per input position, plus the output head at the end of each step. The separate CPU runs are in results/bos0_cpu.json and results/bos1_cpu.json. The comparison hashes are computed after the inference timer stops. No new claim of general intelligence follows from either prompt.
- The source for the reference model and its configuration accompanies the run. The model configuration is from the pinned IFM repository, listed under Apache 2.0. The license text is included.
