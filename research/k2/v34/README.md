# K2 v34 • Reusing attention across private Ethereum calls

This is a single-session research prototype for local inference with [IFM K2-Horizon-0.9B](https://huggingface.co/IFM/K2-Horizon-0.9B/tree/d667db32e733f611f7451679bda97bbd1baa710f). It uses the same 1,078,285,824 parameters as [v33](../v33/). No weights were retrained or pruned. The public CASP3R site, mainnet contracts and wallet are separate.

## Measurements

The [short continuation test](results/controls.json) requested the same two additional predictions over a 15-token input, first retaining 13 computed positions and then recomputing from scratch. The two outputs, full logit digests and final KV digest matched. Time went from **28.53 s to 6.23 s** with reuse, a 4.58× speedup. Simulated gas fell from **372,772,510,517 to 87,721,484,303** (76.47%). This single comparison does not predict a speedup for other conversations.

An independent control generated eight tokens from the same six-token prompt in one call and then in four calls. Splitting alone gave 25.78 s versus 25.10 s in one call. Both runs agreed on every token, the rolling hidden-state and logit digests from [v30](../v30/results/accelerated.json), and the final KV digest. Wrong digests and missing prefixes reverted before projection work began.

### Multi-turn tests

| Task | Input IDs | New output IDs | Positions reused | Calls | Seconds | Simulated gas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dog’s name | 134 | 5 | 0 | 5 | 306.69 | 3,085,233,610,586 |
| Hotel | 143 | 6 | 112 | 2 | 91.25 | 945,761,938,321 |
| Destination | 152 | 5 | 123 | 2 | 87.55 | 861,361,450,135 |
| Say hello to Pixel | 21 | 21 | 0 | 3 | 82.17 | 1,308,675,293,898 |
| What would he say? | 59 | 14 | 18 | 3 | 113.96 | 1,451,091,656,787 |

All five replies matched the independent CPU reference by complete token sequence digest, including control tokens (51 generated IDs). The three reading answers were Pixel, Lotus Inn and Kochi. The follow-ups reused 235 of 295 input positions (79.7%). With generated tokens included, the largest end-to-end test processed 156 positions. None of these tests generated a long paragraph in the EVM.

The hotel follow-up illustrates a measurement pitfall. An initial diagnostic expected every group to use the accelerator. On replay the first call of this turn counted 7,864,320 fewer accelerated coefficients than the fully paired estimate of 15,171,059,712. The revised diagnostic records that gap, checks its group alignment and still compares every completed output sequence with the CPU reference. No prediction was substituted.

The [trip prompts](example.py) start with a synthetic exchange and append each actual reply to the next reading task. The [ordinary dialogue](dialogue.py) uses the model's low-effort chat template without the reading wrapper. In the second turn the user asks what the dog would say if it could talk. The reply was “Pixel here, ready for a good nap!” The model had to infer the name from the first turn.

[Trip calls](results/chat.json) · [Trip CPU reference](results/reference.json) · [Dialogue calls](results/dialogue.json) · [Dialogue CPU reference](results/dialogue_cpu.json).

Each time sums local HTTP calls, including simulated execution and materializing new KV pages. It excludes model setup and tokenization. Some tests overlapped on the same Mac, so treat wall times as indicative. The [projection tests](results/projection.json) check 12 cases against ordinary revm, including exact fallback and low gas. The paired projection estimate counts a coefficient only once when two inputs share a pass. The accelerator can decline a group and leave it to ordinary opcodes. Its counter measures only accelerated work. The difference from the fully paired estimate cannot measure all fallback loads if the contract also splits a pair.

### Longer conversation quality on CPU only

In a [15-message conversation](long_cpu.py) the user changes the hotel and meeting time and cancels a boat ride. The task is to write a message to family with the final plans. These are exploratory variations on one scenario. Only the original CPU checkpoint ran them.

| Format | Input / generated tokens | What went wrong |
| --- | ---: | --- |
| [Ordinary chat](results/long_cpu.json) | 549 / 172 | Retained the updated hotel and meeting time, but invented a train departure from the cancelled hotel and a lunch plan. |
| [Explicit instruction to stick to confirmed plans](results/confirmed_cpu.json) | 579 / 73 | Sent the bags to the cancelled hotel and omitted the dog’s name. |
| [Reading task](results/recall_cpu.json) | 474 / 111 | Confused arrival and departure and said the family would return to the hotel on Sunday. |
| [Reading task with only user messages](results/user_history_cpu.json) | 324 / 59 | Incorrectly said they would go home after dinner. |

The CPU checkpoint can generate longer prose, but none of the four variants was fully reliable. The short EVM examples check execution fidelity. They cannot establish general reasoning quality or interactive long-form performance.

## How the session works

1. The client tokenizes visible messages. For a new turn it retains the longest matching token prefix, leaving at least one input token to score. It drops a changed suffix, including any formatting differences between a generated reply and the next prompt. No message is silently dropped to fit the window.
2. Each loopback HTTP `eth_call` processes at most 32 new positions. When a prompt spans calls, the controller can process earlier chunks without scoring the vocabulary. An input pair shares the same projection pass while preserving causal attention. Each generation step uses all 28 layers and scores 64,256 vocabulary entries. A predicted token becomes a new input on the following step. The final predicted token has no KV row yet.
3. The Solidity controller emits a simulated log with 28 key/value rows per new position. The private revm harness retains the rows in process memory and exposes them as temporary STOP-prefixed code at synthetic addresses in the next simulation. A rolling Keccak digest covers each page in position and layer order. The controller checks page sizes and recomputes the digest before using them. State and score digests are diagnostic and do not enter the model.
4. When a branch rewinds into a chunk, the local harness supplies the corresponding intermediate digest. This checks consistency against the selected digest. A dishonest provider could substitute both pages and a digest. The fixture assumes a trusted local operator, one serialized session and pinned program hashes.

Standard `eth_call` discards logs and state changes. The host must capture the simulated logs internally. Public Ethereum nodes do not provide this session interface. There is no transaction, persistent Ethereum memory, or change to the blockchain. The model uses preloaded synthetic state on chain ID 31337. The loopback server accepts only pre-authorized request bytes. Keep it private.

## Limits and costs

* The new controller and position tables address 8,192 processed positions. [Direct attention tests](results/bounds.json) use equal scores with a known signed average at selected lengths up to 8,192. The kernel rejects 0 and 8,193. A client test exercises a synthetic 7,681-token prompt plus 512 generated IDs. Neither is a full 8,192-position model run. The CLI limits generation to 512 tokens and displays visible text in chunks of up to four tokens.
* The data pages occupy 1,519,339,911 bytes across 62,129 pages. The extra 12,420,188 bytes relative to v33 hold position data and catalog changes. The fixture stores 344,064 bytes of raw KV per processed position, or 2.625 GiB for a full window, before code, interpreter and metadata overhead. These bytes stay on the host. The cache grows linearly and attention still reads every earlier position.
* The private interpreter accelerates the pinned v30 Span projection loop and accounts for modeled gas. The per-call ceiling is nine trillion gas. A separate one-token control gave the same bytes and gas with ordinary revm dispatch. That check does not validate the accelerated timing on a standard node. Gas figures here describe simulated computation. They are neither deployment quotes nor fees paid.
* Prompt formatting and detokenization happen in the client. The optional `/recall` format puts visible history in a reading task. Use it for factual questions only. A conversation can contain conflicting statements or instructions. No automatic learning, tool invocation, or external lookup occurs.

## Reproduction

To inspect the saved results without weights or dependencies, run `python3 -B verify.py` with assertions enabled. It checks cross-file consistency, digests and accounting. For fresh runs use the pinned checkpoint, tokenizer and model info in K2CACHE, the [v30 setup](../v30/README.md) including the v25 Reader and v30 Span builds, Rust, Foundry with Solidity 0.8.30 and Python with torch, numpy, tokenizers and Jinja2. The test host used Apple silicon. Run from this directory in a clean working copy because these commands regenerate measurements.

~~~sh
export CARGO_TARGET_DIR="$K2CACHE/target34"
forge build
cargo build --release --locked
python3 -B test_session.py
python3 -Bu reference34.py
python3 -Bu dialogue.py --cpu
python3 -Bu long_cpu.py
python3 -Bu span_check.py
python3 -Bu bounds.py
python3 -Bu controls.py
python3 -Bu chat34.py
python3 -Bu dialogue.py
python3 -B verify.py
~~~

For an interactive session run `python3 -Bu local_chat.py`. Use `/recall QUESTION` to ask about previous turns, `/new` to clear the visible conversation and KV cache, or `/quit` to exit. Incomplete answers do not enter the visible conversation. Only source and synthetic test records are included in this directory.
