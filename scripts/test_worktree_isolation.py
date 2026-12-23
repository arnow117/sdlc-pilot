"""Offline examples of Git isolation and integration; not an Agent scheduler test."""

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import lifecycle_state


class IsolationExamples(unittest.TestCase):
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

    def git(self, directory, *args, check=True):
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.run(
            ["git", "-C", str(directory), *args],
            env=env,
            text=True,
            capture_output=True,
            check=check,
        )

    def commit(self, directory, message):
        self.git(directory, "add", ".")
        self.git(directory, "commit", "-qm", message)

    def tree(self, name):
        target = self.root / name
        self.git(self.repo, "worktree", "add", "-qb", name, str(target), self.base)
        self.assertEqual(
            self.git(target, "rev-parse", "HEAD").stdout.strip(), self.base
        )
        return target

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
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        with mock.patch.dict(os.environ, env, clear=True):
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


if __name__ == "__main__":
    unittest.main()
