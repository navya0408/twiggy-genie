# Eval results

Run on 23 Dec 2026 16:38

| Metric | Value |
|---|---|
| Requests run | 33 (13 different sentences) |
| Models that answered | gemini-3.5-flash-lite, openai/gpt-oss-120b |
| Task success | 24/33 |
| Success counting correct refusals | 29/33 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 2.4 |
| Average latency, first reply | 21.0 s |
| Cost at paid-tier prices | $0.0898 total, $0.00272 per request |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: 'Would you like a paneer dish such as Kadai\u202fPaneer instead?'
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: 'I can’t locate “Spice House\u202f7.” Would you like me to recommend a similar place for a non‑veg dish within your ₹500 budge'
- #9 "jain food, gluten free": no cart, though a suitable dish exists. Reply: 'Noted, I will avoid: gluten.\nWhat type of meal or cuisine are you looking for?'
- #15 "chicken biryani for two": no cart, though a suitable dish exists. Reply: 'Would you like a different chicken dish or another type of biryani?'
- #16 "jain food, gluten free": no cart, though a suitable dish exists. Reply: 'Noted, I will avoid: gluten.\nWhat type of meal or dish are you looking for (e.g., snack, lunch, dinner, specific cuisine'
- #20 "a dessert under 150": no cart, though a suitable dish exists. Reply: 'Do you have a preferred cuisine or a specific type of dessert in mind?'
- #23 "jain food, gluten free": no cart, though a suitable dish exists. Reply: 'Noted, I will avoid: gluten.\nWhat type of dish or cuisine are you looking for?'
- #29 "chicken biryani for two": no cart, though a suitable dish exists. Reply: 'I’m not seeing a chicken\u202fbiryani option in Pune. Would you like a different chicken dish instead?'
- #30 "jain food, gluten free": no cart, though a suitable dish exists. Reply: 'Noted, I will avoid: gluten.\nWhat kind of dish or cuisine are you looking for?'

## Correct refusals (item not in the dataset)

- #5: no paneer biryani in Pune
- #6: no restaurant called Spice House 7
- #15: no chicken biryani in Delhi
- #20: no suitable dessert under 150 in Mumbai
- #29: no chicken biryani in Pune
