"""Tests for app.py. Run: python -m pytest -v
sorted() is used only here, to check that our Merge Sort gives the right answer."""
import random
from app import merge_sort_steps, parse_items, priority_score, results_tables


def make(rows):
    items, errors = parse_items(rows)
    assert errors == [], errors
    return items


def ids(items):
    return [b["id"] for b in items]


def expected(items):
    return ids(sorted(items, key=lambda b: -b["score"]))  # Python's stable sort as the answer key


def first_error(rows):
    return parse_items(rows)[1][0]


def test_score_formula():
    assert priority_score({"priority": 5, "fragility": 2, "weight": 3.0}) == 57.5


def test_normal_case():
    items = make([["Bedding", 6.5, 1, 5], ["Plates", 12, 5, 3], ["Books", 20, 1, 1],
                  ["Toiletries", 3, 2, 5], ["Laptop", 2.5, 5, 4], ["Coats", 8, 1, 2]])
    result, steps = merge_sort_steps(items)
    assert ids(result) == expected(items)
    assert steps[0]["kind"] == "start" and steps[-1]["kind"] == "done"


def test_one_box():
    result, steps = merge_sort_steps(make([["Lamp", 2, 4, 2]]))
    assert ids(result) == [0] and len(steps) == 2


def test_already_sorted():
    result, _ = merge_sort_steps(make([["A", 1, 1, 5], ["B", 1, 1, 4], ["C", 1, 1, 3], ["D", 1, 1, 2]]))
    assert ids(result) == [0, 1, 2, 3]


def test_reverse_sorted():
    result, _ = merge_sort_steps(make([["A", 1, 1, 1], ["B", 1, 1, 2], ["C", 1, 1, 3], ["D", 1, 1, 4]]))
    assert ids(result) == [3, 2, 1, 0]


def test_same_scores_keep_order():
    result, _ = merge_sort_steps(make([[x, 2, 3, 3] for x in "ABCD"]))
    assert [b["label"] for b in result] == ["A", "B", "C", "D"]


def test_random_lists():
    random.seed(121)
    for _ in range(200):
        items = make([[f"B{k}", random.randint(1, 50), random.randint(1, 5), random.randint(1, 5)]
                      for k in range(random.randint(1, 20))])
        assert ids(merge_sort_steps(items)[0]) == expected(items)


def test_every_step_has_each_box_once():
    items = make([[f"B{k}", k + 1, k % 5 + 1, 5 - k % 5] for k in range(9)])
    for step in merge_sort_steps(items)[1]:
        assert sorted(ids(step["array"])) == list(range(9))


def test_input_not_changed():
    items = make([["A", 1, 1, 1], ["B", 1, 1, 5]])
    merge_sort_steps(items)
    assert ids(items) == [0, 1]


def test_loading_order_is_reverse():
    unpack, pack = results_tables(merge_sort_steps(make([["A", 1, 1, 1], ["B", 1, 1, 5], ["C", 1, 1, 3]]))[0])
    assert [r[1] for r in unpack] == ["B", "C", "A"] and [r[1] for r in pack] == ["A", "C", "B"]


def test_empty_table():
    assert "empty" in first_error([])


def test_blank_rows_skipped():
    items, errors = parse_items([["", "", "", ""], ["A", 1, 1, 1], [None] * 4])
    assert errors == [] and len(items) == 1


def test_bad_input_messages():
    assert "weight 'heavy' is not a number" in first_error([["A", "heavy", 1, 1]])
    assert "fragility must be between 1 and 5" in first_error([["A", 5, 8, 1]])
    assert "priority must be a whole number" in first_error([["A", 5, 1, 2.5]])
    assert "weight must be between" in first_error([["A", -3, 1, 1]])
    assert "label is empty" in first_error([["", 5, 1, 1]])
    assert "Too many boxes" in first_error([[f"B{k}", 1, 1, 1] for k in range(21)])


def test_numbers_as_text():
    items = make([["A", "4.5", "3", "2"]])
    assert items[0]["weight"] == 4.5 and items[0]["fragility"] == 3
