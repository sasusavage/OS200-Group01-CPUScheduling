"""
Module 3 - Multi-Level Feedback Queue (MLFQ) and context-switch cost

OWNER: [Member 3 - full name]

MLFQ with three queues:
    Q0  Round Robin, quantum q0   (highest priority, new processes start here)
    Q1  Round Robin, quantum q1
    Q2  FCFS                      (lowest priority)

Rules:
  1. The CPU always runs a process from the highest non-empty queue.
  2. A process that uses its WHOLE quantum is demoted one level
     (it looks CPU-bound). One that finishes earlier stays put.
  3. If a process arrives in a higher queue, it preempts the running lower-level
     process, which goes to the back of its own queue.
  4. Priority boost: every `boost` time units, every process moves back to Q0,
     so long jobs stuck in Q2 cannot starve. boost = 0 turns it off.

Context-switch cost: the engine charges `cs_cost` time units of pure overhead
(the dark CS blocks) each time the CPU changes process. context_switch_sweep()
measures how CPU utilisation and turnaround get worse as that cost grows.
"""
from collections import deque

from .engine import Simulation


def mlfq(processes, q0=2, q1=4, boost=0, cs_cost=0):
    if q0 < 1 or q1 < 1:
        raise ValueError("MLFQ quanta must be at least 1")
    if boost < 0:
        raise ValueError("the boost period cannot be negative (0 turns it off)")
    quanta = [q0, q1, None]  # None = FCFS, run to completion
    queues = [deque(), deque(), deque()]
    sim = Simulation(processes, cs_cost)
    current = None
    used = 0
    next_boost = boost

    while not sim.finished():
        for p in sim.admit():
            p.level = 0
            queues[0].append(p)  # rule: every new process starts in Q0

        # Rule 4: priority boost.
        if boost and sim.time >= next_boost:
            while next_boost <= sim.time:
                next_boost += boost
            moved = [p for p in list(queues[1]) + list(queues[2])]
            if current is not None and current.level > 0:
                moved.append(current)
            for p in moved:
                p.level = 0
            for level in (1, 2):
                queues[0].extend(queues[level])
                queues[level].clear()
            if current in moved:
                used = 0  # it starts a fresh Q0 quantum
            if moved:
                sim.log("priority boost: " + ", ".join(p.pid for p in moved) + " move back to Q0")

        # Rule 3: a process waiting in a higher queue preempts the running one.
        if current is not None and any(queues[lvl] for lvl in range(current.level)):
            sim.log(f"{current.pid} (Q{current.level}) is preempted by a process in a higher queue")
            queues[current.level].append(current)
            current = None

        if current is None:
            level = next((lvl for lvl in range(3) if queues[lvl]), None)
            if level is None:
                sim.idle_until_next_arrival()
                continue
            current = queues[level].popleft()
            used = 0
            sim.dispatch(current)

        sim.snapshot(current, {f"Q{i}": [p.pid for p in q] for i, q in enumerate(queues)})
        done = sim.run(current)
        used += 1
        if done:
            current = None
            continue

        # Rule 2: used the whole quantum -> demote.
        quantum = quanta[current.level]
        if quantum is not None and used >= quantum:
            current.level = min(2, current.level + 1)
            sim.log(f"{current.pid} used its full quantum of {quantum}, demoted to Q{current.level}")
            queues[current.level].append(current)
            current = None

    return sim.result("MLFQ", {"q0": q0, "q1": q1, "boost": boost})


def context_switch_sweep(processes, costs=(0, 1, 2, 3), **params):
    """Analysis: run every algorithm at several context-switch costs."""
    from .compare import run_all  # imported here to avoid a circular import

    rows = []
    for cost in costs:
        for r in run_all(processes, **{**params, "cs_cost": cost}):
            rows.append({
                "cs_cost": cost,
                "algorithm": r["algorithm"],
                "cpu_utilization": r["cpu_utilization"],
                "avg_turnaround": r["avg_turnaround"],
                "context_switches": r["context_switches"],
            })
    return rows
