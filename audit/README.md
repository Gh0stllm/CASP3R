# CASP3R | Reproducing the rainbow answer

A read-only audit of one historical Ethereum transaction and one separate simulation. All files in this kit are for inspection. No wallet, key, signature or paid transaction is required.

## Finding

The paid prompt was “Write about rainbows in 1 paragraph.” A trained decoder chose 30 stored phrases in sequence. The 491-byte paragraph already existed in the training material. The sequence can be recovered from the decoder weights and the prompt without supplying the expected answer or any token order. For this particular prompt, the older bank's hint had no effect on the selected fragments in our independent decoder test.

The proposed test “Explain rainbows as a pirate in 3 sentences” produced four ordinary sentences. It also reversed the red and violet edges of a primary rainbow. The complete result and input are in `data/pirate.json`. We ran this with `eth_call` against v36 at block 26,672,618. The block hash there is a reference for the simulation, not a transaction ID. The two prompts used different paths. We make no claim that the v22 decoder generated the second answer.

## Run the tests

Use Node.js 24.22.1 with native Keccak-256, as tested here. If your Node build lacks that digest, the script can use the optional package `@noble/hashes` version 2. No package installation is needed on a build with native support.

```sh
node verify.cjs --fragments
node verify.cjs --chain
node verify.cjs --all
```

- The first command runs offline. It parses the captured calldata, checks every supplied Merkle path against the pinned manifest, recomputes the legacy decoder scores and prints the selected phrases. It compares the assembled bytes with all four reply logs. The reference decoder has no embedded answer sequence.
- The second checks the original transaction, successful receipt, canonical block, logs, dictionary, decoder and on-chain commitments through Ethereum JSON-RPC. It repeats the pirate call at a recent block and compares the result with the saved response. To repeat at the original height, append `--historical` and use an archive node. Set `ETH_RPC` to select a provider. The default is Ethereum PublicNode. This is an RPC check, not an independent consensus client or an instruction trace.
- The last command reads about 311 MB from [the public v35 archive](https://cas.arq.fyi/weights/v35/manifest.json), without writing the downloads to disk. To use a local copy, run `node verify.cjs --all /path/to/v35` with the directory containing manifest.json. The full rebuild in checks.txt used the local release copy. The public manifest and sample pages were checked separately. The large weight archive is linked, not bundled.

The script reads data from fixed paths, verifies all file sizes and SHA-256 digests, checks the 215 model runtime hashes, and rebuilds each tree from rows before comparing its supplied page proofs. The digest for the pinned manifest is `eaec6d5ef80f4f1b93df748c6d7712df1c4196f4b50969176b8c3346fdd1a6ac`. If a future release changes the manifest, use the matching archive.

## What ran

[Paid First Light transaction](https://etherscan.io/tx/0xb124538500b8c4d3811bbcac036753eb633ef2acb9abbfc64d5ec9d930328c9d#eventlog) in block 26,672,493 used 1,102,320 gas and 6,916 input bytes. The receipt contains the same answer in successive frames emitted by v22, v25, v29 and v36. The script checks the supplied indices by their Merkle paths. It does not derive the v25 gate output independently or enumerate every internal call.

| Component | Role |
| --- | --- |
| FirstLight.ask and Chat36.legacy | Accept the public question, isolate its thread and forward the tokenized input and proofs. |
| UltraSeries, release 29 | Try specialist routes and pass through to the earlier model when needed. |
| Ultra25.choose | Select a shard and one expert. Score 136 candidate 64-dimensional prototypes by Hamming distance, with threshold and margin checks. The paid packet authenticates expert 1,092,285. The pirate call authenticates 1,127,947. |
| Ultra22.one and Fast17.predict | The fallback requests one prediction hint. The paid packet also contains eight wide rows and one prior row. |
| Ultra22.hidden, head, decode, answer | Form a 64-dimensional signed context and combine it with the preceding token and the current position. Select one of ten groups then one of 32 entries. Copy that token’s bytes from a separate dictionary. Repeat to the stop token. |

The [core Solidity sources](../contracts) include the release build of UltraSeries.sol. An earlier standalone audit bundle included a different packing variant of this file. [The build check](../tools/verify-contracts.cjs) compares eight compiled creation binaries with recorded digests. The wrapper imports OpenZeppelin. The reference implementation in decoder.cjs isolates the v22 text stage. For the paid question, the recognized keys were “rainbows” and the numeric placeholder “#”. All 128 possible hint values and a control with the hint term removed led to the same answer. That result applies to this prompt only.

The [dictionary](https://etherscan.io/address/0x43494e93ae34aa055a94d5796d01a6b95601fccb#code) and [decoder](https://etherscan.io/address/0x2b5fdd3f810b72a4e5dd84c7ba02543b08815578#code) are separate from the three trees. Their deployed runtime bytes consist of a zero byte followed by the enclosed dictionary.bin and winner.bin payloads, respectively.

## Accounting for the 10B label

The original count expands 1,141,186 expert rows × 136 classes × 64 positions = 9,932,882,944. It adds (1,048,576 + 128) × 64 = 67,117,056 ternary positions from the older base and output head. The sum is 10,000,000,000 **expanded positions**. Many reuse the same values. This is not an independent trainable parameter count or a count of operations per answer.

Each 68-byte expert row carries 136 four-bit selectors. Each class has 16 possible 64-bit vectors in a shared 17,408-byte codebook. The eight shards are interleaved by row number. The separate prior tree falls outside this count. Dividing the archive's total bytes by ten billion therefore mixes two different scopes.

| Tree | Rows | Raw bytes | Packed bytes |
| --- | ---: | ---: | ---: |
| Expert | 1,141,186 | 77,600,648 | 56,411,253 |
| Wide | 262,144 | 16,777,216 | 8,355,931 |
| Prior | 1,141,186 | 289,901,027 | 242,768,417 |
| Total | 2,544,516 | 384,278,891 | 307,535,601 |

The expert commitment is embedded in [v25](https://etherscan.io/address/0x6249379928be0dfc6f8be66de8918889c633b835#code). The wide and prior roots are exposed by [v17](https://etherscan.io/address/0xee088488d1e8f5ea5a6386ab0104a880b6ce40c1#code). Row values are hashed with Ethereum Keccak-256. Missing leaves hash one zero byte. Internal nodes hash the ordered left and right digests together. Matching roots show that the archived rows fit the commitments. They establish neither original writing nor an independent parameter count.

The data supplied in a paid transaction can be read from its input history. Persistently caching a row for reuse by contracts requires a separate pin operation. Ordinary chat traffic does not automatically populate the entire weight bank.
