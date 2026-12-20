# CASP3R v35 on a CPU

Run the original v35 JavaScript inference path offline with Node.js 20 or later. All required weights and token tables for this path are in `checkpoint/`. No packages, Ethereum connection, wallet or GPU are required.

From the repository root, run these commands.

```sh
node local/chat.cjs "What is Ethereum?"
node local/chat.cjs --json "My name is Demo" "What is my name?"
node local/chat.cjs
node local/test.cjs
```

With no arguments, enter one message per line and press Ctrl+D to finish. Quoted arguments form successive turns in a single conversation. Each new process starts empty. With `--json`, each line includes the route, answer and memory. The four memory entries are the nickname, last short result, packed topic and style, and previous decoder topic.

## Scope

The router selects a specialist or a topic in the word graph. On a branch, `sentence35` in [engine.cjs](engine.cjs) adds the style and previous-state scores and chooses the highest scoring token. Many states have only one possible next token. The 255 topics and four styles yield 960 distinct base replies before personalization. Specialists can produce additional outputs. The model can reproduce memorized sentences and make mistakes.

This CPU reference omits the Ethereum runtime, the Merkle-backed legacy fallback and later releases. For instance, the v35 browser export asks for more facts on the rainbow prompt, while the historical paid transaction reached a separate decoder. Use the transaction audit to study that path.

## Checkpoint and tests

The checkpoint separates the v35 browser export into a word graph, routing tables, dialogue parameters and specialist weights. The inference functions use those tables directly. The tests check multi-turn memory, arithmetic and a fingerprint of all 1,020 topic and style pairs. During packaging, the local port matched the original answer, route and memory on 353 recorded turns. These checks measure implementation agreement. They do not establish factual accuracy.

The input limit is 128 ASCII tokens of up to 15 characters each and 1,024 characters overall. The broad topic scorer reads up to 24 tokens.
