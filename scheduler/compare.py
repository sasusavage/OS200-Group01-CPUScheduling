"""
compare.py - runs every algorithm on the same input and builds the comparison table.

SHARED FILE - written by Godwin Dzotepe (224IT02001267)
"""
from .module1_fcfs_sjf import fcfs, sjf, srtf
from .module2_rr_priority import priority_aging, round_robin
from .module3_mlfq import mlfq

DEFAULTS = {
    "quantum": 2,               # Round Robin
    "aging_interval": 4,        # Priority: 0 = no aging
    "priority_preemptive": True,
    "q0": 2,                    # MLFQ
    "q1": 4,
    "boost": 0,                 # MLFQ: 0 = no priority boost
    "cs_cost": 0,               # all algorithms
}

# (key in the result, column title, True if a lower value is better)
METRICS = [
    ("avg_waiting", "Avg wait", True),
    ("avg_turnaround", "Avg turnaround", True),
    ("avg_response", "Avg response", True),
    ("max_waiting", "Max wait", True),
    ("context_switches", "Switches", True),
    ("cpu_utilization", "CPU util %", False),
    ("throughput", "Throughput", False),
]


def run_all(processes, **params):
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown parameter(s): {', '.join(sorted(unknown))}")
    p = {**DEFAULTS, **params}
    cs = p["cs_cost"]
    return [
        fcfs(processes, cs_cost=cs),
        sjf(processes, cs_cost=cs),
        srtf(processes, cs_cost=cs),
        round_robin(processes, quantum=p["quantum"], cs_cost=cs),
        priority_aging(processes, aging_interval=p["aging_interval"],
                       preemptive=p["priority_preemptive"], cs_cost=cs),
        mlfq(processes, q0=p["q0"], q1=p["q1"], boost=p["boost"], cs_cost=cs),
    ]


def best_by_metric(results):
    """For each metric, the algorithm name(s) with the best value (ties included)."""
    best = {}
    for key, _, lower_better in METRICS:
        values = [r[key] for r in results]
        target = min(values) if lower_better else max(values)
        best[key] = [r["algorithm"] for r in results if r[key] == target]
    return best


def format_table(results):
    """The comparison table as plain text (used by the command-line version)."""
    best = best_by_metric(results)
    headers = ["Algorithm"] + [title for _, title, _ in METRICS]
    rows = []
    for r in results:
        row = [r["algorithm"]]
        for key, _, _ in METRICS:
            mark = "*" if r["algorithm"] in best[key] else " "
            row.append(f"{r[key]}{mark}")
        rows.append(row)
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = "+".join("-" * (w + 2) for w in widths)
    out = [" | ".join(h.ljust(w) for h, w in zip(headers, widths)), line]
    out += [" | ".join(str(c).ljust(w) for c, w in zip(row, widths)) for row in rows]
    out.append("* = best value in that column")
    return "\n".join(out)
