# K2 v17 • Packing local Ethereum read calls

An experimental Solidity wrapper runs multiple verified projections or features per request. The first pilot used the same 500 million gas ceiling per eth_call as v16. The two-token workload fell from 1,824 to 1,240 requests, with fewer opportunities to run independent work in parallel. The first pilot took 10.45 and 11.15 seconds, so a lower call count alone did not reach the latency target.

This is a private development state with local weights. No mainnet installation is implied. See [v15](../v15/REPLAY.md) for the pinned checkpoint, tokenizer and build prerequisites. Run with assertions enabled in this directory after setting K2CACHE and preparing the v15 index.

```sh
(cd ../v15 && forge build && python -B index.py)
forge build
python -Bu run.py --engine anvil --case math --name local
```

The optional custom interpreter reuses the [v16 engine](../v16/) with a per-call scratch reset for nested projection calls. Compile from this directory with a dedicated Cargo target. The Anvil route works independently of the Rust accelerator.

```sh
cargo build --release --locked
cargo test --release --locked
RAYON_NUM_THREADS=9 MEMO_PAGES=1 python -Bu run.py --engine fast --name speed
```
