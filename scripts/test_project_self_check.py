"""Exercise the copyable project self-check in disposable Git repositories."""

import json
import os
from pathlib import Path
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_support import git, initialize_git_repo


ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "skills" / "sdlc" / "references"
EXAMPLE = REFERENCE / "templates" / "project-self-check"
FREE = "CHECKOUT-FREE"
MANUAL = "CHECKOUT-WORDING"


def invoke(directory, *args):
    return subprocess.run(
        [sys.executable, "-B", *args], cwd=directory, capture_output=True, text=True, check=False,
    )


class ProjectSelfCheckTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name).resolve()
        self.repo = self.scratch / "source"
        initialize_git_repo(self.repo, readme="# Checkout\n\n[Self-check](checks/README.md)\n")
        self.directory = self.repo / "checks"
        shutil.copytree(EXAMPLE, self.directory)

    def read(self, name):
        return json.loads((self.directory / name).read_text(encoding="utf-8"))

    def write(self, name, data):
        (self.directory / name).write_text(json.dumps(data), encoding="utf-8")

    def check(self, *args, code):
        process = invoke(self.directory, "self_check.py", *args)
        self.assertEqual(process.returncode, code, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        for group in report.get("counts", {}).values():
            self.assertEqual(sum(group["coverage"].values()), group["total"])
            self.assertEqual(sum(group["execution"].values()), group["total"])
        return report

    def case(self, report, key):
        return next(row for row in report["cases"] if row["id"] == key)

    def review_inputs(self, *ids):
        report = self.check("audit", code=2)
        checks = self.read("checks.json")
        for key in ids:
            row = self.case(report, key)
            self.assertEqual(row["coverage"], "drift")
            checks[key]["reviewed_fingerprint"] = row["observed_fingerprint"]
        self.write("checks.json", checks)

    def change_source(self, filename, old, new):
        path = self.directory / filename
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_new_required_scenario_is_missing_even_when_old_suite_passes(self):
        new_id = "CHECKOUT-EMPTY"
        scope = self.read("scope.json")
        scope[new_id] = dict(status="required", method="automated", revision=1,
                             expect="An empty cart incurs no shipping fee.")
        self.write("scope.json", scope)
        native = invoke(self.directory, "-m", "unittest", "-v", "test_checkout")
        self.assertEqual(native.returncode, 0, native.stderr)
        self.assertIn("Ran 1 test", native.stderr)
        before = self.check("run", code=2)
        self.assertEqual(before["coverage"], "gaps")
        self.assertEqual(self.case(before, FREE)["execution"], "PASS")
        self.assertEqual(self.case(before, new_id)["coverage"], "missing")
        self.assertEqual(self.case(before, new_id)["execution"], "NOT_RUN")
        counts = before["counts"]["required"]
        self.assertEqual(counts["total"], 2)
        self.assertEqual(counts["coverage"]["missing"], 1)
        self.assertEqual(counts["execution"]["PASS"], 1)
        self.assertEqual(counts["execution"]["NOT_RUN"], 1)

        source = self.directory / "test_empty_cart.py"
        source.write_text(
            "import unittest\nfrom checkout import shipping_fee\n\n"
            "class EmptyCartTest(unittest.TestCase):\n"
            "    def test_empty(self):\n"
            "        self.assertEqual(shipping_fee(0), 0)\n",
            encoding="utf-8",
        )
        checks = self.read("checks.json")
        checks[new_id] = dict(revision=1, test="test_empty_cart.EmptyCartTest.test_empty")
        self.write("checks.json", checks)
        native = invoke(self.directory, "-m", "unittest", "-v", checks[new_id]["test"])
        self.assertEqual(native.returncode, 1, native.stderr)
        self.assertIn("AssertionError: 5 != 0", native.stderr)
        self.review_inputs(new_id)
        failed = self.check("run", code=1)
        self.assertEqual(failed["coverage"], "complete")
        self.assertEqual(self.case(failed, new_id)["execution"], "FAIL")

        self.change_source("checkout.py", "subtotal >= 50", "subtotal == 0 or subtotal >= 50")
        targeted = self.check("run", "--case", new_id, code=0)
        self.assertEqual(targeted["status"], "partial")
        self.assertEqual(self.case(targeted, new_id)["execution"], "PASS")
        self.assertEqual(self.case(targeted, FREE)["execution"], "NOT_RUN")
        self.assertEqual(targeted["counts"]["required"]["execution"]["NOT_RUN"], 1)
        fixed = self.check("run", code=0)
        self.assertEqual((fixed["status"], fixed["coverage"], fixed["execution"]), ("pass", "complete", "PASS"))

    def test_changed_requirement_needs_new_mapping_and_assertions(self):
        scope = self.read("scope.json")
        scope[FREE].update(revision=2, expect="Shipping costs 5 below 60 and is free starting at 60.")
        self.write("scope.json", scope)
        old_suite = invoke(self.directory, "-m", "unittest", "-v", "test_checkout")
        self.assertEqual(old_suite.returncode, 0, old_suite.stderr)
        stale = self.case(self.check("audit", code=2), FREE)
        self.assertEqual((stale["coverage"], stale["revision"], stale["check_revision"]), ("stale", 2, 1))

        checks = self.read("checks.json")
        checks[FREE]["revision"] = 2
        self.write("checks.json", checks)
        self.assertEqual(self.case(self.check("audit", code=2), FREE)["coverage"], "drift")
        self.change_source("test_checkout.py", "shipping_fee(50)", "shipping_fee(60)")
        self.change_source("test_checkout.py", "shipping_fee(49)", "shipping_fee(59)")
        oracle = invoke(self.directory, "-m", "unittest", "-v", checks[FREE]["test"])
        self.assertEqual(oracle.returncode, 1, oracle.stderr)
        self.assertIn("AssertionError: 0 != 5", oracle.stderr)
        self.change_source("checkout.py", "subtotal >= 50", "subtotal >= 60")
        self.review_inputs(FREE)
        self.assertEqual(self.check("run", code=0)["status"], "pass")

    def test_command_drift_assertion_drift_and_zero_exit_skip(self):
        checks = self.read("checks.json")
        original = checks[FREE]["test"]
        checks[FREE]["test"] = "test_checkout.CheckoutTest.test_removed"
        self.write("checks.json", checks)
        row = self.case(self.check("run", code=2), FREE)
        self.assertEqual((row["coverage"], row["execution"]), ("drift", "NOT_RUN"))

        checks[FREE]["test"] = original
        self.write("checks.json", checks)
        self.change_source("test_checkout.py", "self.assertEqual(shipping_fee(50), 0)", "self.skipTest('offline')")
        self.assertEqual(self.case(self.check("audit", code=2), FREE)["coverage"], "drift")
        self.review_inputs(FREE)
        skipped = self.case(self.check("run", code=2), FREE)
        self.assertEqual((skipped["exit_code"], skipped["coverage"], skipped["execution"]), (0, "automated", "NOT_RUN"))

    def test_structured_result_ignores_output_and_rejects_empty_suite(self):
        self.change_source(
            "test_checkout.py",
            "def test_free_shipping_threshold(self):\n",
            'def test_free_shipping_threshold(self):\n'
            '        """Check both sides of the threshold."""\n'
            '        print("checking the receipt")\n',
        )
        self.review_inputs(FREE)
        noisy = self.check("run", code=0)
        self.assertEqual(self.case(noisy, FREE)["execution"], "PASS")

        (self.directory / "test_checkout.py").write_text(
            "import unittest\n\n"
            "class CheckoutTest:\n"
            "    @staticmethod\n"
            "    def test_free_shipping_threshold():\n"
            "        print('OK')\n"
            "        return unittest.TestSuite()\n",
            encoding="utf-8",
        )
        self.review_inputs(FREE)
        empty = self.case(self.check("run", code=2), FREE)
        self.assertEqual((empty["exit_code"], empty["execution"]), (0, "NOT_RUN"))

    def test_stale_bytecode_cannot_hide_a_regression(self):
        source = self.directory / "checkout.py"
        original = source.read_bytes()
        metadata = source.stat()
        cache = Path(py_compile.compile(
            str(source), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
        ))
        cached = cache.read_bytes()
        # A same-size edit within the cached timestamp can reuse the old fee calculation.
        broken = original.replace(b"subtotal >= 50", b"subtotal >  50")
        self.assertNotEqual(original, broken)
        self.assertEqual(len(original), len(broken))
        source.write_bytes(broken)
        os.utime(source, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        failed = self.case(self.check("run", code=1), FREE)
        self.assertEqual(failed["execution"], "FAIL")
        self.assertEqual(cache.read_bytes(), cached)

    def test_bug_regression_and_read_only_coverage(self):
        self.change_source("checkout.py", "subtotal >= 50", "subtotal > 50")
        failed = self.case(self.check("run", code=1), FREE)
        self.assertEqual((failed["coverage"], failed["execution"]), ("automated", "FAIL"))
        probe = subprocess.run(failed["command"], cwd=self.repo, capture_output=True, text=True, check=False)
        self.assertEqual(probe.returncode, 1, probe.stdout + probe.stderr)
        self.assertEqual(self.case(json.loads(probe.stdout), FREE)["execution"], "FAIL")
        self.change_source("checkout.py", "subtotal > 50", "subtotal >= 50")
        self.assertEqual(self.check("run", code=0)["status"], "pass")
        rerun = subprocess.run(failed["command"], cwd=self.repo, capture_output=True, text=True, check=False)
        self.assertEqual(rerun.returncode, 0, rerun.stdout + rerun.stderr)
        self.assertEqual(self.case(json.loads(rerun.stdout), FREE)["execution"], "PASS")

        case_file = self.directory / "test_checkout.py"
        case_file.write_text("from pathlib import Path\nPath('test-ran').touch()\n", encoding="utf-8")
        index = (self.repo / ".git" / "index").read_bytes()
        report = self.check("audit", code=2)
        self.assertFalse((self.directory / "test-ran").exists())
        self.assertEqual((self.repo / ".git" / "index").read_bytes(), index)
        self.assertEqual(self.case(report, FREE)["coverage"], "drift")

    def test_same_named_package_is_rejected_before_running_any_test(self):
        self.change_source("checkout.py", "subtotal >= 50", "subtotal > 50")
        before = self.check("run", code=1)
        self.assertEqual(before["status"], "fail")
        reviewed = self.case(before, FREE)
        package = self.directory / "test_checkout"
        package.mkdir()
        (package / "__init__.py").write_text(
            "from pathlib import Path\nimport unittest\n\n"
            "Path('shadow-imported').touch()\n\n"
            "class CheckoutTest(unittest.TestCase):\n"
            "    def test_free_shipping_threshold(self):\n"
            "        Path('shadow-test-ran').touch()\n",
            encoding="utf-8",
        )
        self.assertEqual(self.case(self.check("audit", code=2), FREE)["coverage"], "drift")
        result = self.case(self.check("run", code=2), FREE)
        self.assertEqual((result["coverage"], result["execution"]), ("drift", "NOT_RUN"))
        receipt = self.scratch / "shadow-receipt.json"
        worker = invoke(self.directory, "_unittest_case.py", reviewed["test"], reviewed["test_source_sha256"], str(receipt))
        self.assertEqual(worker.returncode, 2, worker.stderr)
        self.assertFalse(receipt.exists())
        self.assertFalse((self.directory / "shadow-imported").exists())
        self.assertFalse((self.directory / "shadow-test-ran").exists())

    def test_reexported_class_and_method_are_rejected_before_running(self):
        (self.directory / "elsewhere.py").write_text(
            "from pathlib import Path\nimport unittest\n\n"
            "def other_test(self):\n"
            "    Path('reexport-test-ran').touch()\n\n"
            "class CheckoutTest(unittest.TestCase):\n"
            "    test_free_shipping_threshold = other_test\n",
            encoding="utf-8",
        )
        for source in (
            "from elsewhere import CheckoutTest\n",
            "import unittest\nfrom elsewhere import other_test\n\n"
            "class CheckoutTest(unittest.TestCase):\n"
            "    test_free_shipping_threshold = other_test\n",
        ):
            with self.subTest(source=source):
                (self.directory / "test_checkout.py").write_text(source, encoding="utf-8")
                self.review_inputs(FREE)
                result = self.check("run", code=2)
                self.assertEqual(result["coverage"], "gaps")
                row = self.case(result, FREE)
                self.assertEqual((row["coverage"], row["execution"]), ("drift", "NOT_RUN"))
                self.assertFalse((self.directory / "reexport-test-ran").exists())

    def test_binary_assertion_data_does_not_ignore_crlf(self):
        fixture = self.directory / "fixture.bin"
        fixture.write_bytes(b"\x00one\r\ntwo")
        checks = self.read("checks.json")
        checks[FREE]["assertion_inputs"] = [fixture.name]
        self.write("checks.json", checks)
        self.review_inputs(FREE)
        self.assertEqual(self.check("audit", code=0)["coverage"], "complete")
        fixture.write_bytes(b"\x00one\ntwo")
        self.assertEqual(self.case(self.check("audit", code=2), FREE)["coverage"], "drift")

    def test_manual_required_unknown_and_retired_have_distinct_outcomes(self):
        scope = self.read("scope.json")
        scope[MANUAL]["status"] = "required"
        self.write("scope.json", scope)
        audit = self.check("audit", code=0)
        self.assertEqual((audit["status"], audit["execution"]), ("coverage_only", "NOT_RUN"))
        self.assertEqual(audit["counts"]["required"]["total"], 2)
        self.assertEqual(audit["counts"]["required"]["coverage"]["manual"], 1)
        self.assertEqual(audit["counts"]["required"]["execution"]["NOT_RUN"], 2)
        run = self.check("run", code=2)
        self.assertEqual(run["coverage"], "complete")
        self.assertEqual(self.case(run, MANUAL)["execution"], "MANUAL_PENDING")
        self.assertEqual(self.case(run, FREE)["execution"], "PASS")
        self.assertEqual(run["counts"]["required"]["execution"]["MANUAL_PENDING"], 1)
        self.assertEqual(run["counts"]["other"]["total"], 3)
        scope[FREE]["status"] = "retired"
        scope[MANUAL]["status"] = "optional"
        scope["CHECKOUT-CURRENT"] = dict(status="required", revision=1, method="automated")
        self.write("scope.json", scope)
        report = self.check("audit", code=2)
        self.assertEqual(self.case(report, "CHECKOUT-CURRENT")["coverage"], "unknown")
        del scope["CHECKOUT-CURRENT"]
        self.write("scope.json", scope)
        report = self.check("audit", code=0)
        self.assertEqual(self.case(report, FREE)["coverage"], "retired")
        self.assertIn(FREE, self.read("checks.json"))
        self.assertEqual(self.case(report, "CHECKOUT-OLD-RECEIPT")["coverage"], "unknown")
        self.assertEqual(self.case(report, "LEGACY-UNMAPPED")["coverage"], "outside_scope")
        self.assertEqual(self.check("run", code=0)["status"], "partial")

    def test_doctor_and_invalid_scope_do_not_claim_execution(self):
        doctor = self.check("doctor", code=0)
        self.assertEqual((doctor["status"], doctor["coverage"], doctor["execution"]), ("ready", "unknown", "NOT_RUN"))
        self.assertEqual(self.check("run", "--case", "UNKNOWN", code=1)["status"], "fail")
        (self.directory / "scope.json").write_text('{"S": {}, "S": {}}', encoding="utf-8")
        audit = self.check("audit", code=1)
        self.assertEqual((audit["status"], audit["coverage"]), ("fail", "unknown"))

    def test_plain_and_skill_entry_in_fresh_clones(self):
        docs = self.repo / "docs"
        self.directory.rename(docs)
        sample = docs / "README.md"
        (docs / "development.md").write_text(
            "## 项目自检\n\n" + sample.read_text(encoding="utf-8"), encoding="utf-8",
        )
        (self.repo / "README.md").write_text(
            "# Checkout\n\n[Self-check](docs/development.md#项目自检)\n", encoding="utf-8",
        )
        skill = self.repo / ".agents" / "skills" / "check-checkout" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        template = (REFERENCE / "templates" / "PROJECT-SELF-CHECK.md").read_text(encoding="utf-8")
        snippet = re.search(r"```markdown\n(.+?)```", template, re.DOTALL)
        self.assertIsNotNone(snippet)
        skill.write_text(snippet[1], encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "include both checked entry points")
        head = git(self.repo, "rev-parse", "HEAD").stdout.strip()

        for entry in ("README.md", ".agents/skills/check-checkout/SKILL.md"):
            with self.subTest(entry=entry):
                clone = self.scratch / f"clone-{Path(entry).stem}"
                autocrlf = "false" if entry == "README.md" else "true"
                git(self.scratch, "clone", "--no-local", "-c", f"core.autocrlf={autocrlf}", str(self.repo), str(clone))
                source = clone / entry
                pattern = r"\[Self-check\]\(([^)]+)\)" if source.name == "README.md" else r"\[guide\]: (\S+)"
                link = re.search(pattern, source.read_text(encoding="utf-8"))
                self.assertIsNotNone(link)
                path, anchor = link[1].split("#")
                guide = (source.parent / path).resolve()
                self.assertEqual(guide, clone / "docs" / "development.md")
                test_source = (guide.parent / "test_checkout.py").read_bytes()
                self.assertEqual(b"\r\n" in test_source, autocrlf == "true")
                commands = guide.read_text(encoding="utf-8").splitlines()
                self.assertIn(f"## {anchor}", commands)
                for mode, expected in (("audit", "coverage_only"), ("run", "pass")):
                    command = f"python3 -B self_check.py {mode}"
                    self.assertIn(command, commands)
                    result = invoke(guide.parent, *command.split()[2:])
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["version"]["head"], head)
                    self.assertEqual(report["status"], expected)
                self.assertEqual(git(clone, "status", "--porcelain").stdout, "")
                self.assertFalse((clone / ".sdlc-v1").exists())


class SelfCheckEntryTextTest(unittest.TestCase):
    def test_natural_requests_reach_shared_method_before_lifecycle_startup(self):
        router = (ROOT / "skills" / "sdlc" / "SKILL.md").read_text(encoding="utf-8")
        reference = (REFERENCE / "lifecycles" / "software-delivery.md").read_text(encoding="utf-8")
        frontmatter = router.split("---", 2)[1]
        for phrase in ("生成自检", "更新项目自检", "检查项目自检", "安装项目自检 skill"):
            self.assertIn(phrase, frontmatter)
        section = router.split("## 2. 入口", 1)[1]
        self.assertLess(section.index("#项目自检的独立请求"), section.index("1. 确认目标仓库"))
        self.assertIn("### 项目自检的独立请求", reference)
        self.assertIn("### 让自检随需求迭代", reference)
        self.assertIn("明确要求生成或安装项目自检 skill", reference)
        self.assertIn("即使用户未再次提及自检", reference)
        self.assertIn("项目已有自检技能时，再独立核对技能入口", reference)
        for skill in ("sdlc-spec", "sdlc-product-design"):
            entry = ROOT / "skills" / skill / "SKILL.md"
            self.assertIn("#让自检随需求迭代", entry.read_text(encoding="utf-8"))
        for path in (ROOT / "README.md", ROOT / "README.en.md", ROOT / "skills" / "sdlc-backlog" / "SKILL.md"):
            self.assertIn("#项目自检的独立请求", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
