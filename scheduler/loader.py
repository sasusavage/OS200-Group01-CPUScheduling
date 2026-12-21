"""
loader.py - reads a workload (a list of processes) from a CSV or JSON file and checks it.

SHARED FILE - written by [Member 1 - full name]

CSV  (lines starting with # are a description, shown in the app):
    # Short description of the workload
    pid,arrival,burst,priority
    P1,0,8,3

JSON:
    {"description": "...", "processes": [{"pid": "P1", "arrival": 0, "burst": 8, "priority": 3}]}
    or just the list [...]

priority is optional (default 1). A LOWER number means a MORE important process.
"""
import csv
import io
import json
import os

MAX_PROCESSES = 100
MAX_TOTAL_BURST = 2000


class InputError(ValueError):
    """The workload file is missing something or has a bad value."""


def load_file(path):
    """Load a .csv or .json workload from disk."""
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    with open(path, encoding="utf-8") as f:
        return parse_text(f.read(), ext)


def parse_text(text, fmt):
    """Parse workload text. fmt is 'csv' or 'json'. Returns {"description", "processes"}."""
    if fmt == "csv":
        description, records = _read_csv(text)
    elif fmt == "json":
        description, records = _read_json(text)
    else:
        raise InputError(f"unsupported file type '.{fmt}' - use .csv or .json")
    return {"description": description, "processes": _validate(records)}


def _read_csv(text):
    comments, lines = [], []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            comments.append(stripped.lstrip("#").strip())
        elif stripped:
            lines.append(stripped)
    if not lines:
        raise InputError("the CSV file has no header row")
    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    reader.fieldnames = [h.strip().lower() for h in reader.fieldnames]
    return " ".join(comments), list(reader)


def _read_json(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise InputError(f"invalid JSON: {e}") from None
    if isinstance(data, dict):
        return str(data.get("description", "")), data.get("processes", [])
    return "", data


def _whole_number(value, field, where, minimum):
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError
        number = int(str(value).strip()) if not isinstance(value, (int, float)) else int(value)
    except (TypeError, ValueError):
        raise InputError(f"{where}: {field} must be a whole number, got {value!r}") from None
    if number < minimum:
        raise InputError(f"{where}: {field} must be at least {minimum}, got {number}")
    return number


def _validate(records):
    if not isinstance(records, list) or not records:
        raise InputError("the file contains no processes")
    if len(records) > MAX_PROCESSES:
        raise InputError(f"too many processes ({len(records)}); the limit is {MAX_PROCESSES}")
    processes, seen = [], set()
    for i, rec in enumerate(records, start=1):
        where = f"process #{i}"
        if not isinstance(rec, dict):
            raise InputError(f"{where}: expected fields pid, arrival, burst")
        for field in ("pid", "arrival", "burst"):
            if rec.get(field) in (None, ""):
                raise InputError(f"{where}: missing '{field}'")
        pid = str(rec["pid"]).strip()
        where = f"process #{i} ({pid})"
        if pid in seen:
            raise InputError(f"{where}: duplicate pid '{pid}'")
        seen.add(pid)
        priority = rec.get("priority")
        processes.append({
            "pid": pid,
            "arrival": _whole_number(rec["arrival"], "arrival", where, 0),
            "burst": _whole_number(rec["burst"], "burst", where, 1),
            "priority": 1 if priority in (None, "") else _whole_number(priority, "priority", where, 0),
        })
    total = sum(p["burst"] for p in processes)
    if total > MAX_TOTAL_BURST:
        raise InputError(f"total burst time {total} is too large (limit {MAX_TOTAL_BURST})")
    return processes
