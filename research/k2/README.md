# K2 execution research

These are local, read-only experiments using the IFM K2-Horizon-0.9B checkpoint. CASP3R's public chat and deployed contracts are separate. The checkpoint is loaded into a private development state for the test.

| Experiment | Read calls for two tokens | First token | Second token |
| --- | ---: | ---: | ---: |
| [v15 on Anvil](v15/) | 6,610 | 45.69–54.41 s | 23.50–31.58 s |
| [v16 custom revm](v16/) | 1,824 | 5.50–5.78 s | 2.20–2.21 s |

For the same two short prompts, v16 used 72.4% fewer eth_call requests. Results include the prompt processing time after setup. The v16 row uses the grouped run with system SHA-256 on macOS. A separate eight-token run averaged 2.76 seconds per token after setup.

Start with the [v16 results and replay instructions](v16/). The [v15 reproduction guide](v15/REPLAY.md) explains checkpoint setup. Both paths use a host to orchestrate calls and maintain conversation state. These timings apply to a local fixture. They do not establish performance on public Ethereum providers or mainnet deployment costs.
