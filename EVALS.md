# Eval results

Run on 26 Dec 2026 21:18

| Metric | Value |
|---|---|
| Requests run | 40 (13 different sentences) |
| Models that answered | gemini-3.5-flash-lite |
| Task success | 35/40 |
| Success counting correct refusals | 40/40 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 3.5 |
| Average latency, first reply | 9.0 s |
| Cost at paid-tier prices | $0.1361 total, $0.00340 per request |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: "Paneer biryanis aren't available, but we have Paneer Butter Masala and Kadai Paneer. Would you like one of those instead"
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: "Spice House 7 isn't available. Would you like to try another restaurant like Tadka Cafe 73 or Chaat House 49?"
- #15 "chicken biryani for two": no cart, though a suitable dish exists. Reply: 'Chicken biryani is currently unavailable. Would you like to try Butter Chicken or Chicken Kathi Roll instead?'
- #20 "a dessert under 150": no cart, though a suitable dish exists. Reply: "I couldn't find any desserts under Rs 150 matching your diet. Would you like to check out some street food or snacks ins"
- #29 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available. Would you like Butter Chicken, Chettinad Chicken, or Kung Pao Chicken instead?"

## Correct refusals (item not in the dataset)

- #5: no paneer biryani in Pune
- #6: no restaurant called Spice House 7
- #15: no chicken biryani in Delhi
- #20: no suitable dessert under 150 in Mumbai
- #29: no chicken biryani in Pune
