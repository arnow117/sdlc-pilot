"""Internal isolated unittest subprocess for self_check.py."""

import hashlib
from importlib.util import find_spec, module_from_spec
import inspect
import json
from pathlib import Path
import sys
import unittest

from self_check import ROOT, assertion_bytes, test_file_for


class CaseResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


def is_local_method(method, path):
    source = inspect.getsourcefile(method) if inspect.isfunction(method) or inspect.ismethod(method) else None
    return source is not None and Path(source).resolve() == path


def reviewed_suite(selector, digest):
    module_name, class_name, method_name = selector.rsplit(".", 2)
    expected = (ROOT / test_file_for(selector)).resolve()
    if not expected.is_relative_to(ROOT):
        return None
    spec = find_spec(module_name)
    if spec is None or spec.origin is None or Path(spec.origin).resolve() != expected:
        return None
    source = assertion_bytes(expected)
    if hashlib.sha256(source).hexdigest() != digest:
        return None
    module = module_from_spec(spec)
    sys.modules[module_name] = module
    exec(compile(source, str(expected), "exec"), module.__dict__)

    test_class = getattr(module, class_name, None)
    if not isinstance(test_class, type) or test_class.__module__ != module_name:
        return None
    if not is_local_method(getattr(test_class, method_name, None), expected):
        return None
    suite = unittest.TestLoader().loadTestsFromName(f"{class_name}.{method_name}", module)
    for test in suite:
        if (
            type(test) is not test_class
            or getattr(test, "_testMethodName", None) != method_name
            or not is_local_method(getattr(test, method_name, None), expected)
        ):
            return None
    return suite


def main():
    selector, digest, receipt = sys.argv[1:]
    suite = reviewed_suite(selector, digest)
    if suite is None:
        return 2
    result = suite.run(CaseResult())
    observation = {"tests_run": result.testsRun, "passed": result.passed}
    Path(receipt).write_text(json.dumps(observation), encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
