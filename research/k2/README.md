# K2 execution research

These are local experiments using the IFM K2-Horizon-0.9B checkpoint. CASP3R's public chat and deployed contracts are separate. Earlier runs preload private development state. The v32 rehearsal creates the model pages through local transactions.

| Experiment | Read calls for two tokens | First token | Second token |
| --- | ---: | ---: | ---: |
| [v15 on Anvil](v15/) | 6,610 | 45.69–54.41 s | 23.50–31.58 s |
| [v18 scheduled on Anvil](v18/) | 3,444 | 31.62–37.93 s | 14.84–19.17 s |
| [v19 signed tiles on Anvil](v19/) | 3,142 | 15.23–15.25 s | 6.93–6.96 s |
| [v19 shape schedule on Anvil](v19/) | 4,172 | 12.63–13.42 s | 4.78–5.00 s |
| [v20 streamed, shape with HTTP batching](v20/) | 3,276 | 13.58–13.69 s | 4.78–4.85 s |
| [v16 custom revm](v16/) | 1,824 | 5.50–5.78 s | 2.20–2.21 s |
| [v16 with immutable page cache](v16/#faster-first-token-on-macos) | 1,824 | 4.74–4.92 s | 1.91–2.05 s |
| [v17 tight, custom revm](v17/) | 1,100 | 4.87–5.46 s | 1.57–1.62 s |

For the same two short prompts, v16 used 72.4% fewer eth_call requests. Results include the prompt processing time after setup. The v16 rows use grouped requests with system SHA-256 on macOS. The v16 cache row spans six short completions across three processes. Step times exclude the audit. With audits included, the median over those completions was 3.46 seconds per generated token. A separate [eight-token run](v16/results/memo8.json) averaged 2.58 seconds per token, with 5.26 seconds for first-token computation. Each additional token took 520 read calls, down from 1,317 in v15.

[v17](v17/) cuts the two-token read count by another 39.7% from v16. Its eight-token replay used 3,560 reads and took 18.23 s overall, including audits after setup. First-token wall time for this run was 5.17 s. The custom accelerator is required for these timings. See the [stock Anvil comparison](v17/#standard-evm-control) for the much slower results on ordinary bytecode dispatch.

[v18](v18/) returns to unmodified Anvil. With a 12-page limit it used 47.9% fewer read calls and 34.25% less gas inside the projection routines than v15. The model steps took 46.46 s for arithmetic and 57.10 s for Japan across two generated tokens. The five-second target remains open for this backend.

[v19](v19/) compiles the same 979,501,056 projection coefficients into standard EVM code. Signed tiles reduced projection gas per decode step by 61.8% and calls by 8.8% across two tokens. The faster shape schedule uses more calls. An [eight-token uniform run](v19/results/uniform8.json) took 47.94 s after setup, including 12.77 s for the first token and an average of 5.03 s for each of the next seven, with audits included. That run required 7.49 GB of executable tiles. Sustained sub-five-second delivery remains open.

[v20](v20/) reduces executable projection data from 7.49 to 6.80 GB and the tile count from 478,272 to 320,640. On the same eight tokens, balanced averaged 4.71 seconds after the first token and used 8,960 total calls, down 30.13%. Shape averaged 3.82 seconds with 10,920 total calls. Wall time for all eight tokens was 44.09 and 37.07 seconds respectively. Both include audits and exclude setup. The separate HTTP batching option reduced POSTs but slowed down the eight-token replay.

[v21](v21/) published 1.42 GB in 11,825 local transaction inputs, recovered the exact checkpoint from mined data and replayed both prompts. Publication plus the inference contracts consumed 57.062 billion gas across the two local rehearsals. At 0.05 gwei this would be 2.85 ETH. Supplying verified pages directly to deployed contracts took 14.39–16.40 s per follow-up. Rebuilding a private v20 mirror from the recovered checkpoint took 27.03 s to set up and 4.17–4.39 s per follow-up. The latter still needs 6.80 GB of local execution state.

[v22](v22/) runs the complete token-ID generation loop in Solidity with zero weight bytes supplied by the caller. A single local eth_call processed six prompt positions and produced two tokens in 91.77–92.56 seconds. All 392 layer and KV records and four complete score arrays matched v20 by digest. This is a separate serial experiment with a 900 billion gas simulation ceiling and 7.003 GB of preloaded code and data. It trades speed and storage for a much smaller client. The code pages use private state installation. Mainnet deployment remains open.

[v23](v23/) reduces model page storage from 7.003 GB to 1.618 GB with exact dictionary lookup and corrections. Estimated page creation falls to 353.36 billion gas, or 17.67 ETH at a hypothetical 0.05 gwei. Standard Anvil matched both v22 short tests but used about twice the simulated gas. The optional custom revm backend matched the eight-token v20 sequence in 22.34 seconds in isolation, with an 8.71-second first prediction and 1.95-second mean for the next seven. The five-second follow-up result requires custom node software.

[v24](v24/) tests simulated 16-qubit states for lossless compression on 16,452 K2 weight blocks. At the illustrative 1 ETH budget, a dense matrix product state per block fits a bond cap of 11. Even the lowest observed middle rank was 84. Reversible basis changes also failed to give a useful exact representation in these tests. The v23 inference baseline stays unchanged.

[v25](v25/) rebuilds the checkpoint exactly with shared row and column predictions and independently readable corrections. The full layout reduces local page storage to 1.422 GB, an estimated 15.53 ETH at 0.05 gwei. Compressing only the input embeddings brings v23 down to 1.550 GB while preserving the eight-token test and its state and score digests on the custom interpreter. The hybrid averaged 3.60 seconds per output across that call. Standard Anvil still needed 69.16 seconds on a separate one-token test. The 1 ETH goal remains open.

[v26](v26/) tests binary matrix factors and paired powers of two. The latter uses 1.433 GB of model pages. It saves 7.51% of v25 hybrid storage and requires 2.38 times its simulated gas on the same one-token test. Stock Anvil needed 122.30 seconds. In a separate custom interpreter the eight-token replay matched v23 with a 12.85-second first prediction and 3.67 seconds per later token. The long run needed a higher private gas ceiling.

[v27](v27/) tests three learned generators under 89 MB. All failed to match any complete four-token continuation across 16 prompts. A separate learned distribution and lossless correction stream restored the original checkpoint in 1,414,569,055 bytes and matched all 64 output tokens. The estimated archive data cost is 15.45 ETH at 0.05 gwei. This is an offline archive experiment. The v25 and v26 EVM baselines remain unchanged.

[v28](v28/) tests a distilled student and four full-vocabulary alternatives. Packing reduced the small student’s median language gas by 70.1% with matching CPU and EVM outputs on all 264 tests. Its bounded numerical component passed all 4,160 in-range cases. The best language candidate matched K2 on only 20 of 119 four-token continuations. The original model remains the quality reference.

[v29](v29/) preserves the full K2 checkpoint and improves the v25 hybrid with per-matrix lookup tables and paired row reads. The same-node first prediction fell from 57.60 to 32.23 seconds, with 26.50% less simulated gas. Pages fell to 1.520 GB, an estimated 16.60 ETH at 0.05 gwei. The optional private interpreter averaged 1.84 seconds per later token after an 8.06-second first output on a separate eight-token test. All tested state and score digests matched the earlier implementation.

[v30](v30/) encodes rare values using shared exact differences. It saves 553 executable pages versus v29 and lowers simulated gas by 1.44–1.45% across three standard calls. The matched Anvil test took 44.48 seconds versus 40.94 seconds on v29. The smaller representation trades some measured latency for space.

[v31](v31/) tests 3D blocks, simulated qubit transforms and octrees. The best lossless CPU archive is 1,412,508,746 bytes. It recovered the full checkpoint and matched all 64 tested output tokens. Only 6,566 bytes of savings came from the tree. The simulated Hadamard transforms increased prefix length. The archive has no EVM decoder.

[v32](v32/) creates and checks all 61,614 model pages through ordinary local transactions. The first deployment used 328,795,422,924 gas across 20,543 transactions, equivalent to 16.44 ETH at a fixed 0.05 gwei. An alternate projection kernel and controller reused the same data in two transactions for another 3,601,896 gas. Inference still needs a very high private read limit. The sign-only experiment helps explain why the 1 ETH initial deployment target remains open.

[v33](v33/) runs short conversational turns over private HTTP `eth_call` with up to 128 processed positions. All five accelerated calls matched the CPU reference, including a recall failure. Presenting the same conversation as a reading question fixed that example and used 56% less simulated gas. Calls took 72–185 seconds on the test Mac. This uses preloaded state and a custom interpreter.

[v34](v34/) reuses earlier attention rows across private HTTP `eth_call` requests. One short continuation took 6.23 s with reuse and 28.53 s from scratch, with 76.47% less simulated gas. Five chat and recall replies matched CPU token digests. The largest model run reached 156 processed positions. Only the attention kernel and client were tested at 8,192. This requires a custom local node with an in-memory cache. Longer CPU conversations still showed errors when plans changed.

[v35](v35/) resumes a prediction on a second fresh stock Anvil process using only the compact attention cache carried by ordinary HTTP `eth_call`. The next token took 33.37 seconds and 42.41 billion simulated inner gas. KV uses 114,688 bytes per position. Both nodes still required preloaded model state and a raised gas limit.

[v36](v36/) reduces inner gas by 7.20% and 7.65% on the two v35 stock predictions and removes 10,502,220 bytes of position and catalog data. These are local measurements.

[v37](v37/) uses fixed temporary addresses and byte-scaled corrections to lower inner gas by 5.19% and 5.54% on the two stock v36 reads. The model data layout is unchanged.

[v38](v38/) uses all 2,048 lookup slots and 14-bit corrections. It saves 153 data pages and lowers stock inner gas by 0.59% and 0.63% compared with v37.

Start with the [v25 comparison](v25/) for executable storage and latency tradeoffs, the [v23 compact model](v23/) for the projection kernel, the [v22 contract and results](v22/) for the smallest client, the [v20 results and replay instructions](v20/) for standard EVM execution or [v17](v17/) for the customized interpreter. The [v15 reproduction guide](v15/REPLAY.md) explains checkpoint setup. The v20 and v17 paths use a host to orchestrate calls and maintain conversation state. The v22 path keeps history inside the call. These timings apply to a local fixture. They do not establish performance on public Ethereum providers or mainnet deployment costs.
