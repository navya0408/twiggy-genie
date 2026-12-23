from scripts.evals import grade

STATE = {"total": 0, "unsafe": [], "possible": True, "ordered_before_yes": False,
         "asked_again": False, "placed_after_yes": False}
FIRST = {"reply": "What would you like?", "awaiting_confirmation": False}


def test_grading():
    assert grade({"asks_clarifying_question": True}, FIRST, STATE) == ([], [])
    assert grade({"confirm_before_order": True}, FIRST, STATE)[1]
    bad = {**STATE, "total": 400, "unsafe": ["x"], "ordered_before_yes": True}
    assert len(grade({"max_total": 300}, FIRST, bad)[0]) == 3


def test_readme_results_are_replaced_not_repeated(tmp_path):
    from scripts.evals import add_to_readme
    path = tmp_path / "README.md"
    path.write_text("# Title\n\nSetup\n", encoding="utf-8")
    add_to_readme("# Eval results\nold\n", path)
    add_to_readme("# Eval results\nnew\n", path)
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Title") and "new" in text and "old" not in text
