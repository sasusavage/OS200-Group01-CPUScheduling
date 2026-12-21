"""
cli.py - run the simulator in the terminal (no browser needed).

SHARED FILE - written by Godwin Dzotepe (224IT02001267)

Examples:
    python cli.py test_inputs/class_example.csv
    python cli.py test_inputs/class_example.csv --algo rr --quantum 4 --steps
    python cli.py test_inputs/edge_starvation.csv --algo priority --aging 0
    python cli.py test_inputs/mixed_workload.json --cs-cost 1
"""
import argparse
import sys

from scheduler.compare import DEFAULTS, format_table, run_all
from scheduler.loader import InputError, load_file

ALGO_NAMES = {
    "fcfs": "FCFS", "sjf": "SJF", "srtf": "SRTF",
    "rr": "Round Robin", "priority": "Priority + aging", "mlfq": "MLFQ",
}


def gantt(timeline):
    """Draw a timeline as ASCII, e.g.  | P1 | P2 |cs| P3 |  with times underneath."""
    top, times = "|", str(timeline[0]["start"])
    for seg in timeline:
        label = {"IDLE": "idle", "CS": "cs"}.get(seg["pid"], seg["pid"])
        width = max(len(label) + 2, len(str(seg["end"])) + 1, 3)
        top += label.center(width) + "|"
        times += str(seg["end"]).rjust(width + 1)
    return top + "\n" + times


def show_detail(r, steps):
    params = ", ".join(f"{k}={v}" for k, v in r["params"].items())
    print(f"\n=== {r['algorithm']}" + (f" ({params})" if params else "") + " ===")
    print(gantt(r["timeline"]))
    print("\npid  arrival burst prio  start  finish  turnaround  waiting  response")
    for p in r["processes"]:
        print(f"{p['pid']:<5}{p['arrival']:>6}{p['burst']:>6}{p['priority']:>5}{p['start']:>7}"
              f"{p['completion']:>8}{p['turnaround']:>12}{p['waiting']:>9}{p['response']:>10}")
    print(f"averages: waiting {r['avg_waiting']}, turnaround {r['avg_turnaround']}, "
          f"response {r['avg_response']}, context switches {r['context_switches']}, "
          f"CPU utilisation {r['cpu_utilization']}%")
    if steps:
        print("\nstep by step:")
        for e in r["events"]:
            print(f"  t={e['time']:>3}  {e['text']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="OS200 CPU scheduling simulator")
    ap.add_argument("file", help="workload file (.csv or .json)")
    ap.add_argument("--algo", choices=["all"] + list(ALGO_NAMES), default="all")
    ap.add_argument("--quantum", type=int, default=DEFAULTS["quantum"])
    ap.add_argument("--aging", type=int, default=DEFAULTS["aging_interval"], help="0 = no aging")
    ap.add_argument("--non-preemptive-priority", action="store_true")
    ap.add_argument("--q0", type=int, default=DEFAULTS["q0"])
    ap.add_argument("--q1", type=int, default=DEFAULTS["q1"])
    ap.add_argument("--boost", type=int, default=DEFAULTS["boost"], help="0 = no MLFQ boost")
    ap.add_argument("--cs-cost", type=int, default=DEFAULTS["cs_cost"])
    ap.add_argument("--steps", action="store_true", help="print the step-by-step event log")
    args = ap.parse_args(argv)

    try:
        workload = load_file(args.file)
        results = run_all(
            workload["processes"], quantum=args.quantum, aging_interval=args.aging,
            priority_preemptive=not args.non_preemptive_priority,
            q0=args.q0, q1=args.q1, boost=args.boost, cs_cost=args.cs_cost)
    except (InputError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    if workload["description"]:
        print(workload["description"])
    for r in results:
        if args.algo == "all" or r["algorithm"] == ALGO_NAMES[args.algo]:
            show_detail(r, args.steps)
    print("\n" + format_table(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
