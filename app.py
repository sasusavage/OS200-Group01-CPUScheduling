"""
app.py - the web version of the simulator (Flask). Run:  python app.py  then open http://127.0.0.1:5050

SHARED FILE - written by [Member 3 - full name]
"""
import os
import subprocess
import sys

from flask import Flask, abort, jsonify, render_template, request

from scheduler.compare import DEFAULTS, METRICS, best_by_metric, run_all
from scheduler.loader import InputError, load_file, parse_text
from scheduler.module2_rr_priority import quantum_sweep
from scheduler.module3_mlfq import context_switch_sweep

ROOT = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(ROOT, "test_inputs")

# Files the "Code" tab may show (so presenters never leave the page and the clock stays visible).
SOURCES = {
    "Module 1 - FCFS, SJF, SRTF": "scheduler/module1_fcfs_sjf.py",
    "Module 2 - Round Robin, Priority": "scheduler/module2_rr_priority.py",
    "Module 3 - MLFQ, context switches": "scheduler/module3_mlfq.py",
    "Shared - engine": "scheduler/engine.py",
    "Shared - loader": "scheduler/loader.py",
    "Shared - comparison": "scheduler/compare.py",
    "Tests - Module 1": "tests/test_module1.py",
    "Tests - Module 2": "tests/test_module2.py",
    "Tests - Module 3": "tests/test_module3.py",
}

INT_PARAMS = {  # name: smallest allowed value
    "quantum": 1, "aging_interval": 0, "q0": 1, "q1": 1, "boost": 0, "cs_cost": 0,
}

app = Flask(__name__)


def datasets():
    return sorted(f for f in os.listdir(INPUTS) if f.endswith((".csv", ".json")))


def read_params(body):
    params = {}
    for name, minimum in INT_PARAMS.items():
        raw = body.get(name, DEFAULTS[name])
        try:
            value = int(raw)
        except (TypeError, ValueError):
            raise InputError(f"{name} must be a whole number") from None
        if value < minimum or value > 1000:
            raise InputError(f"{name} must be between {minimum} and 1000")
        params[name] = value
    params["priority_preemptive"] = bool(body.get("priority_preemptive", True))
    return params


def read_workload(body):
    upload = body.get("upload")
    if upload:
        ext = os.path.splitext(str(upload.get("name", "")))[1].lower().lstrip(".")
        workload = parse_text(str(upload.get("text", "")), ext)
        workload["name"] = os.path.basename(str(upload.get("name")))
        return workload
    name = body.get("dataset")
    if name not in datasets():
        raise InputError("pick one of the test input files or upload your own")
    workload = load_file(os.path.join(INPUTS, name))
    workload["name"] = name
    return workload


@app.route("/")
def index():
    return render_template("index.html", datasets=datasets(), defaults=DEFAULTS,
                           sources=list(SOURCES))


@app.route("/api/simulate", methods=["POST"])
def simulate():
    body = request.get_json(silent=True) or {}
    try:
        workload = read_workload(body)
        params = read_params(body)
        processes = workload["processes"]
        results = run_all(processes, **params)
        max_burst = max(p["burst"] for p in processes)
        analysis = {
            "quantum": quantum_sweep(processes, range(1, min(max_burst, 30) + 1), params["cs_cost"]),
            "cs_cost": context_switch_sweep(processes, (0, 1, 2, 3, 4),
                                            **{k: v for k, v in params.items() if k != "cs_cost"}),
        }
    except (InputError, ValueError) as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({
        "workload": workload,
        "params": params,
        "results": results,
        "best": best_by_metric(results),
        "metrics": [{"key": k, "title": t, "lower_better": lb} for k, t, lb in METRICS],
        "analysis": analysis,
    })


@app.route("/api/source")
def source():
    path = SOURCES.get(request.args.get("name", ""))
    if not path:
        abort(404)
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return jsonify({"path": path, "text": f.read()})


@app.route("/api/tests", methods=["POST"])
def run_tests():
    """Run the unit tests from the page, so the presenter never has to leave the browser."""
    proc = subprocess.run([sys.executable, "-m", "unittest", "-v"], cwd=ROOT,
                          capture_output=True, text=True, timeout=120)
    return jsonify({"ok": proc.returncode == 0, "output": proc.stderr + proc.stdout})


if __name__ == "__main__":
    # Port 5050, not 5000: on macOS, AirPlay Receiver already uses 5000.
    app.run(debug=True, port=int(os.environ.get("PORT", 5050)))
