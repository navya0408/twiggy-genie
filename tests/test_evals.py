from scripts.evals import grade

STATE = {"total": 0, "unsafe": [], "possible": True, "ordered_before_yes": False,
         "asked_again": False, "placed_after_yes": False}
FIRST = {"reply": "What would you like?", "awaiting_confirmation": False}


def test_grading():
    assert grade({"asks_clarifying_question": True}, FIRST, STATE) == ([], [])
    assert grade({"confirm_before_order": True}, FIRST, STATE)[1]
    bad = {**STATE, "total": 400, "unsafe": ["x"], "ordered_before_yes": True}
    assert len(grade({"max_total": 300}, FIRST, bad)[0]) == 3
