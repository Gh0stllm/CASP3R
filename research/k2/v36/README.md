# K2 v36 · Lower gas for the same calculations

Local research on the [v35](../v35/) K2-Horizon-0.9B checkpoint. CASP3R production is unchanged. No wallet, public RPC, live deployment or ETH was used.

## Measurements

| Test | v35 inner gas | v36 inner gas | Reduction |
| --- | ---: | ---: | ---: |
| Stock Anvil, six input IDs | 126,901,832,019 | 117,769,663,462 | 7.20% |
| Stock Anvil, one new position on fresh node | 42,407,171,430 | 39,164,981,598 | 7.65% |
| Accelerated replay, two turns combined | 2,794,886,900,779 | 2,593,055,064,513 | 7.22% |

[Stock Anvil](results/stock.json) produced IDs 31028 and 13 in 95.20 and 33.57 seconds. The second node rejected a damaged prefix. State, continuation and logits digests match [v35](../v35/results/stock.json). The [optional accelerator](results/fast.json) matched the stock inner gas exactly on both requests.

[Dialogue](results/dialogue.json) reproduced the CPU reference's 35 generated tokens by digest. All six calls match v35 at the state, continuation and logits boundaries. These tests cover one short dialogue and a two-token control. They cannot establish equivalence on every prompt.

Gas is measured inside the controller. It excludes host work, transaction overhead and final ABI output. Timing includes the loopback request and decoding, excluding model preparation. Stock and accelerated runs overlapped on this host, so timing differences are inconclusive.

## What changed

* [kernel.py](kernel.py) checks the pinned v30 Span runtime and replaces the projection loop at 0xa5f. Eight inputs, the output base and a mask stay on the EVM stack across rows. Each packed word serves two rows. The same signed coefficients are multiplied and added in the same order. Fixed branch destinations are preserved with unreachable padding. The 8-row strip drops from 2,610 to 2,327 gas and the 32-row strip from 9,332 to 8,567. [15 full-buffer comparisons](results/compare.json) cover three widths and five input cases.
* [fixture36.py](fixture36.py) encodes one copy of each duplicated sine and cosine half. Each of the 64 distinct slots uses a sign, a seven-bit shift and a 24-bit magnitude. Encoding rejects any nonzero discarded bit. [Hybrid](src/Hybrid.sol) verifies the page hash before restoring the signed Q64 values. [Rows](test/Rows.sol) compared digests over EVM-decoded bytes on all 87 slabs against [all 8,192 v35 positions](results/rows.json), including final slab padding.
* Preloaded page data drops from 1,519,339,911 to 1,508,837,691 bytes (62,129 to 61,669 pages). Learned weight bytes stay fixed. Scaling the [v32 rehearsal](../v32/results/deployment.json) by page size gives roughly 329.25 billion gas, down from 331.54 billion. This estimate excludes a new public address layout and needs a fresh deployment rehearsal.

## Reproduction

Use the [v35 prerequisites](../v35/README.md) including its compiled Hybrid, the v34 Vector, v30 Span and v25 Reader, a pinned K2CACHE and Solidity 0.8.30. Run from this directory. Saved results can be checked independently with just Python and the repository.

~~~sh
python3 -B verify.py
forge build
python3 -Bu compare.py
python3 -Bu rows.py
python3 -Bu stock36.py
export CARGO_TARGET_DIR="$K2CACHE/target36"
cargo build --release --locked
python3 -Bu accelerated36.py
python3 -B verify.py
~~~

Stock Anvil on loopback uses anvil_setCode at synthetic addresses and a 900 billion gas call ceiling. The optional revm accelerator replaces projection execution with a local hook and charges modeled gas. Its results do not establish public provider feasibility. The portable KV cache still travels with the client. Full chat quality, long-context equivalence and production latency require broader evaluation.
