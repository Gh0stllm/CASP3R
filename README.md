![CASP3R’s pixel art valley at dusk](art/valley.svg)

# CASP3R by GH0ST

[Chat](https://cas.arq.fyi/) · [Weight archive](https://github.com/Gh0stllm/CASP3R/releases) · [Architecture and transaction audit](audit/) · [Extensions](extensions/) · [Local K2 execution research](research/k2/)

CASP3R is an experimental question-answering system for Ethereum. It combines learned routing, shared weights, token decoders, authored text and specialist programs. The route a prompt takes determines how its answer is produced.

## Try it locally

With Node.js 20 or later, run a conversation on your CPU. The [v35 checkpoint](local/) is included. You can disconnect from the internet after cloning.

```sh
git clone https://github.com/Gh0stllm/CASP3R.git
cd CASP3R
node local/chat.cjs "My name is Ada" "What is my name?"
node local/chat.cjs --json "What is Ethereum?"
node local/test.cjs
```

This path runs the v35 dialogue model. The deployed system also has a legacy fallback and later extensions. To reproduce the paid rainbow answer, use the audit below.

## Ask the contracts

The [read-only client](mainnet/) runs the v36 path, including legacy lookups. It sends the tokenized question to Ethereum PublicNode. No wallet or payment is required.

```sh
npm install --ignore-scripts --no-save ethers@6.16.0
node mainnet/ask.cjs "Write about rainbows in 1 paragraph."
```

## Reproduce a real Ethereum answer

A user asked [“Write about rainbows in 1 paragraph.”](https://etherscan.io/tx/0xb124538500b8c4d3811bbcac036753eb633ef2acb9abbfc64d5ec9d930328c9d#eventlog) The transaction reached the v22 decoder through v36. The decoder scored and selected **30 stored text fragments**. The resulting 491 bytes match a paragraph in the training material. The decoder test can recover that sequence from its inputs and weights without being given the answer order.

Use Node.js 24.22.1 or a recent Node.js 24 build. If your runtime lacks native Keccak-256, install the optional hash implementation with `npm install --ignore-scripts --no-save @noble/hashes@2`.

```sh
node audit/verify.cjs --fragments
node extensions/check.cjs
```

Both commands run offline. The first checks the saved proofs and compares the reconstructed response against four event logs. The second rebuilds the v36 and Ethereum data tables and checks topic selection.

To compare with Ethereum through a public RPC, run `node audit/verify.cjs --chain`. This also repeats a separate simulation of “Explain rainbows as a pirate in 3 sentences”. In [the recorded test](audit/data/pirate.json), CASP3R missed the pirate style, gave four sentences and reversed the colour order. The [audit](audit/) explains what each check covers and where the model failed.

## Verify the weight archive

Download **CASP3R-v35-weights.zip** from [Releases](https://github.com/Gh0stllm/CASP3R/releases) into the repository root. The ZIP includes the manifest and all 1,589 files it lists. Check its SHA-256 before extracting.

```sh
echo "d7e4df03a3bd7ca5f4fea388bedd6537414ccbe8aaec39ea6b37f658a12f1d03  CASP3R-v35-weights.zip" | shasum -a 256 -c -
unzip -q CASP3R-v35-weights.zip
node audit/verify.cjs --all ./v35
```

The verifier checks file sizes and digests, validates 215 runtime hashes and rebuilds the expert, wide and prior Merkle roots from 2,544,516 rows. To read the same files from the [public mirror](https://cas.arq.fyi/weights/v35/manifest.json), omit `./v35`. This downloads about 311 MB in many separate requests.

### What the “10B” label counts

The original count measures **expanded positions with shared values**. A 68-byte expert row contains 136 four-bit selectors into a shared codebook. Each selector chooses a 64-position vector for its class.

| Component | Calculation | Expanded positions |
| --- | --- | ---: |
| Expert bank | 1,141,186 × 136 × 64 | 9,932,882,944 |
| Older base and output head | (1,048,576 + 128) × 64 | 67,117,056 |
| Total | | 10,000,000,000 |

Describing this as ten billion independently trained parameters would overstate the model. A request activates only selected paths. Matching the roots verifies the committed data. It cannot establish how much computation ran for a particular answer.

### Where the work happens

- **Lazy inscription.** The weight archive lives off-chain. The client fetches selected pages and supplies rows with proofs to the contracts. Paid transactions leave the supplied data in Ethereum history. Reusing rows from contract storage requires an explicit pin operation.
- **Free chat.** An RPC node runs EVM code through `eth_call`. No transaction is recorded. The client also handles input preparation and some routing.
- **Paid chat.** Ethereum executes the submitted contract call and records its logs. The [Solidity sources](contracts/) and [v36 through v42 modules](extensions/) show the roles of the different components. Some later programs run only in simulations.

## Rebuild the core contracts

```sh
npm install --ignore-scripts --no-save solc@0.8.30 @openzeppelin/contracts@5.4.0 @noble/hashes@2 ethers@6.16.0
node tools/verify-contracts.cjs
```

The [build script](tools/verify-contracts.cjs) checks eight creation binaries and the v36 initialization payload against release digests. The checks do not cover every extension. This repository contains inference artifacts, selected source modules and verification tools. Training infrastructure and the hosted service are outside its scope.

Existing file-level license notices apply to their respective files. No additional repository-wide license is granted here.
