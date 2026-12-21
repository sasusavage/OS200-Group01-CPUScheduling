"""
engine.py - the simulated CPU that every scheduling algorithm drives.

SHARED FILE
  Timeline, event log and metrics ......... [Member 1 - full name]
  Context-switch accounting ............... [Member 3 - full name]
  (Change these to whoever actually wrote each part.)

An algorithm only decides WHICH process runs next. This class does the
bookkeeping: the clock, arrivals, context switches, the Gantt timeline, the
step-by-step event log and the final metrics. Every algorithm uses it the
same way, one time unit at a time:

    sim = Simulation(processes, cs_cost)
    while not sim.finished():
        ready += sim.admit()     # processes whose arrival time has come
        p = <pick one>           # <- the only part that differs per algorithm
        sim.dispatch(p)          # pays the context-switch cost if p is new
        sim.run(p)               # p runs for one time unit
    return sim.result("FCFS")

Context-switch rule used everywhere: whenever the CPU starts running a
DIFFERENT process from the one it ran last, that is one context switch and
it costs `cs_cost` time units during which no process runs. The very first
dispatch is free.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int
    order: int                       # row in the input file, used to break ties
    remaining: int = 0
    first_run: Optional[int] = None  # time it first got the CPU (for response time)
    completion: Optional[int] = None
    # Used by only some algorithms:
    effective_priority: int = 0      # priority after aging (Module 2)
    waited: int = 0                  # units waited since its last aging step (Module 2)
    level: int = 0                   # MLFQ queue it is in (Module 3)

    def __post_init__(self) -> None:
        self.remaining = self.burst
        self.effective_priority = self.priority


class Simulation:
    def __init__(self, processes: List[dict], cs_cost: int = 0) -> None:
        if cs_cost < 0:
            raise ValueError("context-switch cost cannot be negative")
        if not processes:
            raise ValueError("there are no processes to schedule")
        self.cs_cost = cs_cost
        self.processes = [
            Process(p["pid"], p["arrival"], p["burst"], p.get("priority", 1), i)
            for i, p in enumerate(processes)
        ]
        # Processes that have not arrived yet, earliest first.
        self._incoming = sorted(self.processes, key=lambda p: (p.arrival, p.order))
        self.time = 0
        self.timeline: List[dict] = []   # Gantt segments: {"pid", "start", "end"}
        self.events: List[dict] = []     # step-by-step log: {"time", "text"}
        self.snapshots: List[dict] = []  # what was running / waiting at each tick
        self.context_switches = 0
        self._last_pid: Optional[str] = None
        self._done = 0

    # ------------------------------------------------------------------ clock
    def finished(self) -> bool:
        return self._done == len(self.processes)

    def admit(self) -> List[Process]:
        """Return the processes that have arrived by now (each one only once)."""
        arrived = []
        while self._incoming and self._incoming[0].arrival <= self.time:
            p = self._incoming.pop(0)
            arrived.append(p)
            self.log(f"{p.pid} arrives (burst {p.burst}, priority {p.priority})", p.arrival)
        return arrived

    def idle_until_next_arrival(self) -> None:
        """Nothing is ready: jump the clock to the next arrival."""
        nxt = self._incoming[0].arrival
        self._add_segment("IDLE", self.time, nxt)
        self.log(f"CPU idle until t={nxt}")
        self.time = nxt

    # -------------------------------------------------------------- running
    def dispatch(self, p: Process) -> None:
        """Give the CPU to p. Charges a context switch if p is not the last one to run."""
        if p.pid == self._last_pid:
            return  # the same process keeps the CPU: no switch
        if self._last_pid is not None:
            self.context_switches += 1
            if self.cs_cost:
                self._add_segment("CS", self.time, self.time + self.cs_cost)
                self.log(f"context switch {self._last_pid} -> {p.pid} costs {self.cs_cost}")
                self.time += self.cs_cost
        if p.first_run is None:
            p.first_run = self.time
        self.log(f"{p.pid} gets the CPU")
        self._last_pid = p.pid

    def run(self, p: Process, units: int = 1) -> bool:
        """Run p for `units` time units. Returns True if p has just finished."""
        self._add_segment(p.pid, self.time, self.time + units)
        self.time += units
        p.remaining -= units
        if p.remaining == 0:
            p.completion = self.time
            self._done += 1
            self.log(f"{p.pid} finishes (turnaround {self.time - p.arrival})")
            return True
        return False

    # ------------------------------------------------------------ recording
    def snapshot(self, running: Optional[Process], queues: Dict[str, List[str]]) -> None:
        """Record the ready queue(s) at this tick, for the step-by-step view."""
        self.snapshots.append({
            "time": self.time,
            "running": running.pid if running else None,
            "queues": {name: list(items) for name, items in queues.items()},
        })

    def log(self, text: str, time: Optional[int] = None) -> None:
        self.events.append({"time": self.time if time is None else time, "text": text})

    def _add_segment(self, pid: str, start: int, end: int) -> None:
        last = self.timeline[-1] if self.timeline else None
        if last and last["pid"] == pid and last["end"] == start:
            last["end"] = end  # same process keeps running: extend its bar
        else:
            self.timeline.append({"pid": pid, "start": start, "end": end})

    # -------------------------------------------------------------- metrics
    def result(self, name: str, params: Optional[dict] = None) -> dict:
        rows = []
        for p in self.processes:
            turnaround = p.completion - p.arrival
            rows.append({
                "pid": p.pid,
                "arrival": p.arrival,
                "burst": p.burst,
                "priority": p.priority,
                "start": p.first_run,
                "completion": p.completion,
                "turnaround": turnaround,           # completion - arrival
                "waiting": turnaround - p.burst,    # time spent ready but not running
                "response": p.first_run - p.arrival,  # time until it first ran
            })
        n = len(rows)
        span = self.time - min(p.arrival for p in self.processes)
        busy = sum(s["end"] - s["start"] for s in self.timeline if s["pid"] not in ("IDLE", "CS"))
        self.events.sort(key=lambda e: e["time"])  # stable: same-time events keep their order
        return {
            "algorithm": name,
            "params": params or {},
            "processes": rows,
            "timeline": self.timeline,
            "events": self.events,
            "snapshots": self.snapshots,
            "avg_waiting": round(sum(r["waiting"] for r in rows) / n, 2),
            "avg_turnaround": round(sum(r["turnaround"] for r in rows) / n, 2),
            "avg_response": round(sum(r["response"] for r in rows) / n, 2),
            "max_waiting": max(r["waiting"] for r in rows),
            "context_switches": self.context_switches,
            "makespan": self.time,
            "cpu_utilization": round(100 * busy / span, 2) if span else 0.0,
            "throughput": round(n / span, 3) if span else 0.0,
        }
