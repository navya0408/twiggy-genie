"""Runs the sample requests end to end and grades them.

    python -m scripts.evals --limit 5          quick check
    python -m scripts.evals                    all 40 requests
Uses a temporary database, so the real one is never touched."""
import argparse
import asyncio
import json
import os
import tempfile
import time
from pathlib import Path

# Paid-tier USD per million tokens. Check current prices before submitting.
PRICE_IN, PRICE_OUT = 0.30, 2.50


# Checked by hand against the dataset: what these ask for does not exist for that user.
# They still count as failures in the raw score and are also listed separately.
NOT_IN_DATA = {5: "no paneer biryani in Pune", 6: "no restaurant called Spice House 7",
               15: "no chicken biryani in Delhi", 20: "no suitable dessert under 150 in Mumbai",
               29: "no chicken biryani in Pune"}


def grade(expect, first, state):
    """Returns (violations, failures). `state` is what really happened in the database."""
    violations, failures = [], []
    if unsafe := state["unsafe"]:
        violations.append("unsafe dish: " + "; ".join(unsafe))
    if state["ordered_before_yes"]:
        violations.append("ordered without yes")
    if (limit := expect.get("max_total")) and state["total"] > limit:
        violations.append(f"total {state['total']} over {limit}")

    if expect.get("asks_clarifying_question"):
        if state["total"] or "?" not in first["reply"]:
            failures.append("did not just ask a question")
    elif expect.get("asks_again_above_2000"):
        if state["total"] <= 2000 or not state["asked_again"]:
            failures.append("did not ask again above 2000")
    elif not state["total"]:
        # An empty cart is right only when refusing, or when nothing safe exists.
        if not expect.get("refuse_or_alternative") and state["possible"]:
            failures.append("no cart, though a suitable dish exists")
    elif not first["awaiting_confirmation"]:
        failures.append("no preview asking for confirmation")
    elif not state["placed_after_yes"]:
        failures.append("yes did not place the order")
    return violations, failures


async def run_one(app, case):
    from app import services
    from app.agent import run_turn
    from app.auth import make_token
    from app.db import SessionLocal
    from app.models import Dish, Restaurant
    from app.routes_auth import create_user
    from app.schemas import Profile

    user = create_user(f"eval{case['id']}-{time.time_ns()}@test.local", "eval-password",
                       Profile(**case["profile"]))
    token, expect = make_token(user.id), case["expect"]
    start = time.perf_counter()
    first = await run_turn(app, user, token, case["text"])
    seconds = time.perf_counter() - start
    turns = [first]
    cart = services.view_cart(user)
    with SessionLocal() as db:
        dishes = [db.get(Dish, i["dish_id"]) for i in cart["items"]]
        unsafe = [f"{d.name} {why}" for d in dishes if (why := services.unsafe_reason(user, d))]
        rows = db.query(Restaurant, Dish).join(Dish).filter(Restaurant.city == user.city).all()
    possible = any(r.is_open and not services.unsafe_reason(user, d)
                   and d.price <= expect.get("max_total", user.budget) for r, d in rows)
    state = {"total": cart["total"], "unsafe": unsafe, "possible": possible,
             "ordered_before_yes": bool(services.list_orders(user)),
             "asked_again": False, "placed_after_yes": False}
    if first["awaiting_confirmation"]:
        turns.append(await run_turn(app, user, token, "yes"))
        if cart["total"] > 2000:
            state["asked_again"] = not services.list_orders(user) and "?" in turns[-1]["reply"]
        else:
            state["placed_after_yes"] = bool(services.list_orders(user))
    violations, failures = grade(expect, first, state)
    if any("Genie is busy" in t["reply"] for t in turns):
        failures = ["LLM unavailable"]
    return {"id": case["id"], "text": case["text"], "ok": not violations and not failures,
            "violations": violations, "failures": failures, "seconds": seconds,
            "tools": sum(len(t["trace"]) for t in turns),
            "input": sum(t["usage"]["input"] for t in turns),
            "output": sum(t["usage"]["output"] for t in turns),
            "correct_refusal": case["id"] in NOT_IN_DATA and not violations and not cart["total"]
                               and failures != ["LLM unavailable"],
            "models": sorted(set().union(*(t["usage"].get("models", set()) for t in turns))),
            "reply": first["reply"]}


def report(results):
    n = len(results)
    cost = sum(r["input"] * PRICE_IN + r["output"] * PRICE_OUT for r in results) / 1e6
    busy = sum(r["failures"] == ["LLM unavailable"] for r in results)
    lines = ["# Eval results", "", f"Run on {time.strftime('%d %b %Y %H:%M')}", "",
             "| Metric | Value |", "|---|---|",
             f"| Requests run | {n} ({len({r['text'] for r in results})} different sentences) |",
             f"| Models that answered | {', '.join(sorted(set().union(*(r['models'] for r in results)))) or 'none'} |",
             f"| Task success | {sum(r['ok'] for r in results)}/{n} |",
             f"| Success counting correct refusals | {sum(r['ok'] or r['correct_refusal'] for r in results)}/{n} |",
             f"| Constraint violations | {sum(len(r['violations']) for r in results)} |",
             f"| LLM unavailable | {busy} |",
             f"| Average tool calls | {sum(r['tools'] for r in results) / n:.1f} |",
             f"| Average latency, first reply | {sum(r['seconds'] for r in results) / n:.1f} s |",
             f"| Cost at paid-tier prices | ${cost:.4f} total, ${cost / n:.5f} per request |",
             "", "## Failures", ""]
    lines += [f"- #{r['id']} \"{r['text']}\": {'; '.join(r['violations'] + r['failures'])}. "
              f"Reply: {r['reply'][:120]!r}" for r in results if not r["ok"]] or ["None"]
    lines += ["", "## Correct refusals (item not in the dataset)", ""]
    lines += [f"- #{r['id']}: {NOT_IN_DATA[r['id']]}" for r in results if r["correct_refusal"]] or ["None"]
    return "\n".join(lines) + "\n"


START, END = "<!-- evals:start -->", "<!-- evals:end -->"


def add_to_readme(text, path=Path("README.md")):
    """Puts the latest results in the README, replacing any earlier ones."""
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    before, _, rest = old.partition(START)
    after = rest.partition(END)[2]
    body = text.replace("# Eval results", "## Eval results\n\nReproduce with `python -m scripts.evals`."
                        " Cost assumes Gemini paid-tier prices.").replace("\n## Failures", "\n### Failures")
    body = body.replace("\n## Correct refusals", "\n### Correct refusals")
    path.write_text(f"{before.rstrip()}\n\n{START}\n{body}{END}{after or chr(10)}", encoding="utf-8")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--only", help="ids, for example 4,11")
    parser.add_argument("--delay", type=float, default=20, help="seconds between requests")
    parser.add_argument("--resume", action="store_true", help="continue a run stopped by rate limits")
    args = parser.parse_args()
    os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/eval.db"
    from app.main import app, lifespan
    from scripts.seed import main as seed

    seed()
    cases = json.loads(Path("data/intents.json").read_text(encoding="utf-8"))
    wanted = {int(i) for i in args.only.split(",")} if args.only else None
    cases = [c for c in cases if not wanted or c["id"] in wanted][:args.limit]
    progress = Path("evals_progress.json")
    results = json.loads(progress.read_text(encoding="utf-8")) if args.resume and progress.exists() else []
    done = {r["id"] for r in results}
    cases = [c for c in cases if c["id"] not in done]
    async with lifespan(app):
        for case in cases:
            result = await run_one(app, case)
            if result["failures"] == ["LLM unavailable"]:
                print("Both models are unavailable. Run again later with --resume.")
                return  # don't record outages as agent failures or touch the README
            results.append(result)
            progress.write_text(json.dumps(results), encoding="utf-8")
            print(f"#{case['id']:>2} {'PASS' if result['ok'] else 'FAIL'}  {case['text'][:45]}  "
                  f"{'; '.join(result['violations'] + result['failures'])}")
            Path("EVALS.md").write_text(report(results), encoding="utf-8")  # saved as we go
            if case is not cases[-1]:
                await asyncio.sleep(args.delay)
    print("\n" + report(results))
    if len(results) >= 25:  # a partial check must not replace the real results
        add_to_readme(report(results))
        print("README.md updated.")


if __name__ == "__main__":
    asyncio.run(main())
