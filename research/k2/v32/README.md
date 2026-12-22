# K2 v32 • A complete deployment rehearsal and a reusable model

**We deployed all model pages through ordinary CREATE operations on a private Ethereum node.** All 61,614 pages were read back and matched the input. Then we changed the projection kernel and controller with two transactions, without changing or uploading any of the weights. The original controller remained callable at its original address.

At a constant 0.05 gwei the initial deployment would cost **16.43977 ETH**. The two replacement programs would cost **0.00018009 ETH** after the data is already in place. The experiment answers a question about code upgrades. The 1 ETH first-deployment goal remains open.

These are local experiments with [IFM/K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f), with 1,078,285,824 parameters. All addresses in this directory belong to a disposable chain with ID 31337. No public deployment, user wallet, mainnet gas or CASP3R production service was involved. ETH amounts are scenarios, with no live quote or assurance of inclusion at that price.

## Measured deployment

| Stage | Transactions | Gas used |
| --- | ---: | ---: |
| [Factory](src/Factory.sol) | 1 | 199,565 |
| [61,614 data pages](results/deployment.json) | 20,538 | 328,790,024,732 |
| [Vector, projections, embedding reader and controller](results/model.json) | 4 | 5,198,627 |
| **Initial model** | **20,543** | **328,795,422,924** |
| [Separate code upgrade](results/upgrade.json) | 2 | 3,601,896 |

[Inputs](inputs.py) reorder the exact [v30 pages](../v30/) into ten contiguous ranges without changing the page bytes. The factory accepts at most three STOP-prefixed data pages at a time. Each batch supplies an expected starting nonce. The factory verifies each child address and code hash. A revert rolls back the batch. The [address library](src/Pages.sol) derives each address from the factory and its CREATE nonce. This removes the need for a 61,614-entry address directory. The fixed implementation supports nonces 1 through 65,535.

The largest page is at the [24,576-byte code limit](https://eips.ethereum.org/EIPS/eip-170). Every transaction explicitly requested at most [16,777,216 gas](https://eips.ethereum.org/EIPS/eip-7825). Peak actual gas was 16,091,737. [Negative controls](results/negative.json) rejected malformed requests, unauthorized senders, replay and out-of-order writes on another local node. The [audit contract](src/Audit.sol) read the complete runtime of every page in 482 read-only calls and returned SHA-256 digests. The client compared all of them against the expected bytes. The hash of this ordered digest list is in the model report. [The receipt series](results/gas.json) preserves the gasUsed values. It omits raw local receipts.

The v30 single-page creation estimate was 329,097,582,302 gas for 61,618 separate creations. The factory cuts transaction count by 66.66% but total gas by only 0.092% against that estimate. [Code deposit](https://ethereum.org/developers/docs/data-availability/blockchain-data-storage-strategies/) alone consumes 301,353,837,600 gas for the model pages, 91.65% of the measured total. At this fee schedule, 1 ETH calls for an average all-in price at or below roughly **0.0030414 gwei** or a 93.92% gas reduction at 0.05 gwei. Recalculate after fee or protocol changes, including any [EIP-8037](https://eips.ethereum.org/EIPS/eip-8037) repricing.

## Inference and reuse

The [isolated client](../v22/client.py) runs in an empty temporary directory with Python environment and site packages disabled. Its input consists of the local port, model address, selector, simulation limit, output count and token IDs. A single eth_call performs generation against resident contract data. Tokenization and display happen outside the EVM. The private node permits 900 billion gas per read and has an enlarged block limit. A separate read capped at 16,777,216 reverted. The deployment batches fit the transaction cap individually. A complete inference in one ordinary transaction remains out of reach with this implementation.

| Local read | Inner gas | Observed seconds |
| --- | ---: | ---: |
| Initial controller, Hello, one token | 45,159,719,808 | 33.79 |
| Replacement controller, same input | 45,015,482,304 | 32.82 |
| Initial controller after upgrade, two tokens | 169,654,009,748 | 128.31 |

Both implementations matched the v30 single-token result, accumulated layer and KV state digest, and complete vocabulary score digest. The two implementations also matched all three projection-width probes. [The follow-up](results/continuation.json) used the original controller to complete “The capital of Japan is” with “ Tokyo,” and reproduced both v30 token IDs and digests. These are regression checks on fixed prompts. They do not measure general intelligence or establish public node performance. Wall times are individual runs.

The [replacement kernel](src/Lean.sol) reuses a fixed scratch area for the same ordered SHA-256 calculation. Its one-token inner gas fell by 0.32% relative to the initial v32 kernel. The upgrade deployed a compatible kernel and a new controller with the same factory, vector program and embedding reader. It left old code intact. Changes to actual learned parameters would require their own storage and verification. Replacing programs alone cannot give K2 new knowledge.

## Where the compression target fails

At 0.05 gwei one ETH buys 20 billion gas. At 200 gas per runtime byte, an optimistic ceiling before any other charges is 100,000,000 bytes or **0.742 bits per parameter**. The [v31 archive](../v31/) uses 10.48 bits per parameter and needs a CPU decoder.

* [Sign-only test](results/signs.json) extracted one bit from every original BF16 value across all 255 tensors. The packed signs took 134,785,728 bytes. Zlib reduced that by 14,073 bytes. The estimated standalone creation cost of the resulting signs is 1.472 ETH, before any weight magnitude or program.
* [Conditional test](signs.py) gave predictors free access to magnitudes, tensor identity, row or column identity, or local signs. The best tested in-sample conditional entropy was 0.99279 bits per sign, even excluding the cost of the fitted tables. Predicting signs from magnitudes on held-out stripes took 1.000015 bits per sign. These are empirical results for the specified families. A joint generative representation or a different functionally equivalent model could behave differently.
* [Calldata accounting](results/alternatives.json) counted every zero and nonzero byte of the v31 archive. With 100,000-byte chunks and the [EIP-7623 floor](https://eips.ethereum.org/EIPS/eip-7623), publication alone takes at least 56,622,543,290 gas or 2.831 ETH. Calldata is accessible during the transaction that carries it. Later calls would require the data to be supplied again or persisted separately.
* [Blobs](https://eips.ethereum.org/EIPS/eip-4844) expose commitments to EVM code. They do not supply the underlying bytes for arbitrary later reads. A commitment plus external retrieval would relax the resident-weight requirement.

For this checkpoint, sharing a single immutable data deployment across compatible engines has a much larger impact on the cost of subsequent upgrades than re-encoding the same weights. The very first copy still has to be funded.

## Reproduction

Check the published records offline with Python 3 and assertions enabled.

~~~sh
python3 -B verify.py
~~~

To regenerate, use a separate checkout. Prepare the [v30 fixtures](../v30/) including v17's compiled Vector and the [v31 winning archive](../v31/). Use an absolute K2CACHE and the same Python environment with NumPy, PyTorch and tokenizers. The full run used Apple Silicon, Foundry 1.8.5, Solidity 0.8.30 and Anvil with Osaka rules. The commands replace local measurements, generate a 1.51 GB batch file and start temporary loopback-only nodes.

~~~sh
mkdir -p "$K2CACHE/v32" results
python -Bu inputs.py
python -B link.py
python -B upgrade.py
forge build
python -Bu signs.py
python -Bu compare.py
python -Bu limits.py
python -Bu deploy.py
python3 -B verify.py
~~~

The scripts bundle the individual deployment, readback, comparison and upgrade stages into a single local run. The repository contains source and measurements. The generated model pages and checkpoint remain outside GitHub.
