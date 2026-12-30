"""Copyable example for a project's existing Python unittest checks."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
ACTIVE = ("required", "optional")
MAPPED = {"automated", "manual"}
PYTHON_ARGS = ("-B", "-X", "pycache_prefix={cache}", "_unittest_case.py")
COVERAGE_STATES = ("automated", "manual", "missing", "stale", "drift", "unknown", "retired", "outside_scope")
EXECUTION_STATES = ("PASS", "FAIL", "NOT_RUN", "INCOMPLETE", "MANUAL_PENDING")


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def read_catalog(name):
    try:
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError("invalid catalog path")
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
        if not isinstance(data, dict) or not all(re.fullmatch(r"[A-Za-z0-9_-]+", key) for key in data):
            raise ValueError("invalid catalog")
        return data
    except (OSError, ValueError, RuntimeError):
        raise ValueError(f"cannot read a unique ID map from {name}") from None


def git(*args):
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(ROOT), *args],
            capture_output=True, text=True, errors="replace", timeout=5, check=False,
        )
        return result.stdout.rstrip("\n") if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def test_file_for(selector):
    return Path(*selector.split(".")[:-2]).with_suffix(".py")


def assertion_bytes(path):
    data = path.read_bytes()
    return data.replace(b"\r\n", b"\n") if path.suffix == ".py" else data


def check_inputs(case):
    selector = case.get("test")
    if not isinstance(selector, str) or not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*){2,}", selector):
        raise ValueError("expected module.Class.test_method")
    test_file = test_file_for(selector)
    if (ROOT / test_file.with_suffix("") / "__init__.py").is_file():
        raise ValueError("a same-named package shadows the selected test file")
    extra = case.get("assertion_inputs", [])
    if not isinstance(extra, list) or not all(isinstance(path, str) for path in extra):
        raise ValueError("invalid assertion input paths")
    files = {}
    for name in sorted(set([test_file.as_posix(), PYTHON_ARGS[-1], *extra])):
        relative = Path(name)
        path = ROOT / relative
        if relative.is_absolute() or not path.resolve().is_relative_to(ROOT) or not path.is_file():
            raise ValueError("assertion input must be a file inside the example directory")
        files[name] = hashlib.sha256(assertion_bytes(path)).hexdigest()
    return selector, test_file.as_posix(), files


def assess(scenario_id, scenario, case):
    scope = scenario.get("status") if isinstance(scenario, dict) else None
    row = {"id": scenario_id, "scope": scope, "execution": "NOT_RUN"}
    if scope in ("retired", "unknown"):
        return dict(row, coverage=scope)
    if scope not in ACTIVE:
        raise ValueError(f"unknown scope classification for {scenario_id}")
    row["revision"] = scenario.get("revision")
    kind = scenario.get("method")
    expect = scenario.get("expect")
    if type(row["revision"]) is not int or row["revision"] < 1:
        return dict(row, coverage="unknown", reason="missing current revision")
    if kind not in ("automated", "manual") or not isinstance(expect, str) or not expect.strip():
        return dict(row, coverage="unknown", reason="missing current method or expected behavior")
    if case is None:
        return dict(row, coverage="missing", reason="no check for this scenario")
    if not isinstance(case, dict) or type(case.get("revision")) is not int:
        return dict(row, coverage="unknown", reason="invalid check record")
    if case["revision"] != row["revision"]:
        return dict(row, coverage="stale", check_revision=case["revision"])

    try:
        if kind == "automated":
            selector, test_file, files = check_inputs(case)
            row["test"] = selector
            row["test_source_sha256"] = files[test_file]
            row["command"] = [sys.executable, "-B", str(ROOT / "self_check.py"), "run", "--case", scenario_id]
            inputs = [list(PYTHON_ARGS), selector, files]
        else:
            procedure = case.get("procedure")
            if not isinstance(procedure, str) or not procedure.strip():
                raise ValueError("expected manual steps and an observer")
            inputs = procedure
    except ValueError as error:
        return dict(row, coverage="drift", reason=str(error))
    except (OSError, RuntimeError):
        return dict(row, coverage="drift", reason="check input missing or invalid")

    reviewed_inputs = [scenario_id, row["revision"], kind, expect, inputs]
    fingerprint = hashlib.sha256(json.dumps(reviewed_inputs, sort_keys=True).encode()).hexdigest()
    row["observed_fingerprint"] = fingerprint
    if case.get("reviewed_fingerprint") != fingerprint:
        return dict(row, coverage="drift", reason="current inputs differ from reviewed inputs")
    return dict(row, coverage=kind)


def execute(row):
    if row["coverage"] == "manual":
        row["execution"] = "MANUAL_PENDING"
        return
    selector = row["test"]
    try:
        with tempfile.TemporaryDirectory(prefix="self-check-") as directory:
            receipt = Path(directory) / "result.json"
            # -B prevents writes, but imports can still read stale bytecode.
            args = [arg.format(cache=Path(directory) / "pycache") for arg in PYTHON_ARGS]
            result = subprocess.run(
                [sys.executable, *args, selector, row["test_source_sha256"], str(receipt)], cwd=ROOT,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False,
            )
            row["exit_code"] = result.returncode
            if result.returncode == 2:
                row.update(coverage="drift", reason="test selection does not match the reviewed source")
                return
            if result.returncode != 0:
                row["execution"] = "FAIL"
                return
            observed = json.loads(receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        row.update(execution="NOT_RUN", reason="could not obtain a structured test result")
        return
    except subprocess.TimeoutExpired:
        row.update(execution="INCOMPLETE", reason="the test command timed out")
        return
    if observed == {"tests_run": 1, "passed": [selector]}:
        row["execution"] = "PASS"
    else:
        row.update(execution="NOT_RUN", reason="the expected test did not report one unskipped pass")


def counts(rows):
    return {
        "total": len(rows),
        "coverage": {state: sum(row["coverage"] == state for row in rows) for state in COVERAGE_STATES},
        "execution": {state: sum(row["execution"] == state for row in rows) for state in EXECUTION_STATES},
    }


def summarize(mode, required, selected, gaps):
    if mode == "audit":
        return ("attention", 2) if gaps else ("coverage_only", 0)
    if any(row["execution"] == "FAIL" for row in selected):
        return "fail", 1
    if gaps or any(row["execution"] != "PASS" for row in selected):
        return "attention", 2
    if required and all(row["execution"] == "PASS" for row in required):
        return "pass", 0
    return "partial", 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("doctor")
    commands.add_parser("audit")
    commands.add_parser("run").add_argument("--case")
    args = parser.parse_args()

    head = git("rev-parse", "--verify", "HEAD")
    report = {
        "mode": args.mode,
        "version": {"head": head, "source": "working_tree"},
        "coverage": "unknown",
        "execution": "NOT_RUN",
    }
    try:
        scope = read_catalog("scope.json")
        checks = read_catalog("checks.json")
        if args.mode == "doctor":
            status, code = ("ready", 0) if head else ("attention", 2)
        else:
            rows = [assess(key, scenario, checks.get(key)) for key, scenario in sorted(scope.items())]
            rows.extend(
                {"id": key, "coverage": "outside_scope", "execution": "NOT_RUN"}
                for key in sorted(checks.keys() - scope.keys())
            )
            required = [row for row in rows if row.get("scope") == "required"]
            report["cases"] = rows
            selected = []
            if args.mode == "run":
                selected = required
                if args.case is not None:
                    selected = [row for row in rows if row["id"] == args.case and row.get("scope") in ACTIVE]
                    if not selected:
                        raise ValueError("case is not in the active scope")
                for row in selected:
                    if row["coverage"] in MAPPED:
                        execute(row)
            gaps = any(row["coverage"] not in MAPPED for row in required)
            report["coverage"] = "gaps" if gaps else "complete" if required else "no_required_cases"
            other = [row for row in rows if row.get("scope") != "required"]
            report["counts"] = {"required": counts(required), "other": counts(other)}
            outcomes = {row["execution"] for row in required}
            if "FAIL" in outcomes:
                report["execution"] = "FAIL"
            elif outcomes == {"PASS"}:
                report["execution"] = "PASS"
            elif outcomes - {"NOT_RUN"}:
                report["execution"] = "PENDING"
            status, code = summarize(args.mode, required, selected, gaps)
    except ValueError as exc:
        status, code = "fail", 1
        report["reason"] = str(exc)
    print(json.dumps(dict(report, status=status), indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
