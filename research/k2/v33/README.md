# K2 v33 • Short chat over a private Ethereum call

K2 Horizon 0.9B generated a complete reply to “my dog is named Pixel. say hi to him” in one local `eth_call`. The request supplied 21 input IDs and an output limit. The controller stopped after 21 generated tokens and the visible reply was “Hello, Pixel! How's your day going? 🐾”

This is a research fixture for [the pinned IFM checkpoint](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f). It uses the [v30](../v30/) data layout and custom private revm interpreter. It does **not** run on the public CASP3R gateway or measure mainnet or public RPC performance. The controller's addresses are local. The test preloads code into memory and performs no deployment transactions.

## Measurements

| Turn | Input IDs | Output IDs | Seconds | Inner simulated gas |
| --- | ---: | ---: | ---: | ---: |
| Greet Pixel | 21 | 21 | 71.96 | 1,316,232,835,215 |
| Recall the name, normal format | 52 | 42 | 185.02 | 2,917,228,510,782 |
| Casual greeting | 18 | 33 | 115.49 | 1,752,263,312,608 |
| Listen without advice | 22 | 57 | 162.81 | 2,890,713,190,177 |
| Recall the name, reading format | 51 | 5 | 112.40 | 1,282,975,341,235 |

All five calls matched the reference token digests across 158 generated tokens. This includes the contradictory follow-up.

Each row is a single observation, including prompt processing. The output count includes all generated control tokens. All measurements use a local HTTP endpoint restricted to the test call and a 9 trillion simulated gas ceiling. Some trials overlapped CPU or other EVM tests. Compare gas before comparing wall time. The harness returns the whole result at the end. It does not stream.

[Chat measurements](results/chat.json) · [Follow-up retry](results/retry.json) · [CPU reference](results/reference.json) · [Bounds](results/bounds.json)

## What changed

* The controller supports 128 processed positions. The sum of input IDs and requested output tokens must be at most 129, since the first output comes from the last input. The attention code was extended too. A test with equal attention scores and known signed values covers 1, 32, 33, 64, 127 and 128 positions, and rejects 0 and 129.
* The new position table uses the original YaRN rule. Its first 32 rows are byte-identical to the prior table. The 96 new rows fit in seven additional data pages. The catalog binds all 128 positions. Data pages total 1,506,919,723 bytes, up 150,535 bytes, about 0.01%. No learned parameters changed.
* Generation stops at the model's end-of-message or end-of-text ID. The controller runs all 28 layers and scores the full vocabulary at every prediction. The engine accelerates the pinned Span projection loop and charges its modeled gas. The rest uses the EVM interpreter. A single-token control returned identical bytes and gas with the accelerator disabled. The long chat timings use the accelerated path only.
* Tokenization, history formatting and display happen outside the call. The client resubmits prior visible turns. Attention state exists only inside a call. No persistent on-chain memory or model training is involved. EVM token digests can be compared with the independently generated CPU sequences, including control tokens. Matching these examples cannot establish equivalence for arbitrary inputs.

## The memory failure

When asked “What was my dog called?” the ordinary chat format gave a contradictory answer. K2 said it had no information about the name and then mentioned Pixel. The CPU reference made the same mistake. The optional `/recall` mode passes the visible history and the new question as a short reading task. It inserts no facts or candidate answers. With the same checkpoint, K2 returned **Pixel** in five generated tokens. The measured simulated inner gas fell by about 56% on this one follow-up.

[Eight exploratory examples](results/recall.json) compared the normal chat template with a system instruction. [Two more formats](results/context.json) used the same examples. On a [separate set of 12 short synthetic follow-ups](results/heldout.json), the reading format returned the expected fact in all 12, with 10 exact short-answer matches after case and punctuation normalization. The other two were “The garage” for “garage” and “Call me Jo” for “Jo”. The latter reverses the speaker. The ordinary template had zero exact short matches, but some longer replies included the relevant fact. Exact match favors short output. Total generated tokens on the second set went from 492 to 69, including three truncated baseline responses. These 12 comparisons used the CPU reference only.

The reading format can confuse speakers or instructions inside a conversation. Use it for simple factual recall only. It is unsuitable as a source of authority for tools or transactions.

## Reproduce

Run `python3 -B verify.py` with assertions enabled to validate the saved records. To regenerate, first build the v30 fixtures including the v25 Reader and v30 Span artifacts. Use the pinned checkpoint, tokenizer and model info JSON in K2CACHE, Python with torch, numpy, tokenizers and Jinja2, Foundry with Solidity 0.8.30, and Rust. The measured host was macOS on Apple silicon. Prepare a clean working copy because the tests write reports.

~~~sh
export CARGO_TARGET_DIR="$K2CACHE/target33"
python3 -B generate.py
forge build
cargo build --locked --release
python3 -Bu reference33.py
python3 -Bu recall.py
python3 -Bu context.py
python3 -Bu heldout.py
python3 -Bu bounds.py
python3 -Bu chat33.py
python3 -Bu retry.py
python3 -B verify.py
~~~

Run `python3 -Bu local_chat.py` for a terminal conversation using the prepared private state. Use `/recall What was my dog called?`, `/new` or `/quit`. The CLI caps generation at 70 tokens and refuses oversized messages. It keeps visible history in process memory. The fixture is deliberately limited to loopback, and the example chat data is synthetic.
