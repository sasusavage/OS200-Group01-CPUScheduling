# OS200 Group 01: CPU Scheduling Simulator (Option 1)

A simulator that runs six CPU-scheduling algorithms on the same workload, shows step by step what
the CPU and ready queue are doing, and compares the results in one table with charts.

| Member | GitHub | Module owned |
|---|---|---|
| Sasu Isaac Osafo | [@sasusavage](https://github.com/sasusavage) | **Module 1:** FCFS, SJF, SRTF |
| Godwin Dzotepe (224IT02001267) | [@Godwin-Dzotepe](https://github.com/Godwin-Dzotepe) | **Module 2:** Round Robin (set the quantum), Priority with aging |
| [Member 3 full name] | `@github-username` | **Module 3:** MLFQ and context-switch cost |

Shared work (each file names its author at the top): input loader (Member 1), comparison table and
command-line version (Member 2), simulation engine (Members 1 and 3), web display (all three: see `static/app.js`).

## Install

Needs Python 3.9 or newer.

```bash
pip install -r requirements.txt
```

## Run

**Web version (charts, Gantt playback, live parameters):**

```bash
python app.py
```

Then open **http://127.0.0.1:5050**. (It uses port 5050 because macOS's AirPlay Receiver takes 5000.
Use another port with `PORT=8000 python app.py`.)

- **Simulator tab:** pick a test file or upload your own CSV/JSON, change any parameter (time quantum,
  aging interval, preemptive priority, MLFQ quanta, boost period, context-switch cost) and every
  algorithm re-runs at once. The comparison table shows the best value in each column in bold, plus
  what each value **was** before your change. Press **Play** (or the space bar), or step with the
  arrow keys, to watch the Gantt charts fill in. Click any row to see that algorithm's ready queue,
  event log and per-process results at that moment.
- **Analysis tab:** the Round Robin quantum sweep (waiting, response and context switches for every
  quantum), and the context-switch cost sweep (CPU utilisation and turnaround for costs 0 to 4).
- **Code tab:** the source of each module and its tests, plus a button that runs the unit tests.

**Command-line version:**

```bash
python cli.py test_inputs/class_example.csv                          # every algorithm + comparison table
python cli.py test_inputs/class_example.csv --algo rr --quantum 4 --steps   # one algorithm, step by step
python cli.py test_inputs/edge_starvation.csv --algo priority --aging 0     # watch P1 starve
python cli.py test_inputs/mixed_workload.json --cs-cost 1                    # add context-switch cost
python cli.py --help
```

## Test

```bash
python -m unittest -v
```

There are 29 tests. Each module's file checks answers worked out by hand from the class examples
(Silberschatz, *Operating System Concepts*):

| File | Owner | Hand-worked cases |
|---|---|---|
| `tests/test_module1.py` | Member 1 | FCFS convoy effect (avg wait 17), SJF (avg wait 7), SRTF (avg wait 6.5), idle gap |
| `tests/test_module2.py` | Member 2 | RR q=4 (avg wait 5.67), new arrival goes before the preempted process, priority (avg wait 8.2), aging stops starvation |
| `tests/test_module3.py` | Member 3 | MLFQ demotion trace, higher-queue preemption, boost, context-switch cost on FCFS and RR |
| `tests/test_loader.py` | shared | CSV/JSON parsing, bad input rejected, every test input runs |
| `tests/test_invariants.py` | shared | Rules true for every algorithm: turnaround/waiting/response formulas, every process finishes once, a lone process never waits |

## Input format

CSV (lines starting with `#` are a description that the app displays):

```csv
# Short description of the workload
pid,arrival,burst,priority
P1,0,8,3
P2,1,4,1
```

JSON: `{"description": "...", "processes": [{"pid": "P1", "arrival": 0, "burst": 8, "priority": 3}]}`

`priority` is optional (default 1). **A lower number means more important.** Arrival must be at least 0,
burst at least 1, all whole numbers, and every pid unique. Bad files get a clear error message.

| Test input | What it tests |
|---|---|
| `class_example.csv` | The textbook SRTF example, so the results can be checked by hand |
| `mixed_workload.json` | Short and long jobs, and a late arrival after the CPU has gone idle (JSON format) |
| `edge_starvation.csv` | **Edge case:** a low-priority job and a stream of urgent ones. Without aging or boost it starves |
| `edge_ties_and_gaps.csv` | **Edge case:** identical processes, an arrival exactly when a quantum ends, a 1-unit job, an idle gap, two jobs arriving together |

## Rules the simulator follows

These are the decisions that change answers, written down so a hand-worked answer can be compared:

- **Ties:** equal choices go to the earlier arrival, then to the earlier row in the input file.
- **SRTF / preemptive priority:** a newcomer preempts only if it is *strictly* better. A tie does not preempt.
- **Round Robin:** a process arriving at the same moment a quantum expires joins the queue *before* the preempted process.
- **Aging:** every `aging_interval` time units a process spends in the ready queue, its priority number drops by 1 (never below 0). `0` turns aging off.
- **MLFQ:** three queues: Q0 (RR, q0), Q1 (RR, q1), Q2 (FCFS). New processes enter Q0. Using a whole quantum means demotion one level. An arrival in a higher queue preempts a lower-level process, which goes to the back of its own queue. Every `boost` time units all processes return to Q0 (`0` = off).
- **Context switch:** each time the CPU starts a different process from the last one it ran. The first dispatch is free. The cost is time when no process runs (the dark **CS** blocks).
- **Metrics:** turnaround = finish − arrival; waiting = turnaround − burst; response = first run − arrival;
  CPU utilisation = time spent running processes ÷ (finish of last process − first arrival).

## Project layout

```
scheduler/
  engine.py               shared: the simulated CPU, timeline, event log, metrics
  loader.py               shared: reads and checks CSV / JSON input
  module1_fcfs_sjf.py     Module 1: FCFS, SJF, SRTF
  module2_rr_priority.py  Module 2: Round Robin, Priority + aging, quantum sweep
  module3_mlfq.py         Module 3: MLFQ, context-switch cost sweep
  compare.py              shared: runs all algorithms, comparison table
app.py                    web server (Flask)
cli.py                    command-line version
templates/, static/       web page, charts, Gantt player
test_inputs/              the four test workloads
tests/                    unit tests
```

## Use of AI tools

[Say honestly how the group used AI tools, as the brief requires. For example: which parts were
generated or reviewed with an AI assistant, what you changed, and how each member checked they can
explain their module. Put the same statement in the report.]

## References

- A. Silberschatz, P. B. Galvin, G. Gagne, *Operating System Concepts*: the worked examples in the tests.
- R. H. Arpaci-Dusseau, A. C. Arpaci-Dusseau, *Operating Systems: Three Easy Pieces*, chapter 8 (MLFQ rules, priority boost).
