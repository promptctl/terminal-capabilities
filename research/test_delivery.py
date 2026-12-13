"""M06.1 counterexamples. Synthetic transcripts require neither PTYs nor SSH."""
import unittest

from read_delivery import summary

CPR = b"\x1b[1;1R"
PASTE = b"\x1b[200~\x1b[1;1R\x1b[201~"
KEYS = b"bc" + PASTE + b"d"
FULL = b"b" + CPR + KEYS[1:]


def fixture(timeouts=()):
    """One artificial clock. Latencies are 10, 20, ... 190, 201 ms."""
    ns = 0

    def trial(name):
        events = []

        def emit(action, value=None, after_ms=0):
            nonlocal ns
            ns += after_ms * 1_000_000
            events.append([ns, action, value.hex() if isinstance(value, bytes) else value])

        def query():
            for event in ("query", "master.read", "endpoint.read"):
                emit(event, b"\x1b[6n")

        def release(source, data):
            emit(f"release.{source}", data)
            emit("master.write", data)

        emit("raw")
        emit("acquired", 1)
        owner = 1
        if name == "latency":
            for i in range(1, 21):
                query()
                data = f"\x1b[1;{i}R".encode()
                release(i, data)
                emit("sample", data, 1000 if i in timeouts else 10*i + (i == 20))
            emit("window")
        else:
            release("keys", b"a")
            emit("prefix", b"a")
            query()
            if name == "silent":
                emit("window")
                emit("window.end", after_ms=50)
                release("keys", KEYS)
            if name in ("prompt", "queued"):
                release(1, FULL)
            if name in ("queued", "held", "fresh"):
                if name == "queued":
                    emit("queued", len(FULL))
                emit("cancel", 1)
                emit("retired", 1)
                owner = 2
                emit("acquired", owner)
            if name in ("held", "fresh"):
                query()
                release(1 if name == "held" else 2, FULL)
            emit("window")
            emit("read", KEYS if name == "silent" else FULL)
        emit("window.end", after_ms=50)
        emit("retired", owner)
        emit("restored", True)
        emit("closed")
        return events

    def path(setup):
        return {"setup": setup, "ready_ns": ns,
                "trials": {case: trial(case) for case in
                           ("latency", "prompt", "silent", "queued", "held", "fresh")},
                "finished_ns": ns}

    return {"question": "Q06.1", "method": "M06.1",
            "paths": {"direct": path({}),
                      "ssh": path(dict(subsystem="cpr", socket="AF_UNIX",
                                       cipher="test", return_cipher="test", closed=True))}}


def events(record, case, action):
    return [e for e in record["paths"]["direct"]["trials"][case] if e[1] == action]


class DeliveryTest(unittest.TestCase):
    def test_nearest_rank_and_budget_boundary(self):
        record = fixture()
        self.assertIn("median 100.000000 ms, p95 190.000000 ms, >200 ms 1", summary(record)[0])
        events(record, "latency", "sample")[-1][0] -= 1_000_000
        self.assertIn(">200 ms 0", summary(record)[0])

    def test_exclude_missing_and_truncated_from_distribution(self):
        record = fixture(timeouts=(1, 2))
        first, second, *_ = events(record, "latency", "sample")
        first[2], second[2] = "", "1b5b"
        line = summary(record)[0]
        self.assertIn("n=18", line)
        self.assertIn("missing columns [1], incomplete columns [2]", line)

    def test_short_missing_observation_and_wrong_direct_setup(self):
        record = fixture()
        events(record, "latency", "sample")[0][2] = ""
        with self.assertRaisesRegex(ValueError, "short timing"):
            summary(record)
        record = fixture()
        record["paths"]["direct"]["setup"] = record["paths"]["ssh"]["setup"]
        with self.assertRaisesRegex(ValueError, "unexpected direct"):
            summary(record)

    def test_split_reads_preserve_the_view(self):
        record = fixture()
        trial = record["paths"]["direct"]["trials"]["held"]
        read, = events(record, "held", "read")
        index = trial.index(read)
        trial[index:index+1] = [[read[0], "read", part.hex()] for part in (FULL[:3], FULL[3:])]
        self.assertIn("held and fresh exact=True", "\n".join(summary(record)))

    def test_contrary_reader_data(self):
        # [LAW:verifiable-goals] Keep just the paste, damage just the paste, reorder
        # keys, duplicate one, drop one, or introduce a marker after the expected data.
        for actual, observation in ((KEYS, "one intact paste in 5/5"),
                                    (FULL.replace(PASTE, b""), "one intact paste in 4/5"),
                                    (FULL.replace(b"b", b"d").replace(b"~d", b"~b"), "ordered a,b,c,d in 4/5"),
                                    (FULL + b"b", "extra 1"), (FULL + b"a", "extra 1"),
                                    (FULL[:-1], "keys lost 1"),
                                    (FULL + b"!", "reader 2 differs")):
            record = fixture()
            events(record, "held", "read")[0][2] = actual.hex()
            result = "\n".join(summary(record))
            self.assertIn("held and fresh exact=False", result)
            self.assertIn(observation, result)

    def test_silence_in_both_histories_cannot_identify_a_reply(self):
        record = fixture()
        for case in ("held", "fresh"):
            record["paths"]["direct"]["trials"][case].remove(events(record, case, "read")[0])
        result = "\n".join(summary(record))
        self.assertIn("held and fresh exact=False", result)
        self.assertIn("received nothing", result)

    def test_reject_bad_control_or_unverified_source(self):
        for case, event, value in (("prompt", "read", ""), ("queued", "queued", 1),
                                   ("held", "restored", False), ("fresh", "query", "00"),
                                   ("silent", "prefix", "6161"), ("held", "endpoint.read", "00"),
                                   ("fresh", "master.write", "62"), ("held", "acquired", 1)):
            with self.subTest(case=case, event=event):
                record = fixture()
                events(record, case, event)[-1][2] = value
                with self.assertRaises(ValueError):
                    summary(record)
        record = fixture()
        events(record, "held", "release.1")[0][1] = "release.2"
        with self.assertRaises(ValueError):
            summary(record)

    def test_short_silence_missing_gate_and_failed_ssh(self):
        record = fixture()
        events(record, "silent", "window.end")[0][0] -= 1
        with self.assertRaisesRegex(ValueError, "short"):
            summary(record)
        record = fixture()
        record["paths"]["direct"]["trials"]["held"].remove(events(record, "held", "retired")[0])
        with self.assertRaisesRegex(ValueError, "retired"):
            summary(record)
        record = fixture()
        record["paths"]["ssh"]["setup"]["closed"] = False
        with self.assertRaisesRegex(ValueError, "SSH"):
            summary(record)


if __name__ == "__main__":
    unittest.main()
