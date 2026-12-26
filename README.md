# Twiggy Genie

Order food from any MCP-capable AI assistant, or from Genie, the built-in web chat.

- **Live app:** https://twiggy-genie-52o9.onrender.com
- **MCP endpoint:** https://twiggy-genie-52o9.onrender.com/mcp
- **Design notes:** [ARCHITECTURE.md](ARCHITECTURE.md)

The app runs on a free host and free LLM tiers. The first request after a quiet period can be slow, and Genie says it is busy when both model quotas are used up.

## Test login

| Email | Password | Profile |
|---|---|---|
| demo@twiggy.test | GenieDemo2026 | veg, peanut allergy, Pune, ₹500 budget |

## Get an MCP test token

```bash
curl -X POST https://twiggy-genie-52o9.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
```

This creates a fresh user and returns `{"token": "..."}`. In MCP Inspector choose **Streamable HTTP**, enter the MCP endpoint and add the header `Authorization: Bearer <token>`.

![MCP Inspector connected to the live server](docs/mcp-inspector.png)

Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

## Run locally

Needs Python 3.10+. Node is needed only to change the web app.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # fill in the values
python -m scripts.seed
python -m uvicorn app.main:app --reload
```

Open http://localhost:8000. To rebuild the web app: `cd frontend && npm install && npm run build`.

| Command | What it does |
|---|---|
| `python -m pytest` | Tests, using a temporary database and no LLM calls |
| `python -m scripts.evals` | Runs the 40 sample requests and updates the results below |

## Feature status

| Item | Status | Notes |
|---|---|---|
| M1 Auth and profile | Done | Argon2 passwords, per-user data |
| M2 Commerce API | Done | Filters, ETA, closed restaurants, order simulator |
| M3 MCP server | Done | Streamable HTTP, typed schemas, bearer token |
| M4 Genie agent | Done | Multi-turn edits, asks when vague, confirms first |
| M5 Guardrails | Done | Enforced in code |
| M6 Evals | Done | Results below |
| G1 Streaming and trace | Done | Tool steps and model replies stream live; code-written replies are revealed word by word |
| G2 Preference memory | Done | "Your usual from …?" |
| G3 Live tracking | Done | Server-sent events |
| Bonus: voice | Done | Browser speech API, Chrome or Edge |
| Bonus: Hinglish | Done | Understands common phrases and replies in Hinglish |
| Bonus: group orders | Done | Each friend chooses their own diet and allergies |
| Bonus: time and weather | Done | Say "suggest something" (weather from Open-Meteo) |

## Known limits

- One order comes from one restaurant.
- Through MCP, a large order needs two `place_order` calls, but the server cannot prove a person said yes to an outside assistant.
- Allergies and diet said in chat are recognised for common English and Hinglish phrasings only. Profile settings are always enforced.
- "Other allergies" are matched against dish names, because the data has no ingredient lists.
- In group orders, your rules cover your portions. Friends' items are checked against their choices and labelled.
- "Closed" means `is_open: false`. Set `ENFORCE_HOURS=1` to also apply opening hours.
- Travel time assumes straight-line distance at about 20 km/h.
- There is no rate limit on chat or on test-token creation.

## AI usage log

| Tool | Used for |
|---|---|
| Claude | Architecture, most of the backend, agent and web app code, tests, eval script, these documents |
| AI image tool | Login and sign-up background pictures |

My part: set up the database, hosting and keys, ran and tested each step, reported bugs from real use, chose the features and design, and deployed the app.

Some problems found by testing and then fixed in code: the agent added dishes when only a cuisine was named, silently swapped a chosen dish for another, lost a pending order when the model was unavailable, and placed an order on "that one" without a clear yes.

<!-- evals:start -->
## Eval results

Reproduce with `python -m scripts.evals`. Cost assumes Gemini paid-tier prices.

Run on 26 Dec 2026 01:44

| Metric | Value |
|---|---|
| Requests run | 40 (13 different sentences) |
| Models that answered | gemini-3.5-flash-lite |
| Task success | 35/40 |
| Success counting correct refusals | 40/40 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 3.5 |
| Average latency, first reply | 10.6 s |
| Cost at paid-tier prices | $0.1389 total, $0.00347 per request |

The 5 raw failures ask for items that are not in the dataset for that user (a list checked by hand in `scripts/evals.py`): no paneer biryani in Pune (#5), no restaurant called Spice House 7 (#6), no chicken biryani in Delhi (#15) or Pune (#29), and no suitable dessert under ₹150 in Mumbai (#20). Genie offered alternatives and added nothing. Full output: [EVALS.md](EVALS.md).
<!-- evals:end -->
