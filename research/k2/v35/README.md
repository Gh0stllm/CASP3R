# K2 v35 • Taking a conversation to a fresh Ethereum node

A stock Anvil process generated one token. We shut it down, loaded the same model on a second fresh Anvil process, and continued using the returned attention data. The two predictions and rolling digests of hidden states and vocabulary scores matched the uninterrupted [v30 run](../v30/results/span.json). Inference used ordinary two-parameter HTTP `eth_call` requests. No simulation logs, session database, state overrides or wallet were needed for continuation.

**This is a private development test.** The model is [IFM K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f), with the same 1,078,285,824 parameters as v34. Both nodes had the 62,129 data pages (1,519,339,911 bytes) and four contract runtimes installed at synthetic addresses with `anvil_setCode` during setup. The read gas limit was 900 billion. The experiment makes no claim of public provider support, mainnet deployment or acceptable latency for large conversations.

## Measurements

[Stock Anvil 1.8.5](results/stock.json) processed “The capital of Japan is” and returned IDs 31028 and 13. The second process rejected a corrupted cache before accepting the intact version. Block zero was unchanged during both requests.

| Process | Positions read from client | New positions | Contract input | Result | Measured inner gas | RPC time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 0 | 6 | 452 B | 688,448 B | 126,901,832,019 | 93.84 s |
| Second | 6 | 1 | 688,420 B | 115,008 B | 42,407,171,430 | 33.37 s |

RPC time includes the HTTP read and decoding. Model preparation took another 8.97 and 9.12 seconds respectively. Inner gas excludes transaction overhead, final ABI output and host work.

A [separate accelerated local replay](results/dialogue.json) reproduced both [v34 chat turns](../v34/results/dialogue.json). All 35 generated IDs matched the CPU reference by digest. All six call boundaries matched v34 hidden-state and logits digests. The greeting took 72.68 s. The playful follow-up took 100.47 s with 18 positions reused. This second test used a custom revm projection accelerator, the v33 interpreter without the v34 KV database, and higher transport and gas ceilings. It reached 72 processed positions. Its largest JSON request was 15,139,550 bytes. These runs do not establish a speedup.

## Transport and integrity

* Each key or value in v34 is a signed 96-bit Q64 integer rounded to at most 24 significant bits. The new wire format uses one sign bit, seven shift bits and 24 magnitude bits. The encoder checks exact reconstruction and reverts if rounding would be required. The decoder rejects noncanonical encodings. Internal inference still uses the original arithmetic.
* A position has 28 layers with 1,024 values each. It takes **114,688 bytes instead of 344,064**, a two-thirds reduction relative to raw KV. [v34](../v34/) kept that data on the host. Its HTTP traffic was much smaller. v35 returns only the new rows and the client resubmits the full matching prefix. Requests grow linearly with history and repeated token-by-token traffic grows quadratically. An 8,192-position cache alone would occupy 896 MiB before JSON encoding. The 8,192-position guard is a code limit. Large contexts and the layer-at-a-time path above 256 positions have not been tested end to end.
* SHA-256 links the compact position records in order. The client checks the response digest and retains exact token IDs for rewinding to a shared prefix. A hash checks consistency with a trusted digest. Anyone replacing both the data and the digest could supply a different history. Treat the cache as sensitive like the prompt. Keep this harness on loopback.
* For deployment planning, multiplying [v32's measured gas](../v32/results/deployment.json) plus its factory and programs by the ratio of page bytes gives roughly **331.54 billion gas**. Three pages per transaction would require about 20,710 page batches. The v35 fixtures use fixed addresses and would need the v32-style address adaptation and a new deployment rehearsal. Treat this as a sizing estimate only.

## Reproduce

Run `python3 -B verify.py` and `python3 -B test_client.py` for offline checks. For execution prepare the pinned [v30 model cache and builds](../v30/README.md), including the v25 Reader. Build the [v34 Vector](../v34/) with Foundry. Use Solidity 0.8.30, Python with torch, numpy and tokenizers, and the same checkpoint, tokenizer and model info in K2CACHE. Run from this directory in a clean working copy. The test host used Apple silicon.

~~~sh
forge build
forge test
python3 -Bu stock.py
# Optional local accelerator
export CARGO_TARGET_DIR="$K2CACHE/target35"
cargo build --locked --release
python3 -Bu accelerated.py
python3 -B verify.py
~~~

[wire.py](wire.py) uses the standard library and accepts a loopback port. The client holds the cache in process memory. No model files, KV payloads, local paths, keys or node state are included in the results.
