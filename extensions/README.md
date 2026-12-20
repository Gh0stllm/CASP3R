# CASP3R extensions

These modules add routes, facts and bounded computation around the older chat engine. Read the source for each route to see where text originates. An answer may come from an authored passage, a combination of stored fragments, or a deterministic calculation. A matching data digest alone establishes neither the size of a neural network nor the operations that a particular request ran.

| Release | What is here |
| --- | --- |
| v36 | The fact page body and its human-readable inputs. Each row contains a label, subject, verb and detail. Each term has flags and sparse pairs of weight and topic ID. The compiled page stores the text and weights. See the core release for Chat36.sol. |
| v37–v39 | The v39 directory includes coding guidance, a planner, a rule-based Solidity composer, routing, draft compilation and a pipeline. The composer accepts a bounded language. Generated drafts require independent review. |
| v40 | The agent integration reused the existing modules. Service and transport code is outside this release. |
| v41 | Reason41.sol plans a bounded set of tool calls. A client must supply tool descriptions, execute permitted calls and return results. |
| v42 | The parser, topic selection, arithmetic and reference programs, including a 150-topic Ethereum catalogue. The topic matcher is extracted from the client with the catalogue moved to a separate JSON file. |

JavaScript handles some input interpretation and route selection. Some Solidity programs run as creation code in a read-only Ethereum RPC simulation. This executes EVM instructions without publishing the program, prompt or answer in a transaction. The presence of a Solidity file here does not establish a permanent deployment.

## Rebuild the data offline

From this directory, run the following with Node.js. If the runtime lacks native Keccak-256, make the package `@noble/hashes` v2 available first.

```sh
node check.cjs
```

The check reconstructs the 23,489-byte v36 page from 56 records and 381 terms, compares it byte for byte with `v36/page.bin`, and hashes the runtime including its leading STOP byte. It also rebuilds the 37,818-byte Ethereum table and verifies the digest. It tests the 150 canonical single questions and 22,350 ordered pairs of distinct topics against the client matcher. These are round-trip tests of the catalogue, with no claim about accuracy on unseen questions.

`release.json` records the v36 and v39 addresses and runtime digests from the release artifacts. The v39 composer is split across two data contracts. The other entries identify creation bytecode before constructor arguments. The data test works offline and does not query Ethereum, recompile every program or replay any transaction.
