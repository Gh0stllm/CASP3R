# Read-only Ethereum demo

Use Node.js 24 and run the following from the repository root.

```sh
npm install --ignore-scripts --no-save ethers@6.16.0
node mainnet/ask.cjs "Write about rainbows in 1 paragraph."
node mainnet/ask.cjs "Explain rainbows as a pirate in 3 sentences"
```

The public client sends tokenized prompts to Ethereum PublicNode and retrieves the required weight pages by index from cas.arq.fyi. Do not enter secrets. To use the extracted GitHub release for the weight pages, set the directory as follows. The Ethereum calls still require internet access.

```sh
CASP3R_WEIGHTS=./v35 node mainnet/ask.cjs "Write about rainbows in 1 paragraph."
```

The client checks contract code and queries the mainnet gateway or its direct v36 target. It reads a recent block, so the result can change if the gateway changes. The output includes the block number, block hash, target and replies. The block hash identifies the state used by the simulation. This command has no wallet or transaction submission step.

The client uses the website's v36 read path, including the legacy lookup in [weights/auto.js](weights/auto.js) and the committed page reader in [weights/reader.js](weights/reader.js). [Lookup.sol](Lookup.sol) contains the lookup probe source. The demo bypasses later website features such as Code Studio and the v42 reference routes. To inspect the exact historical paid transaction offline, use the [audit](../audit/).
