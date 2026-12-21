# K2 v20 • Exact coefficients, fewer reads

The fastest eight-token run on unmodified Anvil 1.8.5 used 6.80 GB of executable projection code, 10,920 eth_call requests and 37.07 seconds after setup. The [v19 uniform run](../v19/results/uniform8.json) used 7.49 GB, 12,824 calls and 47.94 seconds. For a tighter RPC budget, the balanced schedule reduced the count to 8,960 calls at 44.09 seconds. Both schedules beat the previous time on this replay.

## Local measurements

Each run processed the same six input positions including BOS and generated eight tokens by feeding back the previous prediction. The completion was “ Tokyo, located in the Kanto region”. All output IDs and all projection digests matched. First-token times include prompt processing. The next-token mean includes all seven remaining steps, including audits and feedback. Wall time excludes setup and preflight checks. Each configuration was timed once. Hardware load and heat can affect timings.

| Configuration | Setup | First token | Mean next token | Eight tokens | Total eth_call | Total HTTP POST |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [v19 uniform, shape](../v19/results/uniform8.json) | 25.02 s | 12.77 s | 5.03 s | 47.94 s | 12,824 | 12,824 |
| [v20 shape](results/shape8.json) | 20.76 s | 10.37 s | 3.82 s | 37.07 s | 10,920 | 10,920 |
| [v20 balanced](results/balanced8.json) | 21.80 s | 11.10 s | 4.71 s | 44.09 s | 8,960 | 8,960 |
| [v20 shape, batched HTTP](results/batch8.json) | 25.62 s | 14.99 s | 5.22 s | 51.53 s | 10,920 | 2,504 |

- **Shape** uses 2,002 reads for the first token and 1,274 for each subsequent token. Total calls dropped 14.85% and post-setup time dropped 22.67% from v19. The full eight-token average including prompt processing was 4.63 seconds.
- **Balanced** is the default. It combines more rows per read and groups small feature operations. It uses 2,002 initial reads and 994 per later token, a 30.13% reduction in total calls and an 8.03% reduction in time from v19. This is the option to use when minimizing calls while retaining roughly five seconds per later token.
- **HTTP batching** combines JSON-RPC messages and matches results by ID. Each member is still an individual eth_call. The eight-token run used 313 HTTP requests per step but took 51.53 s. Batching remains opt-in because of this slowdown. The [two short streaming tests](results/batch.json) used 626 HTTP requests each for 3,276 calls. Arithmetic returned a space followed by 45 in 18.63 s and Japan returned “ Tokyo,” in 18.82 s, including audits. Both matched the v15 CPU greedy IDs.
- The inference cap was 50 million gas per call. The cumulative gas measured inside the projection function for one follow-up token was 17.16 billion on shape and 17.05 billion on balanced, versus 18.10 billion previously. This excludes feature computations, transaction overhead and deployment. No ETH was spent.

## Where the savings come from

[The compiler](src/main.rs) factors each row of up to 192 coefficients into a two-byte unsigned multiplier, a common shift and a bias. For each signed original coefficient w scaled by 2^45, choose a shift s and bias B such that q = floor(w / 2^s) + B lies in [0, 65535]. Keep the remainder r = w mod 2^s whenever it is nonzero. The tile evaluates

~~~text
((sum(q * x) - B * sum(x)) << s) + sum(r * x)
~~~

The last sum visits only nonzero remainders. Negative coefficients use arithmetic right shift, giving a nonnegative remainder. All 979,501,056 projection coefficients were recovered exactly by parsing the emitted opcodes and comparing with the BF16 checkpoint. The compiler fails on a coefficient mismatch or out-of-range code size. Both lanes keep the v19 bounds and sign correction. Every projection still includes all rows and columns.

[The dispatcher](src/Tiles.sol) verifies code hashes against a Merkle path for each 64-row group. For 2,048- and 5,120-wide matrices the last tile processes the remaining 128 columns. It checks each STATICCALL result and unrolls the sixteen additions. [The manifest](results/layout.json) binds the new layout. The original and compiled roots differ. The offline coefficient audit establishes their correspondence.

| Projection representation | Code bytes | Tile accounts | Largest tile |
| --- | ---: | ---: | ---: |
| v19 uniform | 7,490,620,992 | 478,272 | 16,679 B |
| v19 signed | 6,861,961,849 | 478,272 | 15,707 B |
| v20 | 6,804,144,809 | 320,640 | 23,662 B |

This saves 9.16% of executable bytes and 32.96% of the accounts versus the v19 speed baseline. Compared with the smaller v19 signed format the byte saving is 0.84%. These are code payloads before account overhead. The much slower v18 representation still uses less storage at 1.96 GB.

The **stream** loader pipes verified tile programs directly into the temporary node during setup. It runs automatically when the compiled cache is missing. It needs the original checkpoint and avoids writing a separate 6.80 GB tile cache plus its hash directory. It leaves the same full code in the running node. The streamed short test measured 30.46 s setup including compilation. Cached timings exclude offline compilation.

## Scope and reproduction

This is a local execution experiment with IFM/K2-Horizon-0.9B. The harness provisions an ephemeral development chain with anvil_setCode, then uses ordinary read calls against a fixed block. It retains the v17 vector contracts, 28 layers, 197 projection matrices and full output head. The host supplies embeddings, tokenization, scaling, positional coefficients, KV history, proofs, orchestration and audits. No custom interpreter, GPU, mainnet deployment or public RPC is involved. Two prompts and an eight-token continuation test numerical regression over the tested inputs. Broader reasoning ability and long-context performance remain unmeasured.

Follow [v15 setup](../v15/REPLAY.md) through index generation with an absolute K2CACHE and the same active Python environment. Run in this directory with Python assertions enabled, Cargo, Foundry and solc 0.8.30. Keep adequate memory for the full transient node. The verifier alone needs only standard Python and the repo records. Always use a new run name.

~~~sh
python3 -B verify.py
(cd ../v15 && forge build && python -B index.py)
(cd ../v17 && forge build)
forge build
cargo build --locked --release
# Stream from the checkpoint without a persistent compiled cache.
python -Bu replay.py --stream --case both --schedule shape --batch --name my_short
# Optional cache for repeated use, followed by the code substitution test.
python -B tiles.py
python -B negative.py
python -Bu replay.py --case long --schedule shape --name my_shape8
python -Bu replay.py --case long --schedule balanced --name my_balanced8
python -Bu replay.py --case long --schedule shape --batch --name my_batch8
~~~

The runner tests paired integer projections against a scalar calculation at three widths and rejects damaged proofs. The separate [negative test](negative.py) changes the tile address, supplies an out-of-range activation and replaces a runtime with a different program that returns the same zeros on the probe input. Each must revert. Restoring the original code must restore the valid result.
