"""Offline examples of Git isolation and integration; not an Agent scheduler test."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import lifecycle_state


class GitFixture(unittest.TestCase):
    """临时真实 Git 仓库、隔离工作树与清理设施。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        template = self.root / "empty-template"
        template.mkdir()
        self.git(self.repo, "init", "-q", f"--template={template}")
        self.git(self.repo, "config", "user.name", "Fixture")
        self.git(self.repo, "config", "user.email", "fixture@example.test")
        (self.repo / "interface.txt").write_text("v1\n")
        (self.repo / "consumer.txt").write_text("v1\n")
        self.commit(self.repo, "base")
        self.base = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def git_env(self):
        """隔离宿主 Git 环境变量，夹具不依赖外部 Git 配置。"""
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        return env

    def git(self, directory, *args, check=True):
        return subprocess.run(
            ["git", "-C", str(directory), *args],
            env=self.git_env(),
            text=True,
            capture_output=True,
            check=check,
        )

    def commit(self, directory, message):
        self.git(directory, "add", ".")
        self.git(directory, "commit", "-qm", message)

    def tree(self, name, commit=None):
        """从给定基线开出一个隔离工作树；默认使用当前基线提交。"""
        target = self.root / name
        base = commit or self.base
        self.git(self.repo, "worktree", "add", "-qb", name, str(target), base)
        self.assertEqual(self.git(target, "rev-parse", "HEAD").stdout.strip(), base)
        return target


class IsolationExamples(GitFixture):
    def test_independent_worktrees_and_outputs(self):
        (self.repo / "interface.txt").write_text("parent dirty\n")
        (self.repo / "untracked").write_text("preserve")
        trees = [self.tree(name) for name in ("a", "b", "c")]
        for index, tree in enumerate(trees):
            self.assertEqual((tree / "interface.txt").read_text(), "v1\n")
            (tree / "dependency").mkdir()
            (tree / "dependency" / "input").write_text(str(index))
            (tree / "output").mkdir()
            (tree / "output" / "artifact").write_text(
                (tree / "dependency" / "input").read_text()
            )
        self.assertEqual(
            [(t / "output" / "artifact").read_text() for t in trees], ["0", "1", "2"]
        )
        self.assertEqual((self.repo / "interface.txt").read_text(), "parent dirty\n")
        self.assertEqual((self.repo / "untracked").read_text(), "preserve")

    def test_conflict_recovery_and_semantic_failure(self):
        a, b, c = (self.tree(name) for name in ("a", "b", "c"))
        (a / "interface.txt").write_text("v2\n")
        (b / "interface.txt").write_text("alternate\n")
        (b / "b-owned.txt").write_text("independent B work\n")
        (c / "consumer.txt").write_text("v1\nnew feature\n")
        for tree in (a, b, c):
            self.commit(tree, tree.name)
        candidates = {
            tree.name: self.git(tree, "rev-parse", "HEAD").stdout.strip()
            for tree in (a, b, c)
        }
        self.git(self.repo, "merge", "--ff-only", "a")
        integrated = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        conflict = self.git(b, "merge", integrated, check=False)
        self.assertNotEqual(conflict.returncode, 0)
        self.assertTrue(self.git(b, "ls-files", "-u").stdout)
        merge_head = self.git(b, "rev-parse", "--git-path", "MERGE_HEAD").stdout.strip()
        self.assertTrue((b / merge_head).exists())
        self.git(b, "merge", "--abort")
        self.assertEqual((b / "b-owned.txt").read_text(), "independent B work\n")
        self.assertFalse(self.git(b, "ls-files", "-u").stdout)
        self.assertEqual(
            self.git(self.repo, "rev-parse", "HEAD").stdout.strip(), integrated
        )
        self.git(c, "merge", "--no-edit", integrated)
        self.assertNotEqual(
            (c / "interface.txt").read_text().strip(),
            (c / "consumer.txt").read_text().splitlines()[0],
        )
        (c / "consumer.txt").write_text("v2\nnew feature\n")
        self.commit(c, "adapt consumer")
        self.assertEqual(
            (c / "interface.txt").read_text().strip(),
            (c / "consumer.txt").read_text().splitlines()[0],
        )
        candidate_c = self.git(c, "rev-parse", "HEAD").stdout.strip()
        self.git(self.repo, "merge", "--ff-only", "c")
        self.assertEqual(
            (self.repo / "interface.txt").read_text().strip(),
            (self.repo / "consumer.txt").read_text().splitlines()[0],
        )
        # The branch is already an ancestor even if an external status update was lost.
        before_recovery = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        accepted = self.git(
            self.repo, "merge-base", "--is-ancestor", candidate_c, "HEAD", check=False
        )
        self.assertEqual(accepted.returncode, 0)
        # Missing registration is recovered without merging the accepted commit again.
        self.assertEqual(
            self.git(self.repo, "rev-parse", "HEAD").stdout.strip(), before_recovery
        )
        pending = self.git(
            self.repo,
            "merge-base",
            "--is-ancestor",
            candidates["b"],
            "HEAD",
            check=False,
        )
        self.assertEqual(pending.returncode, 1)
        self.assertEqual(
            self.git(b, "rev-parse", "HEAD").stdout.strip(), candidates["b"]
        )
        invalid = self.git(
            self.repo,
            "merge-base",
            "--is-ancestor",
            "not-a-commit",
            "HEAD",
            check=False,
        )
        self.assertGreater(invalid.returncode, 1)
        # Resolve B against the current baseline and rerun the semantic check.
        self.assertNotEqual(self.git(b, "merge", "c", check=False).returncode, 0)
        (b / "interface.txt").write_text("v2\n")
        self.git(b, "add", "interface.txt")
        self.git(b, "commit", "-qm", "resolve against c")
        self.assertEqual(
            (b / "interface.txt").read_text().strip(),
            (b / "consumer.txt").read_text().splitlines()[0],
        )
        self.git(self.repo, "merge", "--ff-only", "b")
        self.assertEqual(
            (self.repo / "b-owned.txt").read_text(), "independent B work\n"
        )
        self.assertEqual(
            (self.repo / "interface.txt").read_text().strip(),
            (self.repo / "consumer.txt").read_text().splitlines()[0],
        )

    def test_uncommitted_feature_uses_authoritative_projection(self):
        with mock.patch.dict(os.environ, self.git_env(), clear=True):
            lifecycle_state.initialize(self.repo)
            context = self.repo / ".sdlc-v1" / "context"
            context.mkdir(parents=True, exist_ok=True)
            product_ref = ".sdlc-v1/context/product.md"
            engineering_ref = ".sdlc-v1/context/engineering.md"
            (self.repo / product_ref).write_text("# Accepted product\n")
            lifecycle_state.capture_requirement(
                repo=self.repo,
                requirement_id="REQ-fixture",
                title="Fixture",
                product_context_ref=product_ref,
            )
            lifecycle_state.mark_requirement_ready(
                repo=self.repo, requirement_id="REQ-fixture"
            )
            self.commit(self.repo, "accepted requirement")
            self.base = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
            (self.repo / engineering_ref).write_text("# Current engineering plan\n")
            branch = self.git(self.repo, "branch", "--show-current").stdout.strip()
            lifecycle_state.start_feature(
                repo=self.repo,
                requirement_id="REQ-fixture",
                feature_id="FEAT-fixture",
                branch=branch,
                engineering_context_ref=engineering_ref,
            )
            for task in ("T01", "T02"):
                lifecycle_state.add_task(
                    repo=self.repo,
                    feature_id="FEAT-fixture",
                    task_id=task,
                    title=task,
                )
            formal_before = (self.repo / ".sdlc-v1/state.json").read_bytes()
            projection = lifecycle_state.feature_projection(
                repo=self.repo, feature_id="FEAT-fixture"
            )
            self.assertEqual(set(projection["feature"]["tasks"]), {"T01", "T02"})
            task_tree = self.tree("task-copy")
            with self.assertRaises(lifecycle_state.LifecycleStateError):
                lifecycle_state.feature_projection(
                    repo=task_tree, feature_id="FEAT-fixture"
                )
            self.assertFalse((task_tree / engineering_ref).exists())
            self.assertEqual(
                (self.repo / engineering_ref).read_text(),
                "# Current engineering plan\n",
            )
            self.assertEqual(projection["feature"]["branch"], branch)
            self.assertEqual(
                (self.repo / ".sdlc-v1/state.json").read_bytes(), formal_before
            )
            stale_state = json.loads((task_tree / ".sdlc-v1/state.json").read_text())
            self.assertNotIn("FEAT-fixture", stale_state["features"])
            self.assertFalse(self.git(task_tree, "status", "--porcelain").stdout)

    def test_rebuild_dependency_and_raw_digest(self):
        archive = self.repo / "dependency.bin"
        archive.write_bytes(b"fixture dependency")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        (self.repo / "lock.json").write_text(json.dumps({"sha256": digest}))
        self.commit(self.repo, "dependency")
        rebuild = self.root / "rebuild"
        self.git(self.repo, "worktree", "add", "--detach", "-q", str(rebuild), "HEAD")
        lock = json.loads((rebuild / "lock.json").read_text())
        rebuilt_digest = hashlib.sha256(
            (rebuild / "dependency.bin").read_bytes()
        ).hexdigest()
        self.assertEqual(rebuilt_digest, lock["sha256"])

        def build(source, cache, output):
            dependency = source / "dependency.bin"
            cached = cache / lock["sha256"]
            if dependency.is_file():
                data = dependency.read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), lock["sha256"])
                cached.write_bytes(data)
            else:
                data = cached.read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), lock["sha256"])
            output.mkdir()
            for name in ("host", "module", "package"):
                (output / name).write_bytes(data + name.encode())
            (output / "build_id").write_text("build-1")
            return {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in output.iterdir()
                if path.name != "build_id"
            }

        warm_cache = self.root / "warm-cache"
        warm_cache.mkdir()
        cold_cache = self.root / "cold-cache"
        cold_cache.mkdir()
        first = build(self.repo, warm_cache, self.root / "first-output")
        rebuilt = self.root / "second-output"
        second = build(rebuild, cold_cache, rebuilt)
        self.assertEqual(first, second)
        self.assertEqual(len(set(second.values())), 3)
        (rebuilt / "module").write_bytes(b"different module, same build")
        self.assertEqual((rebuilt / "build_id").read_text(), "build-1")
        mismatches = [
            name
            for name, expected in first.items()
            if hashlib.sha256((rebuilt / name).read_bytes()).hexdigest() != expected
        ]
        self.assertEqual(mismatches, ["module"])
        (rebuild / "dependency.bin").unlink()
        self.assertEqual(build(rebuild, warm_cache, self.root / "warm-output"), first)
        empty_cache = self.root / "empty-cache"
        empty_cache.mkdir()
        with self.assertRaises(FileNotFoundError):
            build(rebuild, empty_cache, self.root / "missing-output")


class TaskReadinessExamples(GitFixture):
    """SC-002 与 SC-003：任务交回后的就绪判断与依赖重判。

    用真实 Git 仓库、真实生命周期 API 与真实 CLI 走完一轮派工、集成和重判，
    断言可观察状态；不模拟调度器，也不按源码关键词断言。
    """

    FEATURE = "FEAT-readiness"
    REQUIREMENT = "REQ-readiness"
    CLI = Path(__file__).resolve().parent / "lifecycle_state.py"

    def setUp(self):
        super().setUp()
        isolation = mock.patch.dict(os.environ, self.git_env(), clear=True)
        isolation.start()
        self.addCleanup(isolation.stop)
        self._plan_tasks()

    # -- 夹具 -------------------------------------------------------------

    def _plan_tasks(self):
        """登记同一 Feature 内的三个任务：A 与 D 独立，B 只依赖 A。"""
        context = self.repo / ".sdlc-v1" / "context"
        context.mkdir(parents=True, exist_ok=True)
        product_ref = ".sdlc-v1/context/product.md"
        engineering_ref = ".sdlc-v1/context/engineering.md"
        (self.repo / product_ref).write_text("# Accepted product\n")
        lifecycle_state.initialize(self.repo)
        lifecycle_state.capture_requirement(
            repo=self.repo,
            requirement_id=self.REQUIREMENT,
            title="Readiness",
            product_context_ref=product_ref,
        )
        lifecycle_state.mark_requirement_ready(
            repo=self.repo, requirement_id=self.REQUIREMENT
        )
        self.commit(self.repo, "accepted requirement")
        (self.repo / engineering_ref).write_text("# Current engineering plan\n")
        branch = self.git(self.repo, "branch", "--show-current").stdout.strip()
        lifecycle_state.start_feature(
            repo=self.repo,
            requirement_id=self.REQUIREMENT,
            feature_id=self.FEATURE,
            branch=branch,
            engineering_context_ref=engineering_ref,
        )
        for task_id, title, depends_on in (
            ("T-A", "A independent", ()),
            ("T-D", "D independent", ()),
            ("T-B", "B depends on A", ("T-A",)),
        ):
            lifecycle_state.add_task(
                repo=self.repo,
                feature_id=self.FEATURE,
                task_id=task_id,
                title=title,
                depends_on=depends_on,
            )
        self.commit(self.repo, "planned tasks")
        self.base = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def _status(self, task_id, status):
        lifecycle_state.set_task_status(
            repo=self.repo, feature_id=self.FEATURE, task_id=task_id, status=status
        )

    def _task(self, task_id):
        projection = lifecycle_state.feature_projection(
            repo=self.repo, feature_id=self.FEATURE
        )
        return projection["feature"]["tasks"][task_id]

    def _revise_b(self, *args):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.CLI),
                "revise-task-dependencies",
                "--feature-id",
                self.FEATURE,
                "--task-id",
                "T-B",
                "--depends-on",
                "T-A,T-D",
                *args,
            ],
            cwd=str(self.repo),
            env=self.git_env(),
            capture_output=True,
            text=True,
            check=False,
        )

    def _error_details(self, stderr):
        """从 CLI 的 stderr 读回结构化拒绝原因。"""
        for line in stderr.splitlines():
            if line.startswith("error-details: "):
                return json.loads(line[len("error-details: ") :])
        raise AssertionError(f"CLI 未给出结构化拒绝原因：{stderr}")

    # -- SC-002：就绪判断与并行资格 ---------------------------------------

    def test_ready_task_starts_from_integrated_baseline_while_other_is_in_flight(self):
        """A 交回自测不放行 B；A 登记完成后 B 从含 A 的新基线启动，D 不受影响。"""
        for task_id in ("T-A", "T-D"):
            self._status(task_id, "in_progress")
        a = self.tree("task-a")
        d = self.tree("task-d")
        self.assertEqual(self.git(a, "rev-parse", "HEAD").stdout.strip(), self.base)
        self.assertEqual(self.git(d, "rev-parse", "HEAD").stdout.strip(), self.base)

        # A 交付实现并跑完自测；D 仍有未交付改动留在自己的写者工作树里。
        (a / "interface.txt").write_text("v2\n")
        self.commit(a, "A implementation")
        self.assertEqual((a / "interface.txt").read_text(), "v2\n")
        (d / "d-pending.txt").write_text("D undelivered work\n")
        d_pending = (d / "d-pending.txt").read_text()
        d_status_before = self.git(d, "status", "--porcelain").stdout
        self.assertIn("d-pending.txt", d_status_before)

        # A 只是交回自测：尚未合入、未登记完成，B 不能启动。
        with self.assertRaises(lifecycle_state.LifecycleStateError) as caught:
            self._status("T-B", "in_progress")
        self.assertEqual(
            str(caught.exception), f"task-dependencies-not-done:{self.FEATURE}/T-A"
        )
        self.assertEqual(caught.exception.details["unmet_dependencies"], ["T-A"])
        self.assertEqual(self._task("T-B")["status"], "todo")
        self.assertEqual(
            self.git(self.repo, "rev-parse", "HEAD").stdout.strip(), self.base
        )

        # 主 Agent 集成 A、复测后登记完成。
        self.git(self.repo, "merge", "--ff-only", "task-a")
        integrated = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(integrated, self.base)
        self.assertEqual((self.repo / "interface.txt").read_text(), "v2\n")
        self._status("T-A", "done")
        self.assertEqual(self._task("T-A")["status"], "done")

        # B 从含 A 的新集成提交开出隔离工作树，此时 D 仍在途。
        b = self.tree("task-b", commit=integrated)
        self.assertEqual(self.git(b, "rev-parse", "HEAD").stdout.strip(), integrated)
        self.assertEqual((b / "interface.txt").read_text(), "v2\n")
        self._status("T-B", "in_progress")
        self.assertEqual(self._task("T-B")["status"], "in_progress")
        self.assertEqual(self._task("T-D")["status"], "in_progress")

        # D 的原写者工作树和未交付改动未被触碰。
        self.assertEqual(self.git(d, "status", "--porcelain").stdout, d_status_before)
        self.assertEqual((d / "d-pending.txt").read_text(), d_pending)
        self.assertEqual(self.git(d, "rev-parse", "HEAD").stdout.strip(), self.base)

    # -- SC-003：发现新依赖后的交回、预览与重判 ----------------------------

    def test_new_prerequisite_blocks_task_until_it_is_delivered(self):
        """B 在途改边被拒；交回后按预览条件改依赖；D 未完成拦下 B，交付后放行。"""
        self._status("T-A", "in_progress")
        self._status("T-D", "in_progress")
        a = self.tree("task-a")
        d = self.tree("task-d")
        (a / "interface.txt").write_text("v2\n")
        self.commit(a, "A implementation")
        self.assertEqual((a / "interface.txt").read_text(), "v2\n")
        self.git(self.repo, "merge", "--ff-only", "task-a")
        integrated = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual((self.repo / "interface.txt").read_text(), "v2\n")
        self._status("T-A", "done")

        # B 在既有基线上开工，D 仍在旧基线上并行推进。
        b = self.tree("task-b", commit=integrated)
        self._status("T-B", "in_progress")
        (b / "b-inflight.txt").write_text("B work in progress\n")

        # B 在途中发现新前置 D：在途改边被拒绝。
        rejected = self._revise_b(
            "--dry-run",
        )
        self.assertEqual(rejected.returncode, 2)
        details = self._error_details(rejected.stderr)
        self.assertEqual(details["operation"], "revise-task-dependencies")
        self.assertEqual(details["current_status"], "in_progress")
        self.assertFalse(details["state_changed"])
        self.assertIn("task-dependency-revision-requires-handover", rejected.stderr)
        self.assertEqual(self._task("T-B")["depends_on"], ["T-A"])

        # 交还写权后可以预览，条件不匹配时不写入。
        self._status("T-B", "todo")
        self.assertEqual(self._task("T-B")["status"], "todo")
        self.assertEqual((b / "b-inflight.txt").read_text(), "B work in progress\n")

        preview = self._revise_b(
            "--dry-run",
        )
        self.assertEqual(preview.returncode, 0, preview.stderr)
        previewed = json.loads(preview.stdout)
        self.assertTrue(previewed["dry_run"])
        self.assertFalse(previewed["state_changed"])
        self.assertEqual(previewed["impact"]["current_depends_on"], ["T-A"])
        self.assertEqual(
            sorted(previewed["impact"]["proposed_depends_on"]), ["T-A", "T-D"]
        )
        self.assertFalse(previewed["impact"]["equivalent"])
        self.assertEqual(previewed["impact"]["in_flight"], [])

        stale = self._revise_b(
            "--expect",
            "0" * 64,
            "--reason",
            "wrong preview condition",
        )
        self.assertEqual(stale.returncode, 2)
        self.assertEqual(self._task("T-B")["depends_on"], ["T-A"])

        applied = self._revise_b(
            "--expect",
            previewed["preview_id"],
            "--reason",
            "B 需要 D 的产物",
        )
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue(json.loads(applied.stdout)["state_changed"])
        self.assertEqual(sorted(self._task("T-B")["depends_on"]), ["T-A", "T-D"])

        # D 未完成时拦下 B。
        with self.assertRaises(lifecycle_state.LifecycleStateError) as caught:
            self._status("T-B", "in_progress")
        self.assertEqual(caught.exception.details["unmet_dependencies"], ["T-D"])
        self.assertEqual(self._task("T-B")["status"], "todo")

        # D 的写者先同步已接受的 A，在待合分支核对接口与产物。
        (d / "d-product.txt").write_text("D artifact\n")
        self.commit(d, "D implementation")
        self.assertEqual((d / "interface.txt").read_text(), "v1\n")
        self.git(d, "merge", "--no-edit", integrated)
        self.git(d, "merge-base", "--is-ancestor", integrated, "HEAD")
        self.assertEqual((d / "interface.txt").read_text(), "v2\n")
        self.assertEqual((d / "d-product.txt").read_text(), "D artifact\n")

        # 只集成已验证的 D，再由 B 同步，保留原现场。
        self.git(self.repo, "merge", "--ff-only", "task-d")
        new_baseline = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual((self.repo / "interface.txt").read_text(), "v2\n")
        self.assertEqual((self.repo / "d-product.txt").read_text(), "D artifact\n")
        self._status("T-D", "done")
        self.git(b, "merge", "--ff-only", new_baseline)
        self.assertEqual((b / "d-product.txt").read_text(), "D artifact\n")
        self.assertEqual((b / "interface.txt").read_text(), "v2\n")
        self.assertEqual((b / "b-inflight.txt").read_text(), "B work in progress\n")
        self._status("T-B", "in_progress")
        self.assertEqual(self._task("T-B")["status"], "in_progress")


if __name__ == "__main__":
    unittest.main()
