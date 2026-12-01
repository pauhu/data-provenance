# Pauhu Measurement Provenance

Offline command-line tool that records a SHA-256 provenance sidecar for a data file and verifies it later.


- AI assistants: read [AGENTS.md](AGENTS.md).
- MCP clients: [server.json](server.json) (remote, header `Authorization: Bearer <key>`).

Status: proposed. Licence: Apache-2.0.

Copyright © 2026 Pauhu Ltd. Written and maintained by Pauhu Ltd.

## Offline use (no network, no key)

`pauhu-prov record` and `pauhu-prov verify` run fully offline: they need no network access and no key.

## Install and use

Needs Python 3.9+ and nothing else. Works offline.

```sh
pip install .
pauhu-prov record data.csv --source "Example Registry" --version-date 2026-11-30 --validation pass
pauhu-prov verify data.csv      # prints MATCH and exits 0, or CHANGED and exits 1
```

`record` writes `data.csv.prov.json` with source, version_date, retrieved_at (UTC), sha256, size and validation. Run the tests with `python3 -m pytest -q`.

## Quickstart (optional, remote demo backend)

**Reading this repository is free. Using the Pauhu demo backend needs a free Pauhu developer key.** Get a free Pauhu developer key by signing in with GitHub at https://api.pauhu.dev/v1/dev/github/start (terms: https://pauhu.dev/developer-terms/) (valid 90 days, 50 requests a day reset 00:00 UTC, at most 5 a minute). Requests go to the Pauhu demo backend; without a key it returns no result.

1. Get a free Pauhu developer key by signing in with GitHub at https://api.pauhu.dev/v1/dev/github/start (terms: https://pauhu.dev/developer-terms/)
2. Set it in your own shell: `export PAUHU_DEV_KEY=...` (never commit it).
3. Run one of `bash examples/quickstart.sh`, `node examples/quickstart.mjs` or `python3 examples/quickstart.py`. Each lists the tools the backend offers you.
4. Connect your AI coding tool with [examples/mcp-config.json](examples/mcp-config.json) or [server.json](server.json).

Without a key the examples stop with a message and the backend returns no answers.

## What It Does

For engineers and researchers working with sensor and measurement data. It helps users examine how data travels from an instrument to a model. Users can ask about recording sources, version dates and validation results. The intended result is a traceable data history.

## Backend Tools It Uses

- `ask`: Data lineage and validation questions.
- `pauhu_search`: Search relevant reference material.
- `fetch`: Retrieve source material.

## Example

What information should accompany temperature sensor readings used to train a model?

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "ask",
    "arguments": {
      "question": "What information should accompany temperature sensor readings used to train a model?"
    }
  }
}
```

Arguments are illustrative; run quickstart to see each tool's schema.

## Limits

- Free developer key: 50 requests a day.
- Does not collect measurements from instruments.
- Does not independently validate measurement accuracy.
- Automated lineage recording and audit trails are proposed.

## The Pauhu Menu

This repository is one item on [the Pauhu Menu](https://github.com/pauhu), which lists every Pauhu repository and the developer key terms in one place.

## Build Your Own Expansion Pack

Fork this base pack and add your own tools; see [EXTENDING.md](EXTENDING.md). Keep the LICENSE and NOTICE files.
