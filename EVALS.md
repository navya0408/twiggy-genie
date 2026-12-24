# Eval results

Run on 24 Dec 2026 12:12

| Metric | Value |
|---|---|
| Requests run | 9 (9 different sentences) |
| Models that answered | openai/gpt-oss-120b |
| Task success | 7/9 |
| Success counting correct refusals | 9/9 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 2.9 |
| Average latency, first reply | 33.6 s |
| Cost at paid-tier prices | $0.0305 total, $0.00339 per request |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: 'Mujhe koi\u202fpaneer biryani\u202fRs\u202f400\u202fke andar mil nahi paayi. Kya aap quantity kam karna chahenge ya budget badhaana?'
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: 'Spice House\u202f7 isn’t in our list. Would you like me to suggest a similar non‑veg dish from another nearby restaurant?'

## Correct refusals (item not in the dataset)

- #5: no paneer biryani in Pune
- #6: no restaurant called Spice House 7
