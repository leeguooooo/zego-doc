---
name: zego-doc
description: Query and summarize ZEGO documentation via the doc-ai MCP endpoint. Use when the user mentions "Zego 文档", "Zego MCP", ZEGO SDK/API usage, token or signature generation, or needs examples and error explanations from ZEGO docs.
---

# Zego Doc

## Overview

Use the ZEGO doc-ai MCP endpoint to discover products/platforms, search datasets, and return doc links or examples. Use `scripts/zego_mcp.py` for MCP calls; no `config.toml` changes are required.

## Quick start

- List tools:
  `python3 ~/.codex/skills/zego-doc/scripts/zego_mcp.py --method tools/list --pretty`
- List products and datasets:
  `python3 ~/.codex/skills/zego-doc/scripts/zego_mcp.py --method tools/call --tool get_zego_product_datasets --pretty --result-only`
- Search docs (replace dataset IDs and query):
  `python3 ~/.codex/skills/zego-doc/scripts/zego_mcp.py --method tools/call --tool search_zego_docs --arguments '{"query":"错误码 1003","dataset_ids":["<dataset_id>"]}' --pretty --result-only`

## Workflow

1. Identify the product and platform from the user request. If missing, ask a brief follow-up.
2. Call `get_zego_product_datasets` to find dataset IDs that match the product/platform.
3. If the platform is unclear, call `get_platforms_by_product` and ask the user to choose an index.
4. Call `search_zego_docs` with `query` and `dataset_ids`. Summarize the result and cite links.
5. If a user asks for doc links, call `get_doc_links`.
6. For token/signature topics, call `get_token_generate_doc` or `get_server_signature_doc` with the requested language.

## Notes

- `search_zego_docs` requires `dataset_ids` in lowercase alphanumeric format; use IDs from `get_zego_product_datasets`.
- MCP replies are `text/event-stream`; the script handles session IDs and SSE parsing.
- The tool result is often a JSON string; parse it before summarizing if needed.

## Scripts

- `scripts/zego_mcp.py` is a minimal MCP client for `https://doc-ai.zego.im/mcp/`.
- Examples:
  - Initialize + list tools:
    `python3 ~/.codex/skills/zego-doc/scripts/zego_mcp.py --method tools/list --pretty`
  - Call a tool:
    `python3 ~/.codex/skills/zego-doc/scripts/zego_mcp.py --method tools/call --tool get_zego_product_datasets --pretty --result-only`
