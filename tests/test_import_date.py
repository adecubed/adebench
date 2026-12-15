"""The imported-date check reads the date next to the canary wherever the door prints it (#6)."""
from __future__ import annotations

from adebench import sections


class _Door:
    """Imports one memory and serves it through a door laid out by `layout(text)`."""

    def __init__(self, layout):
        self.layout, self.text = layout, ""

    def import_memory(self, text, when):
        self.text = text
        return "m1"

    def forget_memory(self, mid):
        return True

    def door_text(self, q, door):
        return self.layout(self.text), {}


def _run(layout):
    return sections._import_date(_Door(layout))


def test_a_header_line_before_the_date_does_not_hide_it():
    # a door that prints the stored text as a title line, then id and labels, then the date
    # line, then the body: the first "<token>:" is more than 60 characters from the date
    def layout(text):
        return ("1 match · showing 1\n\n"
                f"1. {text} · mem_0123456789ab · words, meaning\n"
                "   speaker unknown · status unknown · happened Sun 2021-03-14\n"
                "   learned 11-26 in /project · this session · CURRENT\n"
                f"   {text}\n")
    case = _run(layout)
    assert case["status"] == "PASS", case["note"]


def test_a_door_with_no_date_still_fails():
    case = _run(lambda text: f"1. {text}\n   {text}\n")
    assert case["status"] == "FAIL" and case["note"] == "served with no date"


def test_a_neighbours_date_is_not_the_canarys():
    # another item's date far from every copy of the canary is not read as the canary's
    def layout(text):
        return f"1. {text}\n" + "x" * 300 + "\n2. moved to Via Roma 10 on 2021-03-14\n"
    case = _run(layout)
    assert case["status"] == "FAIL"


def test_the_date_right_after_the_canary_still_passes():
    case = _run(lambda text: f"[2021-03-14] {text}\n")
    assert case["status"] == "PASS"
