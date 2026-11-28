# Agents

The two ElevenLabs voice agents that power DukaanAI. These files are a **version-controlled record** of what is configured in the ElevenLabs workspace; the live agents run in ElevenLabs' cloud, not from this folder.

| File | Agent | Audience |
| --- | --- | --- |
| [`retailer.json`](retailer.json) | DukaanAI - Retailer Agent | Kirana store owners |
| [`supplier.json`](supplier.json) | DukaanAI - Supplier Agent | Wholesale distributors |

## Layout

- `retailer.json`, `supplier.json`: agent settings (first message, LLM, voice, ASR/TTS, and the list of tools).
- `prompts/`: each agent's system prompt in plain Markdown, so changes show up cleanly in diffs.
- `tools/`: one JSON file per webhook tool. Each describes the HTTP call the agent makes to the backend.

## How a tool call works

1. The user speaks or types in the widget on the frontend.
2. The agent's LLM decides a tool is needed, for example `search_suppliers` with `query = "Parle-G"`.
3. ElevenLabs sends the HTTP request described in `tools/search_suppliers.json` to the backend.
4. The backend's JSON response goes back to the LLM, which answers in natural language.

The `{item_id}` and `{request_id}` placeholders in tool URLs are filled from path parameters the LLM supplies. Values marked `constant_value` (for example `retailer_id: 1`) are fixed by the tool and never chosen by the LLM.

## Tools

**Retailer agent**

| Tool | Method and path | Purpose |
| --- | --- | --- |
| `get_low_stock_items` | `GET /api/retailer/inventory/low-stock` | What is running low |
| `get_store_inventory` | `GET /api/retailer/inventory` | Full stock list |
| `search_suppliers` | `GET /api/retailer/suppliers/search` | Compare supplier prices, MOQs and packaging |
| `request_quote` | `POST /api/retailer/quote-requests` | Ask suppliers for a quote |
| `get_received_quotes` | `GET /api/retailer/quotes` | Read quotes suppliers sent back |

**Supplier agent**

| Tool | Method and path | Purpose |
| --- | --- | --- |
| `get_supplier_catalog` | `GET /api/supplier/catalog` | Catalog, prices and stock |
| `update_catalog_item` | `PATCH /api/supplier/catalog/{item_id}` | Change price, stock or MOQ |
| `get_quote_requests` | `GET /api/supplier/quote-requests` | Incoming retailer requests |
| `submit_quote` | `POST /api/supplier/quote-requests/{request_id}/quote` | Reply with a price |

## Recreating the agents

In the ElevenLabs dashboard (or through the [ElevenLabs MCP server](../README.md#connect-github-copilot-to-elevenlabs-mcp)):

1. Create an agent and paste in the prompt from `prompts/` plus the settings from the agent JSON.
2. For each file in `tools/`, create a **Webhook** tool with the same name, description, method, URL and parameters.
3. Attach the tools listed in the agent JSON, then publish.
4. If you deploy the backend somewhere else, change the base URL in every tool.

The `agent_id` and `tool_id` values belong to the original workspace. A new workspace generates its own, so update `AGENTS` in `frontend/index.html` after recreating the agents.

## Scope and rules

- **Retailer:** discovery, price comparison and quote requests only. No checkout, payment or order finalisation.
- **Supplier:** catalog and quote responses only. No payments or billing.
- Both agents are told never to invent stock, prices or quotes, and to read everything from the tools.
