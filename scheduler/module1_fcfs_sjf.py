"""
Module 1 - FCFS, SJF (non-preemptive) and SRTF (preemptive SJF)

OWNER: Sasu Isaac Osafo

FCFS  runs processes in arrival order, each to completion. Simple and fair in
      order, but one long job at the front makes everyone wait (convoy effect).
SJF   when the CPU becomes free, picks the ready process with the shortest
      burst and runs it to completion. Lowest average waiting time of any
      non-preemptive policy, but long jobs can starve.
SRTF  the preemptive version of SJF: at every time unit, if a ready process
      has LESS remaining time than the running one, it takes the CPU.

Ties are broken by arrival time, then by order in the input file.
"""
from collections import deque

from .engine import Simulation


def fcfs(processes, cs_cost=0):
    sim = Simulation(processes, cs_cost)
    ready = deque()
    current = None
    while not sim.finished():
        ready.extend(sim.admit())
        if current is None:
            if not ready:
                sim.idle_until_next_arrival()
                continue
            current = ready.popleft()        # first come, first served
            sim.dispatch(current)
        sim.snapshot(current, {"Ready": [p.pid for p in ready]})
        if sim.run(current):
            current = None
    return sim.result("FCFS")


def sjf(processes, cs_cost=0):
    return _shortest_first(processes, cs_cost, preemptive=False, name="SJF")


def srtf(processes, cs_cost=0):
    return _shortest_first(processes, cs_cost, preemptive=True, name="SRTF")


def _shortest_key(p):
    # For SJF a chosen process is never interrupted, so remaining == burst.
    return (p.remaining, p.arrival, p.order)


def _shortest_first(processes, cs_cost, preemptive, name):
    """SJF and SRTF are the same loop. The only difference is the preemption check."""
    sim = Simulation(processes, cs_cost)
    ready = []
    current = None
    while not sim.finished():
        ready.extend(sim.admit())

        # SRTF only: a strictly shorter job takes the CPU away (a tie does not preempt).
        if preemptive and current is not None and ready:
            challenger = min(ready, key=_shortest_key)
            if challenger.remaining < current.remaining:
                sim.log(f"{challenger.pid} (remaining {challenger.remaining}) preempts "
                        f"{current.pid} (remaining {current.remaining})")
                ready.append(current)
                current = None

        if current is None:
            if not ready:
                sim.idle_until_next_arrival()
                continue
            current = min(ready, key=_shortest_key)
            ready.remove(current)
            sim.dispatch(current)

        sim.snapshot(current, {"Ready": [f"{p.pid}({p.remaining})" for p in ready]})
        if sim.run(current):
            current = None
    return sim.result(name)
