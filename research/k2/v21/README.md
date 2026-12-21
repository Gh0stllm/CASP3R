# K2 v21 • Publish, recover and replay

We published a 1,418,896,399-byte lossless archive in **11,825 ordinary local transactions**, retrieved every transaction input and reconstructed the 2,156,600,968-byte IFM/K2-Horizon-0.9B checkpoint. Its SHA-256 matched the pinned original. We then ran two prompts through contracts deployed by normal local creation transactions. No public network, external wallet or paid service was used.

The full experiment misses the combined 1 ETH and five-second goals at the illustrative 0.05 gwei price. The cheaper initial deployment leaves almost all the weights outside Ethereum until they are published. A fast private mirror and the direct contract execution path have different trust and availability requirements.

## Publication economics

| Stage | Local transactions | Measured gas | ETH at 0.05 gwei |
| --- | ---: | ---: | ---: |
| Archive index | 1 | 310,584 | 0.0000155292 |
| Inference and dictionary contracts | 6 | 12,933,716 | 0.0006466858 |
| All archive chunks | 11,825 | 57,048,945,820 | 2.852447291 |
| Combined | 11,832 | 57,062,190,120 | 2.853109506 |

The seven setup contracts together cost 13,244,300 gas. They commit to data and support externally supplied weights. Only the last row includes the whole weight archive. At 0.01 gwei the combined scenario costs 0.5706219012 ETH. At 0.02 gwei it costs 1.1412438024 ETH. The gas-weighted average effective price must stay below **0.01752474 gwei** to fit 1 ETH, before any retries or margin. These are scenario calculations using distinct ephemeral Osaka chains for publication and inference. They exclude optional caching, data hosting, RPC service, failed transactions, tokenizer publication and future gas schedule changes. Addresses and transaction identifiers from this experiment have no mainnet significance.

A phased launch at the illustrative 0.05 gwei price could fit the seven setup contracts and 4,139 chunks (496.68 MB) under 1 ETH if each chunk used the largest measured upload gas and there were no retries. This leaves most weights to an external data provider. The full archive would still require the rest of the transactions. The [scenario calculator](quote.py) accepts an effective price including the tip.

Every chunk receipt met the calldata floor exactly, including its ABI and authentication path. The largest upload consumed 4,828,280 gas. The index checks an indexed Merkle path for each chunk, prevents duplicate indices with a bitmap and emits the index and digest. Publication does not need to happen all at once. Rejected probes covered modified payloads, bad proofs and duplicate submissions.

## Execution

| Local path | Prompt | First wall | Next wall | Total after setup | eth_call count |
| --- | --- | ---: | ---: | ---: | ---: |
| [Direct](results/full.json) | 17 + 28 = | 35.03 s | 14.39 s | 49.42 s | 11,266 |
| Direct | The capital of Japan is | 38.72 s | 14.52 s | 53.25 s | 11,266 |
| [Direct repeat](results/formatted.json) | 17 + 28 = | 37.71 s | 16.40 s | 54.11 s | 11,266 |
| Direct repeat | The capital of Japan is | 42.77 s | 16.32 s | 59.10 s | 11,266 |
| [Private mirror](results/mirror.json) | 17 + 28 = | 11.57 s | 4.39 s | 15.96 s | 3,276 |
| Private mirror | The capital of Japan is | 11.77 s | 4.17 s | 15.94 s | 3,276 |

Setup took 1.48–1.62 s for the direct runner after layout conversion and 27.03 s for the mirror with streaming compilation. The two output sequences were a space followed by 45, and “ Tokyo,”. Timing includes processing six prompt positions, the audit after each step and feeding back the first prediction. It excludes publication, reconstruction, layout generation, node setup and preflight probes. Each prompt was timed twice on the direct path and once on the private mirror. The repeat used formatted Solidity sources, which changed the compiler metadata hashes for Features and Witness. Both direct runs matched on contract deployment gas, projection gas, outputs and all audited projection digests. No sustained latency guarantee follows from these short runs.

- **Direct contract reads.** The reader uses six newly deployed contracts, including three shards of the 54,256-byte dictionary. Each projection accepts up to three inline pages in this benchmark and checks each page against the v18 layout root before computing. The [runner](replay.py) uses only ordinary creation transactions and loopback reads. No node state editing or overrides are used on this path. Each follow-up used 3,015 reads and 2,068,972,816 binary input bytes for projections alone, before hex encoding. The local call cap was 50 million gas. The projections consumed 58,551,355,398 simulated gas in aggregate for each follow-up. Network bandwidth, concurrency and RPC policies could make a remote deployment slower or prevent execution.
- **Optional cache.** The [same contract](src/Witness.sol) accepts a mixture of inline pages and references to deployed data contracts. A 245,760-byte page cost 53,700,600 gas across eleven local deployments. For a three-page probe, the request shrank from 763,364 to 517,956 bytes. The output bytes matched. Internal gas increased from 21,649,850 to 21,684,770. Caching trades deployment cost for less transport. No cache was used for the timed direct prompts. The probe remains separate from the deployment total.
- **Private mirror.** [mirror.py](mirror.py) feeds the recovered checkpoint to v20's streaming compiler and loads 6.80 GB of exact executable tiles in private Anvil state using anvil_setCode. This avoids retransmitting all projection weights for each step. It requires a dedicated node and does not establish public mainnet throughput.
- **Integrity.** Both paths preserve all 197 matrices and 28 layers. All 979,501,056 projection entries are converted losslessly. Both prompts must match the prior exact projection digests and greedy CPU token IDs. The direct path also checks all 492 output rows from three paired scalar probes. Corrupt pages, proofs and a bad cache address must revert. These checks cover the tested inputs. They do not prove universal reasoning quality or equivalence to floating-point inference for all prompts.

## What a deployment would require

Transaction input history is an archive. A helper still retrieves, decompresses and converts it, builds the proofs and delivers the pages to contracts. Keep redundant copies and an index of transaction locations. Historical calldata cannot be fetched as ordinary contract state by later EVM calls. The archive root, source checkpoint hash and execution-layout root are different commitments. The reproducible offline conversion checks bind them to each other. The contracts alone do not prove that conversion.

See [EIP-7623](https://eips.ethereum.org/EIPS/eip-7623) for the calldata floor and [Ethereum storage strategies](https://ethereum.org/developers/docs/data-availability/blockchain-data-storage-strategies/) for the distinction between transaction history and readable state.

The host also supplies the tokenizer, embeddings, positional coefficients, numerical packing and scaling, KV history, call sequencing and output decoding. The replay checks computations within individual calls. No contract enforces an entire multi-call transcript, and read calls do not record answers in consensus. A single end-to-end paid inference transaction has not been demonstrated.

## Reproduce

From this directory, run the offline verifier against the committed records or use a fresh working copy for actual execution. The latter uses the [v15 prerequisites](../v15/REPLAY.md) through checkpoint and tokenizer download, an absolute K2CACHE, Python assertions, a C compiler, Rust with Cargo.lock, Foundry 1.8.5 and solc 0.8.30. Allow at least 15 GB of free working space and sufficient memory for the private mirror. The local loader binds to 127.0.0.1. The only downloads needed are build dependencies and the pinned public checkpoint and tokenizer.

~~~sh
python3 -B verify.py
python3 -B quote.py 0.05
~~~

For fresh measurements, use a disposable copy and move publication.json, full.json, formatted.json and mirror.json out of the working results directory. Keep archive.json. The published initial direct record was generated with [these sources](https://github.com/Gh0stllm/CASP3R/tree/7171587a7933f1c1f3858001c7a72f913e8e178b/research/k2/v21). The final run uses the formatted contracts. The v18 layout and v15 index are read from the surrounding repository.

~~~sh
(cd ../v15 && forge build)
(cd ../v17 && forge build)
(cd ../v20 && forge build && cargo build --release --locked)
forge build
cc -O3 -shared -fPIC codec.c -o codec.so
python -Bu checkpoint.py
python -Bu publish.py
python -Bu replay.py --case both --name full
python -Bu replay.py --case both --name formatted
python -Bu mirror.py
python -B verify.py
~~~

The original archive file is reused only if its digest matches. The scripts refuse to replace existing output records. The mirror runs the v20 harness in a separate process. The [publication record](results/publication.json) holds local measurements and commitments. The offline verifier checks consistency of the saved records. Full reproduction requires actually running the benchmark.
