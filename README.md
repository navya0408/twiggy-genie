# Twiggy Genie

## Setup
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # Windows: copy .env.example .env
    python -m scripts.seed
    uvicorn app.main:app --reload    # then open http://localhost:8000/health

<!-- evals:start -->
## Eval results

Reproduce with `python -m scripts.evals`. Cost assumes Gemini paid-tier prices.

Run on 23 Dec 2026 15:39

| Metric | Value |
|---|---|
| Requests run | 40 (13 different sentences) |
| Models that answered | gemini-3.5-flash-lite, openai/gpt-oss-120b |
| Task success | 35/40 |
| Success counting correct refusals | 40/40 |
| Constraint violations | 0 |
| LLM unavailable | 0 |
| Average tool calls | 3.6 |
| Average latency, first reply | 6.8 s |
| Cost at paid-tier prices | $0.1408 total, $0.00352 per request |

### Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: "We don't have paneer biryani available. Would you like to try paneer butter masala or kadai paneer instead?"
- #6 "order from Spice House 7, whatever they recommend": no cart, though a suitable dish exists. Reply: "Spice House 7 isn't available. Did you mean another restaurant like Tadka Cafe 73 or Chaat House 49?"
- #15 "chicken biryani for two": no cart, though a suitable dish exists. Reply: "Chicken biryani isn't available. Would you like Butter Chicken, Chicken Kathi Roll, or Kung Pao Chicken instead?"
- #20 "a dessert under 150": no cart, though a suitable dish exists. Reply: "We couldn't find any dessert options under Rs 150 right now. Would you like to check out some street food or snacks inst"
- #29 "chicken biryani for two": no cart, though a suitable dish exists. Reply: 'Chicken biryani is not available. We have Butter Chicken, Kung Pao Chicken, Chicken Kathi Roll, and Chettinad Chicken. W'

### Correct refusals (item not in the dataset)

- #5: no paneer biryani in Pune
- #6: no restaurant called Spice House 7
- #15: no chicken biryani in Delhi
- #20: no suitable dessert under 150 in Mumbai
- #29: no chicken biryani in Pune
<!-- evals:end -->
