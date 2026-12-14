"""Synthetic schedules, independent of xterm's callback implementation."""
import unittest

from read_sync import inspect, summary


def schedule(before="", after="", state="1"):
    events = []
    def event(kind, **attributes):
        events.append(dict(ns=len(events), kind=kind, **attributes))
    for request, answer in [("7;13H", ""), ("?2026$p", "\033[?2026;2$y"), ("?2026h", ""),
                            ("?2026$p", "\033[?2026;" + state + "$y"), ("6n", before),
                            ("?2026l", after), ("?2026$p", "\033[?2026;2$y")]:
        event("write", data="\033[" + request)
        if answer:
            event("data", data=answer)
        event("complete")
    event("disposed")
    return events


class Generation(unittest.TestCase):
    def test_controlled_interleavings(self):
        cpr = "\033[7;13R"
        self.assertEqual(inspect(schedule(cpr), True), "complete before close")
        self.assertEqual(inspect(schedule("", cpr), True), "emitted after close")
        self.assertEqual(inspect(schedule(cpr[:2], cpr[2:]), True), "split across close")
        self.assertEqual(inspect(schedule(), True), "unanswered through disposal")

    def test_failed_controls(self):
        with self.assertRaisesRegex(ValueError, "Wrong sync fixture"):
            summary({"failure": "Error"})
        premature = schedule()
        premature[2], premature[3] = premature[3], premature[2]
        premature[2]["ns"], premature[3]["ns"] = 2, 3
        for invalid in (premature, schedule(state="2"), schedule("truncated"), schedule()[:-1]):
            with self.assertRaises(ValueError):
                inspect(invalid, True)

    def test_unsolicited_cpr_is_not_a_different_answer(self):
        events = schedule(after="\033[7;13R")
        events.insert(1, dict(ns=0, kind="data", data="\033[1;1R"))
        with self.assertRaisesRegex(ValueError, "CPR preceded"):
            inspect(events, True)
