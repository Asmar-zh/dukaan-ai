# DukaanAI

Voice assistants for India's kirana supply chain. A **retailer** (kirana store owner) and a **supplier** (wholesale distributor) each get their own ElevenLabs voice agent, and both agents read and write the same backend. A store owner can ask *"what's running low?"*, compare wholesale prices and request a quote by voice. The supplier hears the request and replies with a price, also by voice.

- **Live app:** https://dukaan-ai-self.vercel.app
- **API:** https://dukaan-ai-backend.vercel.app (interactive docs at [`/docs`](https://dukaan-ai-backend.vercel.app/docs))

> This is a demo with seeded sample data (one store, two suppliers, 20 grocery products). It is not a production system. See [Known limitations](#known-limitations).

## Architecture

```mermaid
flowchart LR
    subgraph Browser["Browser: frontend/index.html (Vercel)"]
        UI["Role switcher + dashboards"]
        W["ElevenLabs voice widget"]
    end

    subgraph EL["ElevenLabs Agents (cloud)"]
        RA["Retailer agent<br/>5 tools"]
        SA["Supplier agent<br/>4 tools"]
    end

    subgraph API["backend/ FastAPI (Vercel)"]
        R["/api/retailer/*"]
        S["/api/supplier/*"]
        DB[("SQLite")]
    end

    UI -- "fetch JSON" --> API
    W -- "voice / text" --> RA
    W -- "voice / text" --> SA
    RA -- "webhook tools (HTTPS)" --> R
    SA -- "webhook tools (HTTPS)" --> S
    R --- DB
    S --- DB
```

Three pieces work together:

| Piece | Where it runs | What it does |
| --- | --- | --- |
| [`frontend/`](frontend) | Vercel (static) | Dashboards for each role, plus the ElevenLabs widget bound to that role's agent |
| [`agents/`](agents) | ElevenLabs cloud | Speech recognition, the LLM, the voice, and the **webhook tools** that call the backend |
| [`backend/`](backend) | Vercel (Python) | FastAPI service holding inventory, supplier catalogs and quotes |

The dashboards and the voice agents both talk to the same API, so a quote requested by voice shows up in the supplier's dashboard, and the reverse.

### End-to-end example

1. The retailer says *"Compare Parle-G prices for 50 packets."*
2. The Retailer agent calls `search_suppliers` → `GET /api/retailer/suppliers/search?query=Parle-G&quantity=50`.
3. The backend returns both suppliers, cheapest first, with MOQ and whether each can fulfil 50.
4. The agent reads the comparison aloud. When the retailer confirms, it calls `request_quote` → `POST /api/retailer/quote-requests`.
5. The supplier opens the Supplier view (or asks the Supplier agent *"show quote requests"*) and replies: `submit_quote` → `POST /api/supplier/quote-requests/{id}/quote`.
6. The retailer asks *"any quotes?"* and the Retailer agent calls `get_received_quotes`.

## Repository layout

```
dukaan-ai/
├── backend/            FastAPI app (main.py, models.py, database.py, seed.py) and tests
│   └── tests/          pytest suite, run on a throwaway database
├── agents/             ElevenLabs agent prompts, settings and webhook tool definitions
│   ├── prompts/
│   └── tools/
├── frontend/           Static single-page app (index.html)
└── .github/workflows/  CI: backend tests + agent config validation
```

## API reference

Interactive docs are served at `/docs` (Swagger UI). IDs default to `1` (the seeded store and the first supplier).

**Retailer**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/retailer/inventory` | Full inventory with a low-stock flag |
| GET | `/api/retailer/inventory/low-stock` | Items at or below their reorder threshold |
| GET | `/api/retailer/suppliers/search?query=&quantity=` | Suppliers for a product, cheapest first, with `can_fulfill_quantity` |
| POST | `/api/retailer/quote-requests` | Create a quote request (optionally to one supplier) |
| GET | `/api/retailer/quotes` | Quotes suppliers have sent back |

**Supplier**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/supplier/catalog` | Supplier's catalog with price, stock, MOQ and packaging |
| PATCH | `/api/supplier/catalog/{item_id}` | Update price, stock or MOQ |
| GET | `/api/supplier/quote-requests` | Requests addressed to this supplier or open to all |
| POST | `/api/supplier/quote-requests/{request_id}/quote` | Submit a quote (marks the request `RESPONDED`) |

## Run locally

Requires Python 3.9+.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed.py                 # create and seed dukaan.db
uvicorn main:app --reload      # http://127.0.0.1:8000  (docs at /docs)
```

The app also seeds itself on startup if the database is empty, so `python seed.py` is optional. Note that `seed.py` **drops and recreates** all tables.

To use the frontend against your local API, change `API` at the top of the script in [`frontend/index.html`](frontend/index.html) to `http://127.0.0.1:8000`, then open the file in a browser. The voice widget still talks to the ElevenLabs cloud agents, which call the **deployed** backend (see [Agents](agents/README.md) to point them elsewhere, for example through an ngrok tunnel).

### Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -q
```

Tests set `DATABASE_URL` to a temporary file, so they never touch your local `dukaan.db`.

## Deploy to Vercel

Both parts are separate Vercel projects. The [Vercel CLI](https://vercel.com/docs/cli) is the quickest route:

```bash
npm install -g vercel && vercel login

cd backend  && vercel deploy --prod --name dukaan-ai-backend
cd ../frontend && vercel deploy --prod --name dukaan-ai
```

On Vercel the backend sets its SQLite path to `/tmp` (the only writable location) and seeds itself on cold start. `.vercelignore` keeps the virtualenv and local database out of the upload.

## Connect GitHub Copilot to ElevenLabs (MCP)

The agents in this repo were created and wired up through the hosted ElevenLabs MCP server, driven from GitHub Copilot in VS Code. To do the same, add this entry to `~/.copilot/mcp-config.json` (create the file if needed):

```json
{
  "mcpServers": {
    "elevenlabs": {
      "type": "http",
      "url": "https://api.elevenlabs.io/v1/mcp",
      "tools": ["*"]
    }
  }
}
```

Sign in with ElevenLabs when VS Code prompts (OAuth). No API key goes in the file. Copilot can then list, create and edit agents and tools, read conversation logs, and publish agent versions.

The older local `elevenlabs-mcp` package that used an `ELEVENLABS_API_KEY` is deprecated in favour of this hosted server.

Some ElevenLabs MCP tools (the `creative_*` speech, image and video generators) spend credits. Reading data, such as listing agents or conversations, is free.

## Known limitations

- **Data is not persistent on Vercel.** The SQLite file lives in `/tmp`, which resets when the serverless instance restarts and can differ between instances. Use a hosted database (for example Postgres on Neon) before relying on stored quotes.
- **No authentication.** The API and the agent tools are public, and anyone with the URL can change demo prices. Add an API key header (ElevenLabs tools support secret headers) before using real data.
- **Fixed identities.** The tools hard-code `retailer_id = 1` and `supplier_id = 1`, so every conversation acts as "Sharma Kirana Store" or "ABC Distributors". There are no accounts or per-user data.
- **Supplier agent not yet exercised in a live conversation.** Its four tools are covered by API tests, but only the Retailer agent has been confirmed end to end in a real conversation.
- **No order or payment flow.** By design, the platform covers discovery, price comparison and quotes only.

## Roadmap

- Persistent database and migrations
- Authentication and per-user retailer and supplier accounts
- Hindi and Hinglish voice support
- Order and payment handoff after an accepted quote
- Scripted provisioning of the ElevenLabs agents from the files in `agents/`
