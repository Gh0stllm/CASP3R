# K2 execution research

This directory contains experiments with the IFM K2-Horizon-0.9B checkpoint on local Ethereum development nodes. The public CASP3R chat and deployed contracts are separate systems. No K2 mainnet deployment is claimed.

- [v15 read-only baseline](v15/) includes the Solidity kernels, local driver, two short prompts and recorded outputs. [Reproduction steps](v15/REPLAY.md) explain how to fetch the original model and rebuild the index.

## Next benchmark

v16 targets fewer JSON-RPC requests and less than five seconds per generated token. Compare the same inputs, separate initialization from prompt and subsequent-token timing, and require matching projection digests. Any custom execution backend must be identified separately from stock Anvil.
