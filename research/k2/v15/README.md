# K2 v15 • Read-only replies on a dedicated Ethereum development node

The local experiment reproduced the arithmetic answer 45 and the beginning of the geography completion “Tokyo,” through a sequence of Ethereum JSON-RPC eth_call requests. A wallet was unnecessary. Each test stopped at two generated tokens. The comma is part of the model output. The arithmetic reply starts with a space.

## Results

| Prompt | Pages per projection call | Call gas limit | First token | Two tokens | Read calls | Output |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 17 + 28 = | 12 | 500 million | 45.69 s | 69.18 s | 6,610 | 45 |
| The capital of Japan is | 12 | 500 million | 54.41 s | 85.98 s | 6,610 | Tokyo, |
| 17 + 28 = | 5 | 50 million | 66.67 s | 94.17 s | 10,046 | 45 |

The smaller batches reproduced both tokens and every saved projection digest. The largest observed inner projection measurement was 46,497,892 gas. Every full call in the smaller-batch completion succeeded with a requested limit at or below 50 million. This second run used a fresh dedicated node, with the same local weight provisioning. It changed both packing and request count, so it cannot isolate the effect of the gas cap on timing.

The high-limit run started with 12.51 seconds of initialization after Anvil and the Python process started, including 11.71 seconds loading the data. The timings in the table sum measured inference intervals. They exclude setup, compilation, tokenization, integrity probes and post-step digest comparisons. The results are single observations. Load and machine temperature can affect timing. The arithmetic test's first token is whitespace. Users see the number only once the second token arrives.

At twelve pages per call, the first generated token used 2,251 projection calls and 3,042 feature and token-selection calls. The second used 795 and 522 respectively. Each pair of outputs involved approximately 266 billion gas measured inside the projection contract alone. These counters exclude feature calls, transaction and ABI overhead and setup. The calls simulated execution locally with zero ETH spent. The gas measurements describe computational work and are unsuitable as mainnet deployment estimates.

## What the test establishes

- The larger-batch sample reverted when limited to 50 million gas and succeeded at the raised limit. It measured 104,486,410 gas inside the projection routine. In each two-token trial, 2,486 individual projection calls exceeded 50 million gas internally. The higher limit is useful for reducing request count.
- Both higher-limit runs used a single local Anvil 1.8.5 instance on chain ID 31337. During inference the block stayed at 2. Only the initial local deployment of the two routines used test transactions. The development node loaded 1,959,002,112 bytes of projection matrices across 8,028 logical pages plus a dictionary using anvil_setCode. No mainnet state was modified.
- Every projection page is checked in Solidity against the pinned root. An incorrect membership proof reverted. A separate scan verified the table conversion for all 6,782 distinct BF16 encodings present across the 979,501,056 projection weights. The CPU reference and v14 interpreter produced the same four greedy token IDs as the higher-limit runs. The projection digests also matched v14 at every input and feedback position.
- The model's 28 layers run through multiple read calls. The host still supplies tokenization, embedding lookup, positional coefficients, scaling and unpacking, batching, conversation history and text decoding. Each invocation returns intermediate data. The host feeds results into subsequent calls and maintains the attention cache. A single RPC request cannot reproduce this experiment by itself.

## Limits

A local development cache is essential to this test. The same addresses and data are unavailable on Ethereum mainnet. A public endpoint may enforce its own limits on execution, response size, concurrency or volume. The results do not establish that a public RPC can serve the model or that the full inference can be verified by a single transaction. A practical service would need to address storage, data availability, end-to-end verification, provider cost and latency. The existing CASP3R site was unchanged.

See REPLAY.md for local instructions. All measurements are kept in results with a separate script for checking the records.
