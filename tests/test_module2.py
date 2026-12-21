"""
Unit tests for Module 2 (Round Robin, Priority with aging).
OWNER: Godwin Dzotepe (224IT02001267)

Every expected value below was worked out by hand.
"""
import unittest

from scheduler.module1_fcfs_sjf import fcfs
from scheduler.module2_rr_priority import priority_aging, quantum_sweep, round_robin
from tests.test_module1 import order, procs, waits


class TestRoundRobin(unittest.TestCase):
    def test_textbook_quantum_4(self):
        # P1=24, P2=3, P3=3 at t=0, q=4 (Silberschatz)
        # P1 0-4 | P2 4-7 | P3 7-10 | P1 10-30
        # Waiting: P1 6, P2 4, P3 7  ->  17/3 = 5.67
        r = round_robin(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), quantum=4)
        self.assertEqual(order(r), [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)])
        self.assertEqual(waits(r), {"P1": 6, "P2": 4, "P3": 7})
        self.assertEqual(r["avg_waiting"], 5.67)

    def test_new_arrival_goes_before_preempted_process(self):
        # P1(0,4) P2(1,3) P3(2,1), q=2.  At t=2 P3 arrives as P1's quantum ends:
        # queue becomes P2, P3, P1.  P1 0-2 | P2 2-4 | P3 4-5 | P1 5-7 | P2 7-8
        # Waiting: P1 3, P2 4, P3 2 -> 9/3 = 3
        r = round_robin(procs(("P1", 0, 4), ("P2", 1, 3), ("P3", 2, 1)), quantum=2)
        self.assertEqual(order(r), [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5),
                                    ("P1", 5, 7), ("P2", 7, 8)])
        self.assertEqual(r["avg_waiting"], 3)

    def test_huge_quantum_is_fcfs(self):
        workload = procs(("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 8), ("P4", 3, 2))
        self.assertEqual(order(round_robin(workload, quantum=100)), order(fcfs(workload)))

    def test_quantum_sweep_switches_fall_as_quantum_grows(self):
        rows = quantum_sweep(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), quanta=[1, 4, 24])
        switches = [row["context_switches"] for row in rows]
        self.assertEqual(switches, sorted(switches, reverse=True))


class TestPriorityAging(unittest.TestCase):
    def test_textbook_no_aging(self):
        # Silberschatz: P1(10,p3) P2(1,p1) P3(2,p4) P4(1,p5) P5(5,p2), all at t=0
        # P2 0-1 | P5 1-6 | P1 6-16 | P3 16-18 | P4 18-19
        # Waiting: 6, 0, 16, 18, 1  ->  41/5 = 8.2
        r = priority_aging(procs(("P1", 0, 10, 3), ("P2", 0, 1, 1), ("P3", 0, 2, 4),
                                 ("P4", 0, 1, 5), ("P5", 0, 5, 2)), aging_interval=0)
        self.assertEqual([s["pid"] for s in r["timeline"]], ["P2", "P5", "P1", "P3", "P4"])
        self.assertEqual(r["avg_waiting"], 8.2)

    def test_aging_stops_starvation(self):
        # L(0, burst 2, p3) and urgent jobs H1(0,2,p1) H2(2,2,p1) H3(4,2,p1).
        # No aging:  H1 0-2 | H2 2-4 | H3 4-6 | L 6-8  -> L waits 6
        workload = procs(("L", 0, 2, 3), ("H1", 0, 2, 1), ("H2", 2, 2, 1), ("H3", 4, 2, 1))
        self.assertEqual(waits(priority_aging(workload, aging_interval=0))["L"], 6)
        # Aging every 2 units: L becomes p2 at t=2 and p1 at t=4. At t=4 L ties with H3
        # and wins on earlier arrival.  H1 0-2 | H2 2-4 | L 4-6 | H3 6-8  -> L waits 4
        r = priority_aging(workload, aging_interval=2)
        self.assertEqual(order(r), [("H1", 0, 2), ("H2", 2, 4), ("L", 4, 6), ("H3", 6, 8)])
        self.assertEqual(waits(r)["L"], 4)

    def test_preemption(self):
        # P1(0,5,p3) is preempted at t=2 by P2(2,2,p1).  P1 0-2 | P2 2-4 | P1 4-7
        r = priority_aging(procs(("P1", 0, 5, 3), ("P2", 2, 2, 1)), aging_interval=0)
        self.assertEqual(order(r), [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 7)])
        r = priority_aging(procs(("P1", 0, 5, 3), ("P2", 2, 2, 1)), aging_interval=0,
                           preemptive=False)
        self.assertEqual(order(r), [("P1", 0, 5), ("P2", 5, 7)])


if __name__ == "__main__":
    unittest.main()
