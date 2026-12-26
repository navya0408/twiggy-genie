# Architecture

One FastAPI service serves the web app, the REST API and the MCP server.

```mermaid
flowchart LR
  UI[React web app] -->|REST and SSE| API[FastAPI]
  EXT[Claude, Cursor, Inspector] -->|MCP, bearer token| MCP[/mcp tools/]
  API --> AGENT[Genie agent loop]
  AGENT -->|MCP over in-process HTTP| MCP
  AGENT --> LLM[Gemini, Groq as backup]
  API --> RULES
  MCP --> RULES[services.py: all ordering rules]
  RULES --> DB[(Postgres on Neon)]
```

| File | Job |
|---|---|
| `app/services.py` | Search, cart, preview, order, tracking and every safety rule |
| `app/mcp_server.py` | The 8 tools: thin wrappers with typed output schemas |
| `app/agent.py` | Agent loop, confirmation handling and common commands |
| `app/allergies.py` | Finds allergies and diets said in chat |
| `app/auth.py` | Passwords, tokens and a user's full restrictions |
| `app/group.py` | Group order links |

## Data model

```mermaid
erDiagram
  users ||--o{ cart_items : has
  users ||--o{ orders : places
  users ||--o{ confirmations : previews
  users ||--o| chats : talks
  restaurants ||--o{ dishes : serves
  restaurants ||--o{ orders : receives
  dishes ||--o{ cart_items : "is in"
  confirmations ||--o| high_value_asks : "large order"
  users ||--o{ chat_allergens : "said in chat"
  users ||--o| chat_diets : "said in chat"
  users ||--o{ avoid_words : "other allergies"
  users ||--o| user_names : named
  users ||--o{ group_links : shares
  users ||--o{ guest_items : "friends' share"
```

## Key decisions

**The confirmation id lives in code.** `preview_order` stores the cart and total. `place_order` checks that the id belongs to the user, is under 10 minutes old, is unused, and that the cart has not changed. It is claimed with a single update, so it cannot be used twice. A prompt instruction could be ignored; this cannot.

**Genie never gets `place_order`.** The model can search, edit the cart and preview. Only code places the order, after a clear yes. Above ₹2,000 the server refuses the first attempt.

**Ask or act.** Vague messages get one question. A bare category shows options and adds nothing. A request with details builds a cart and waits for yes. These checks run in code where possible.

**Untrusted data.** Restaurant descriptions, which contain prompt injections, are never returned by any tool, so the model never sees them.

**Order status is calculated** from the time of ordering (Accepted 30 s, Preparing 90 s, Out for delivery 180 s, Delivered 300 s), so no background worker is needed and the free database can sleep.

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Own agent loop, no framework | Every step is visible and explainable | History and errors are handled by hand |
| Common commands handled in code | Predictable, no LLM cost | Only known phrasings; others go to the model |
| One service | One link, simple deployment | Parts cannot scale separately |
| Extra tables instead of migrations | Safe changes during a short build | More joins than a designed schema |
| Free tiers | No cost | Cold starts and daily model limits |

## Next

Database migrations, rate limiting, splitting `agent.py`, token-by-token streaming and a proper Hinglish evaluation.
