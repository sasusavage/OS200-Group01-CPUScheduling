"""
Sanity checks that every algorithm must pass, whatever the workload.

These do not check one hand-worked answer; they check rules that are always true:
- turnaround = completion - arrival, and waiting = turnaround - burst
- a process can only start after it arrives, and response <= waiting
- a process that is alone on the CPU never waits
"""
import glob
import os
import unittest

from scheduler.compare import run_all
from scheduler.loader import load_file

INPUTS = os.path.join(os.path.dirname(__file__), "..", "test_inputs")


def all_workloads():
    files = glob.glob(os.path.join(INPUTS, "*.csv")) + glob.glob(os.path.join(INPUTS, "*.json"))
    return [(os.path.basename(f), load_file(f)["processes"]) for f in sorted(files)]


class TestInvariants(unittest.TestCase):
    def test_metric_formulas_hold_for_every_process(self):
        for name, workload in all_workloads():
            for cs_cost in (0, 1):
                for r in run_all(workload, cs_cost=cs_cost):
                    for p in r["processes"]:
                        where = f"{name} / {r['algorithm']} / {p['pid']} / cs={cs_cost}"
                        self.assertEqual(p["turnaround"], p["completion"] - p["arrival"], where)
                        self.assertEqual(p["waiting"], p["turnaround"] - p["burst"], where)
                        self.assertEqual(p["response"], p["start"] - p["arrival"], where)
                        self.assertGreaterEqual(p["start"], p["arrival"], where)
                        self.assertLessEqual(p["response"], p["waiting"], where)

    def test_every_process_appears_once(self):
        for name, workload in all_workloads():
            expected = sorted(p["pid"] for p in workload)
            for r in run_all(workload):
                self.assertEqual(sorted(p["pid"] for p in r["processes"]), expected,
                                 f"{name} / {r['algorithm']}")

    def test_single_process_never_waits(self):
        workload = [{"pid": "P1", "arrival": 3, "burst": 5, "priority": 2}]
        for r in run_all(workload, quantum=1):
            p = r["processes"][0]
            self.assertEqual((p["waiting"], p["response"], p["completion"]), (0, 0, 8), r["algorithm"])
            self.assertEqual(r["context_switches"], 0, r["algorithm"])


if __name__ == "__main__":
    unittest.main()
