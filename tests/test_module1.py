"""
Unit tests for Module 1 (FCFS, SJF, SRTF).
OWNER: Sasu Isaac Osafo

Every expected value below was worked out by hand (Silberschatz examples).
"""
import unittest

from scheduler.module1_fcfs_sjf import fcfs, sjf, srtf


def procs(*rows):
    return [{"pid": r[0], "arrival": r[1], "burst": r[2], "priority": r[3] if len(r) > 3 else 1}
            for r in rows]


def order(result):
    return [(s["pid"], s["start"], s["end"]) for s in result["timeline"]]


def waits(result):
    return {p["pid"]: p["waiting"] for p in result["processes"]}


class TestFCFS(unittest.TestCase):
    def test_convoy_effect(self):
        # P1=24, P2=3, P3=3, all at t=0.  Gantt: P1 0-24 | P2 24-27 | P3 27-30
        # Waiting: 0, 24, 27  ->  average 51/3 = 17
        r = fcfs(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)))
        self.assertEqual(order(r), [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)])
        self.assertEqual(waits(r), {"P1": 0, "P2": 24, "P3": 27})
        self.assertEqual(r["avg_waiting"], 17)
        self.assertEqual(r["avg_turnaround"], 27)

    def test_short_jobs_first_in_line(self):
        # Same jobs arriving as P2, P3, P1: waiting 6, 0, 3 -> average 3
        r = fcfs(procs(("P2", 0, 3), ("P3", 0, 3), ("P1", 0, 24)))
        self.assertEqual(r["avg_waiting"], 3)

    def test_idle_gap(self):
        # P1 0-2, nothing ready until P2 arrives at 5. Busy 5 of 8 units = 62.5%
        r = fcfs(procs(("P1", 0, 2), ("P2", 5, 3)))
        self.assertEqual(order(r), [("P1", 0, 2), ("IDLE", 2, 5), ("P2", 5, 8)])
        self.assertEqual(r["cpu_utilization"], 62.5)


class TestSJF(unittest.TestCase):
    def test_all_arrive_together(self):
        # P1=6, P2=8, P3=7, P4=3 at t=0.  Gantt: P4 0-3 | P1 3-9 | P3 9-16 | P2 16-24
        # Waiting: P1 3, P2 16, P3 9, P4 0  ->  28/4 = 7
        r = sjf(procs(("P1", 0, 6), ("P2", 0, 8), ("P3", 0, 7), ("P4", 0, 3)))
        self.assertEqual([s["pid"] for s in r["timeline"]], ["P4", "P1", "P3", "P2"])
        self.assertEqual(r["avg_waiting"], 7)

    def test_is_not_preemptive(self):
        # Class example: P1 runs 0-8 even though shorter P2 arrives at 1.
        # P1 0-8 | P2 8-12 | P4 12-17 | P3 17-26.  Waiting 0, 7, 15, 9 -> 31/4 = 7.75
        r = sjf(procs(("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 9), ("P4", 3, 5)))
        self.assertEqual(order(r), [("P1", 0, 8), ("P2", 8, 12), ("P4", 12, 17), ("P3", 17, 26)])
        self.assertEqual(r["avg_waiting"], 7.75)


class TestSRTF(unittest.TestCase):
    def test_class_example(self):
        # P1(0,8) P2(1,4) P3(2,9) P4(3,5)
        # P1 0-1 | P2 1-5 | P4 5-10 | P1 10-17 | P3 17-26
        # Waiting: P1 9, P2 0, P3 15, P4 2  ->  26/4 = 6.5
        r = srtf(procs(("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 9), ("P4", 3, 5)))
        self.assertEqual(order(r), [("P1", 0, 1), ("P2", 1, 5), ("P4", 5, 10),
                                    ("P1", 10, 17), ("P3", 17, 26)])
        self.assertEqual(waits(r), {"P1": 9, "P2": 0, "P3": 15, "P4": 2})
        self.assertEqual(r["avg_waiting"], 6.5)

    def test_tie_does_not_preempt(self):
        # P1 has 2 left at t=1 when P2 (burst 2) arrives: equal, so P1 keeps the CPU.
        r = srtf(procs(("P1", 0, 3), ("P2", 1, 2)))
        self.assertEqual(order(r), [("P1", 0, 3), ("P2", 3, 5)])


if __name__ == "__main__":
    unittest.main()
