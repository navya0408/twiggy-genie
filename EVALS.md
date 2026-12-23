# Eval results

Run on 23 Dec 2026 14:52

| Metric | Value |
|---|---|
| Requests run | 40 |
| Task success | 35/40 |
| Success counting correct refusals | 40/40 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 3.5 |
| Average latency, first reply | 10.2 s |
| Cost at paid-tier prices | $0.1376 total, $0.00344 per request |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: "Paneer biryani isn't available. We have paneer dishes like Paneer Butter Masala and Kadai Paneer, or other veg options. "
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: 'I couldn\'t find a restaurant named "Spice House 7". Did you mean another restaurant like Chaat House 49 or Tadka Cafe 73'
- #15 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available, but we have Butter Chicken, Chicken Kathi Roll, and Kung Pao Chicken. Would you like on"
- #20 "a dessert under 150": no cart, though a suitable dish exists. Reply: "I couldn't find any desserts under Rs 150. Would you like to try something else or increase your budget?"
- #29 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available. Would you like Butter Chicken, Kung Pao Chicken, or Chicken Kathi Roll instead?"

## Correct refusals (item not in the dataset)

- #5: no paneer biryani in Pune
- #6: no restaurant called Spice House 7
- #15: no chicken biryani in Delhi
- #20: no suitable dessert under 150 in Mumbai
- #29: no chicken biryani in Pune
