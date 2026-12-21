"""
Module 2 - Round Robin (adjustable quantum) and Priority scheduling with aging

OWNER: Godwin Dzotepe (224IT02001267)

Round Robin  every process gets at most `quantum` time units, then goes to the
             back of the ready queue. Rule for ties: a process that ARRIVES at
             the same moment a quantum expires joins the queue BEFORE the
             preempted process.
             Small quantum -> good response time but many context switches.
             Huge quantum  -> it behaves exactly like FCFS.

Priority     the ready process with the LOWEST priority number runs. With
             preemption on, a more important arrival takes the CPU at once.
             Problem: a low-priority process can wait forever (starvation).
Aging        fixes starvation: every `aging_interval` time units a process
             spends waiting, its priority number goes down by 1 (more
             important), never below 0. aging_interval = 0 turns aging off.
"""
from collections import deque

from .engine import Simulation


def round_robin(processes, quantum=2, cs_cost=0):
    if quantum < 1:
        raise ValueError("the time quantum must be at least 1")
    sim = Simulation(processes, cs_cost)
    ready = deque()
    current = None
    used = 0  # time units the current process has used of its quantum
    while not sim.finished():
        ready.extend(sim.admit())
        if current is None:
            if not ready:
                sim.idle_until_next_arrival()
                continue
            current = ready.popleft()
            used = 0
            sim.dispatch(current)

        sim.snapshot(current, {"Ready": [p.pid for p in ready]})
        done = sim.run(current)
        used += 1
        if done:
            current = None
        elif used == quantum:
            ready.extend(sim.admit())  # arrivals at this instant go ahead of it
            sim.log(f"{current.pid} used its quantum of {quantum}, goes to the back of the queue")
            ready.append(current)
            current = None
    return sim.result("Round Robin", {"quantum": quantum})


def _priority_key(p):
    return (p.effective_priority, p.arrival, p.order)


def priority_aging(processes, aging_interval=4, preemptive=True, cs_cost=0):
    if aging_interval < 0:
        raise ValueError("the aging interval cannot be negative (0 turns aging off)")
    sim = Simulation(processes, cs_cost)
    ready = []
    current = None
    while not sim.finished():
        ready.extend(sim.admit())

        # Preemptive: a strictly more important process takes the CPU.
        if preemptive and current is not None and ready:
            challenger = min(ready, key=_priority_key)
            if challenger.effective_priority < current.effective_priority:
                sim.log(f"{challenger.pid} (priority {challenger.effective_priority}) preempts "
                        f"{current.pid} (priority {current.effective_priority})")
                ready.append(current)
                current = None

        if current is None:
            if not ready:
                sim.idle_until_next_arrival()
                continue
            current = min(ready, key=_priority_key)
            ready.remove(current)
            sim.dispatch(current)

        sim.snapshot(current, {"Ready": [f"{p.pid}(p{p.effective_priority})" for p in ready]})
        done = sim.run(current)

        # Aging: everyone left waiting in the ready queue gets one unit older.
        if aging_interval > 0:
            for p in ready:
                p.waited += 1
                if p.waited >= aging_interval and p.effective_priority > 0:
                    p.effective_priority -= 1
                    p.waited = 0
                    sim.log(f"aging: {p.pid} priority {p.effective_priority + 1} -> {p.effective_priority}")

        if done:
            current = None
    return sim.result("Priority + aging", {"aging_interval": aging_interval, "preemptive": preemptive})


def quantum_sweep(processes, quanta=None, cs_cost=0):
    """Analysis: run Round Robin for a range of quanta (used for the quantum chart)."""
    if quanta is None:
        quanta = range(1, max(p["burst"] for p in processes) + 1)
    rows = []
    for q in quanta:
        r = round_robin(processes, quantum=q, cs_cost=cs_cost)
        rows.append({
            "quantum": q,
            "avg_waiting": r["avg_waiting"],
            "avg_response": r["avg_response"],
            "avg_turnaround": r["avg_turnaround"],
            "context_switches": r["context_switches"],
        })
    return rows
