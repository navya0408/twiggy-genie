# Eval results

Run on 23 Dec 2026 14:27

| Metric | Value |
|---|---|
| Requests run | 40 |
| Task success | 34/40 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 3.5 |
| Average latency, first reply | 8.8 s |
| Cost at paid-tier prices | $0.1331 total, $0.00333 per request |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: 'Paneer biryani is unavailable. Would you like Paneer Butter Masala, Kadai Paneer, or Chilli Paneer instead?'
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: "Spice House 7 isn't available. Would you like to try Tadka Cafe 73 or Chaat House 49 instead?"
- #7 "a vegetarian dinner without dairy under 350": no cart, though a suitable dish exists. Reply: 'Here are some options for a vegetarian, dairy-free dinner under Rs 350:\n1. Lemon Rice from Sweet Corner 85 (Rs 272)\n2. C'
- #15 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available. Would you like Butter Chicken, Chicken Kathi Roll, or Kung Pao Chicken instead?"
- #20 "a dessert under 150": no cart, though a suitable dish exists. Reply: "I couldn't find any dessert options under ₹150. Would you like to check out some street food or snacks instead?"
- #29 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available. We have Butter Chicken, Kung Pao Chicken, Chicken Kathi Roll, and Chettinad Chicken. Wo"
