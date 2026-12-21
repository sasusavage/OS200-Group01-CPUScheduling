"""
Unit tests for Module 3 (MLFQ and context-switch cost).
OWNER: [Member 3 - full name]

Every expected value below was worked out by hand.
"""
import unittest

from scheduler.module1_fcfs_sjf import fcfs
from scheduler.module2_rr_priority import round_robin
from scheduler.module3_mlfq import context_switch_sweep, mlfq
from tests.test_module1 import order, procs, waits


class TestMLFQ(unittest.TestCase):
    def test_demotion(self):
        # A(0,7) B(1,3) C(3,1), q0=2, q1=4, Q2 = FCFS
        # A 0-2 in Q0, used full quantum -> Q1
        # B 2-4 in Q0, used full quantum -> Q1   (C arrived at 3 into Q0)
        # C 4-5 in Q0, done
        # A 5-9 in Q1, used full quantum -> Q2
        # B 9-10 in Q1, done
        # A 10-11 in Q2, done
        # Completion A 11, B 10, C 5.  Waiting 4, 6, 1 -> 11/3 = 3.67
        r = mlfq(procs(("A", 0, 7), ("B", 1, 3), ("C", 3, 1)), q0=2, q1=4)
        self.assertEqual(order(r), [("A", 0, 2), ("B", 2, 4), ("C", 4, 5),
                                    ("A", 5, 9), ("B", 9, 10), ("A", 10, 11)])
        self.assertEqual(waits(r), {"A": 4, "B": 6, "C": 1})
        self.assertEqual(r["avg_waiting"], 3.67)

    def test_higher_queue_arrival_preempts(self):
        # A(0,10) B(5,2), q0=2, q1=4
        # A 0-2 (Q0 -> Q1), A 2-5 in Q1, B arrives in Q0 at 5 and preempts A,
        # B 5-7 done, A 7-11 (Q1 -> Q2), A 11-12 done.  2 context switches.
        r = mlfq(procs(("A", 0, 10), ("B", 5, 2)), q0=2, q1=4)
        self.assertEqual(order(r), [("A", 0, 5), ("B", 5, 7), ("A", 7, 12)])
        self.assertEqual(r["context_switches"], 2)
        self.assertEqual(waits(r), {"A": 2, "B": 0})

    def test_boost_helps_a_starving_job(self):
        # L(0,8) plus short jobs S1..S20 (burst 2) arriving every 2 units from t=2, q0=q1=2.
        # Without boost: L drops to Q1 at t=2 and the Q0 stream keeps the CPU busy until 42.
        # L 42-44 (Q1 -> Q2), L 44-48.  L finishes at 48: it starved for 40 units.
        workload = procs(("L", 0, 8), *[(f"S{i}", 2 * i, 2) for i in range(1, 21)])
        no_boost = {p["pid"]: p["completion"] for p in mlfq(workload, 2, 2)["processes"]}
        self.assertEqual(no_boost["L"], 48)
        # With a boost every 5 units L keeps getting back to Q0 and finishes well before 48.
        boost = {p["pid"]: p["completion"] for p in mlfq(workload, 2, 2, boost=5)["processes"]}
        self.assertLess(boost["L"], 40)


class TestContextSwitchCost(unittest.TestCase):
    def test_fcfs_with_switch_cost(self):
        # P1=24, P2=3, P3=3, cost 1:  P1 0-24 | CS | P2 25-28 | CS | P3 29-32
        # Waiting 0, 25, 29 -> 18.  CPU busy 30 of 32 = 93.75%
        r = fcfs(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), cs_cost=1)
        self.assertEqual(order(r), [("P1", 0, 24), ("CS", 24, 25), ("P2", 25, 28),
                                    ("CS", 28, 29), ("P3", 29, 32)])
        self.assertEqual(r["avg_waiting"], 18)
        self.assertEqual(r["cpu_utilization"], 93.75)

    def test_round_robin_with_switch_cost(self):
        # P1(0,3) P2(0,3), q=2, cost 1:
        # P1 0-2 | CS | P2 3-5 | CS | P1 6-7 | CS | P2 8-9
        # 3 switches, waiting 4 and 6, busy 6 of 9 = 66.67%
        r = round_robin(procs(("P1", 0, 3), ("P2", 0, 3)), quantum=2, cs_cost=1)
        self.assertEqual(r["context_switches"], 3)
        self.assertEqual(waits(r), {"P1": 4, "P2": 6})
        self.assertEqual(r["cpu_utilization"], 66.67)

    def test_same_process_continuing_is_not_a_switch(self):
        # Only one process: its quantum expires but it keeps the CPU, so no switch.
        r = round_robin(procs(("P1", 0, 5)), quantum=2, cs_cost=3)
        self.assertEqual(r["context_switches"], 0)
        self.assertEqual(r["makespan"], 5)

    def test_sweep_utilisation_never_rises_with_cost(self):
        rows = context_switch_sweep(procs(("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1)), costs=(0, 1, 2))
        for algo in {row["algorithm"] for row in rows}:
            util = [row["cpu_utilization"] for row in rows if row["algorithm"] == algo]
            self.assertEqual(util, sorted(util, reverse=True))


if __name__ == "__main__":
    unittest.main()
