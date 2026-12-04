#!/usr/bin/env python3
"""Behavioral tests for the bundled Unslop method snapshot helper."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent.parent
HELPER_PATH = ROOT / "skills" / "sdlc-prototype" / "scripts" / "unslop_snapshot.py"
HELPER_SPEC = importlib.util.spec_from_file_location("unslop_snapshot", HELPER_PATH)
assert HELPER_SPEC is not None and HELPER_SPEC.loader is not None
snapshot_helper = importlib.util.module_from_spec(HELPER_SPEC)
sys.modules[HELPER_SPEC.name] = snapshot_helper
HELPER_SPEC.loader.exec_module(snapshot_helper)


def git_blob_sha(content: str) -> str:
    encoded = content.encode("utf-8")
    return hashlib.sha1(f"blob {len(encoded)}\0".encode("ascii") + encoded).hexdigest()


def remote_files(suffix: str = "") -> dict[str, str]:
    """Build an upstream file set covering the whole approved import scope."""
    files = {
        snapshot_helper.LICENSE_PATH: "Attribution 4.0 International\n" + suffix,
        snapshot_helper.METHOD_PATH: "# Unslop\n\nMethod text.\n" + suffix,
    }
    for path in snapshot_helper.INCLUDED_PATHS:
        if path in files:
            continue
        files[path] = f"# {Path(path).stem}\n\nReference text.\n" + suffix
    return files


class FakeGitHub:
    """A local GitHub git-data endpoint with request accounting."""

    def __init__(self) -> None:
        self.revisions: dict[str, dict[str, str]] = {}
        self.head: str | None = None
        self.blobs: dict[str, str] = {}
        self.requests: list[str] = []
        self.fail_blob_hashes: set[str] = set()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def api_base_url(self) -> str:
        host, port = self.server.server_address
        return f"http://{host}:{port}"

    def close(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def add_revision(self, revision: str, files: dict[str, str]) -> None:
        self.revisions[revision] = files
        self.head = revision
        for content in files.values():
            self.blobs[git_blob_sha(content)] = content

    def _handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                del format, args

            def send_json(self, status: int, value: object) -> None:
                body = json.dumps(value).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
                parsed = urlparse(self.path)
                path = parsed.path
                fake.requests.append(path)
                prefix = f"/repos/{snapshot_helper.UPSTREAM_REPOSITORY}/"
                if not path.startswith(prefix) or fake.head is None:
                    self.send_json(404, {"message": "not found"})
                    return
                suffix = path[len(prefix) :]
                if suffix == "commits/main":
                    self.send_json(200, {"sha": fake.head})
                    return
                if suffix.startswith("git/trees/"):
                    revision = suffix.removeprefix("git/trees/")
                    files = fake.revisions.get(revision)
                    if files is None:
                        self.send_json(404, {"message": "unknown revision"})
                        return
                    tree = [
                        {
                            "path": file_path,
                            "type": "blob",
                            "sha": git_blob_sha(content),
                            "size": len(content.encode("utf-8")),
                        }
                        for file_path, content in sorted(files.items())
                    ]
                    self.send_json(200, {"truncated": False, "tree": tree})
                    return
                if suffix.startswith("git/blobs/"):
                    blob_hash = suffix.removeprefix("git/blobs/")
                    if blob_hash in fake.fail_blob_hashes:
                        self.send_json(500, {"message": "simulated network interruption"})
                        return
                    content = fake.blobs.get(blob_hash)
                    if content is None:
                        self.send_json(404, {"message": "unknown blob"})
                        return
                    wrapped = base64.encodebytes(content.encode("utf-8")).decode("ascii")
                    self.send_json(200, {"encoding": "base64", "content": wrapped})
                    return
                self.send_json(404, {"message": "unknown endpoint"})

        return Handler


class SnapshotFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = Path(tempfile.mkdtemp(prefix="unslop-snapshot-test."))
        self.addCleanup(shutil.rmtree, self.temporary_directory, ignore_errors=True)
        self.remote = FakeGitHub()
        self.addCleanup(self.remote.close)
        self.remote.add_revision("1" * 40, remote_files())
        self.cache_dir = self.temporary_directory / "prototype-cache" / "unslop"

    def refresh(self, **kwargs: object) -> dict[str, object]:
        return snapshot_helper.refresh_snapshot(
            target_path=snapshot_helper.cache_snapshot_path(self.cache_dir),
            base_snapshot_path=snapshot_helper.BUNDLED_SNAPSHOT_PATH,
            api_base_url=self.remote.api_base_url,
            timeout=2.0,
            cache_dir=self.cache_dir,
            **kwargs,
        )

    def cache_bytes(self) -> bytes:
        return snapshot_helper.cache_snapshot_path(self.cache_dir).read_bytes()

    def run_cli(self, *arguments: str) -> dict[str, object]:
        completed = subprocess.run(
            [sys.executable, str(HELPER_PATH), *arguments],
            check=True,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        return json.loads(completed.stdout)


class BundledSnapshotTests(unittest.TestCase):
    def test_bundled_snapshot_pins_the_approved_revision_with_validated_blobs(self) -> None:
        snapshot = snapshot_helper.read_snapshot(snapshot_helper.BUNDLED_SNAPSHOT_PATH)
        self.assertEqual("heydamir/unslop", snapshot["upstream"]["repository"])
        self.assertEqual(
            "620163eedb3529d9cd23a3994ed8d287d06f760d",
            snapshot["upstream"]["revision"],
        )
        self.assertEqual(set(snapshot_helper.INCLUDED_PATHS), set(snapshot["files"]))
        self.assertIn(snapshot_helper.LICENSE_PATH, snapshot["files"])
        self.assertIn(snapshot_helper.METHOD_PATH, snapshot["files"])
        for path, record in snapshot["files"].items():
            self.assertEqual(git_blob_sha(record["content"]), record["sha"], path)

    def test_bundled_snapshot_excludes_scripts_media_and_install_instructions(self) -> None:
        snapshot = snapshot_helper.read_snapshot(snapshot_helper.BUNDLED_SNAPSHOT_PATH)
        paths = set(snapshot["files"])
        for excluded in (
            "skills/unslop/scripts/snapshot.mjs",
            "skills/unslop/references/refs/unslop-hero-after.webp",
            "README.md",
            "skills/unslop/agents/openai.yaml",
        ):
            self.assertNotIn(excluded, paths)
        for prefix in ("skills/unslop/scripts/", "skills/unslop/references/refs/"):
            self.assertFalse([path for path in paths if path.startswith(prefix)])

    def test_attribution_records_author_source_and_license(self) -> None:
        attribution = snapshot_helper.ATTRIBUTION
        self.assertEqual("Damir Sokolovsky", attribution["author"])
        self.assertEqual("CC BY 4.0", attribution["license"])
        self.assertEqual("https://github.com/heydamir/unslop", attribution["source_url"])

    def test_import_scope_is_a_local_decision_not_an_upstream_one(self) -> None:
        snapshot = snapshot_helper.read_snapshot(snapshot_helper.BUNDLED_SNAPSHOT_PATH)
        self.assertEqual(set(snapshot_helper.INCLUDED_PATHS), set(snapshot["files"]))
        self.assertNotIn("skills/unslop/references/refs/", snapshot_helper.INCLUDED_PATHS)


class SnapshotCliTests(SnapshotFixture):
    def test_cli_exposes_status_check_update_list_and_show(self) -> None:
        help_result = subprocess.run(
            [sys.executable, str(HELPER_PATH), "--help"],
            check=True,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertIn("{status,check,update,list,show,bundle}", help_result.stdout)

        status = self.run_cli("status")
        self.assertEqual(
            "620163eedb3529d9cd23a3994ed8d287d06f760d",
            status["revision"],
        )
        self.assertTrue(status["check_due"])

        listed = self.run_cli("list")
        self.assertEqual(len(snapshot_helper.INCLUDED_PATHS), len(listed["documents"]))
        self.assertIn("skills/unslop/references/", str(listed["excluded_upstream_paths"]))

        shown = self.run_cli("show", "--document", "signs.md")
        self.assertEqual("skills/unslop/references/signs.md", shown["path"])
        self.assertIn("# Signs of slop", shown["document"])
        self.assertEqual("Damir Sokolovsky", shown["attribution"]["author"])

    def test_update_requires_an_explicit_cache_directory(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(HELPER_PATH), "update"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(0, completed.returncode)
        self.assertIn("--cache-dir", completed.stderr)

    def test_check_reports_upstream_commit_and_method_content_changes_separately(self) -> None:
        self.refresh()
        checked = self.run_cli(
            "check",
            "--cache-dir",
            str(self.cache_dir),
            "--api-base-url",
            self.remote.api_base_url,
        )
        self.assertFalse(checked["upstream_commit_changed"])
        self.assertFalse(checked["method_content_changed"])
        self.assertFalse(checked["mutated"])

        # A commit that only touches files outside the import scope.
        unrelated = remote_files()
        unrelated["examples/dashboard.html"] = "<html></html>\n"
        self.remote.add_revision("2" * 40, unrelated)
        committed_only = self.run_cli(
            "check",
            "--cache-dir",
            str(self.cache_dir),
            "--api-base-url",
            self.remote.api_base_url,
        )
        self.assertTrue(committed_only["upstream_commit_changed"])
        self.assertFalse(committed_only["method_content_changed"])
        self.assertEqual([], committed_only["changed_documents"])

        # A commit that changes one imported document.
        changed = remote_files(" v2")
        self.remote.add_revision("3" * 40, changed)
        content_changed = self.run_cli(
            "check",
            "--cache-dir",
            str(self.cache_dir),
            "--api-base-url",
            self.remote.api_base_url,
        )
        self.assertTrue(content_changed["upstream_commit_changed"])
        self.assertTrue(content_changed["method_content_changed"])
        self.assertEqual(
            sorted(snapshot_helper.INCLUDED_PATHS),
            sorted(content_changed["changed_documents"]),
        )

    def test_check_does_not_write_to_the_cache(self) -> None:
        self.refresh()
        before = self.cache_bytes()
        self.run_cli(
            "check",
            "--cache-dir",
            str(self.cache_dir),
            "--api-base-url",
            self.remote.api_base_url,
        )
        self.assertEqual(before, self.cache_bytes())


class SnapshotRobustnessTests(SnapshotFixture):
    """Regressions for failures found by an independent review."""

    def test_invalid_utf8_refresh_status_is_treated_as_stale_instead_of_crashing(self) -> None:
        self.refresh()
        status_path = snapshot_helper.cache_status_path(self.cache_dir)
        status_path.write_bytes(b'{"checked_at": "\xff\xfe invalid"}')

        status = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertTrue(status["check_due"])
        self.assertIsNone(status["cache_status"])
        self.assertTrue(any("status" in warning.lower() for warning in status["warnings"]))

    def test_lone_escaped_surrogate_in_the_cached_snapshot_falls_back_to_the_bundled_one(self) -> None:
        self.refresh()
        cache_path = snapshot_helper.cache_snapshot_path(self.cache_dir)
        cache_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "upstream": {
                        "repository": "heydamir/unslop",
                        "ref": "main",
                        "revision": "a" * 40,
                        "fetched_at": "2026-01-01T00:00:00+00:00",
                    },
                    "files": {},
                    "snapshot_sha256": "",
                },
                ensure_ascii=True,
            ).replace('"snapshot_sha256": ""', '"snapshot_sha256": "\\ud800"'),
            encoding="utf-8",
        )
        invalid_bytes = self.cache_bytes()

        status = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertEqual(str(snapshot_helper.BUNDLED_SNAPSHOT_PATH), status["snapshot_path"])
        self.assertTrue(any("invalid" in warning.lower() for warning in status["warnings"]))
        self.assertEqual(invalid_bytes, self.cache_bytes())

    def test_a_large_supported_document_downloads_through_the_base64_envelope(self) -> None:
        """A file inside the decoded size limit must survive the base64 JSON envelope."""
        large_document = "x" * (112 * 1024)
        files = remote_files()
        files[snapshot_helper.METHOD_PATH] = large_document
        self.remote.add_revision("1" * 40, files)

        summary = self.refresh()

        self.assertTrue(summary["changed"])
        snapshot = snapshot_helper.read_snapshot(
            snapshot_helper.cache_snapshot_path(self.cache_dir)
        )
        self.assertEqual(
            large_document,
            snapshot["files"][snapshot_helper.METHOD_PATH]["content"],
        )

    def test_a_read_only_command_leaves_no_bytecode_in_the_installed_package(self) -> None:
        """A read-only helper must not write into the directory it is installed in."""
        installed = self.temporary_directory / "installed-plugin"
        shutil.copytree(
            Path(__file__).resolve().parent.parent / "skills",
            installed / "skills",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        helper = installed / "skills" / "sdlc-prototype" / "scripts" / "unslop_snapshot.py"

        completed = subprocess.run(
            [sys.executable, str(helper), "status"],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("620163eedb3529d9cd23a3994ed8d287d06f760d", completed.stdout)
        self.assertEqual(
            [],
            sorted(str(path.relative_to(installed)) for path in installed.rglob("__pycache__")),
        )

    def test_an_unchanged_refresh_still_refuses_a_concurrently_edited_target(self) -> None:
        """The concurrency check must run even when the upstream content did not change."""
        self.refresh()
        previous = self.cache_bytes()
        target_path = snapshot_helper.cache_snapshot_path(self.cache_dir)
        edited = self.temporary_directory / "concurrent-edit.json"
        edited.write_bytes(previous + b"\n")

        with self.assertRaises(snapshot_helper.UnslopError):
            self.refresh(before_replace=lambda: target_path.write_bytes(edited.read_bytes()))
        self.assertEqual(edited.read_bytes(), self.cache_bytes())

    def test_the_lock_stays_inside_the_named_cache_when_the_snapshot_is_a_symlink(self) -> None:
        """A symlinked cache snapshot must not move the lock outside the named cache."""
        outside = self.temporary_directory / "outside"
        outside.mkdir()
        outside_snapshot = outside / "unslop-snapshot.json"
        outside_snapshot.write_text("{}\n", encoding="utf-8")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        linked = snapshot_helper.cache_snapshot_path(self.cache_dir)
        linked.symlink_to(outside_snapshot)

        lock_path = snapshot_helper.catalog_lock_path(linked)
        self.assertEqual(self.cache_dir.resolve(), lock_path.parent.resolve())
        self.assertNotEqual(outside.resolve(), lock_path.parent.resolve())
        with self.assertRaisesRegex(snapshot_helper.UnslopError, "symlinked target"):
            self.refresh()
        self.assertTrue(linked.is_symlink())

    def test_an_upstream_deletion_is_reported_as_a_method_content_change(self) -> None:
        self.refresh()
        without_method = remote_files()
        del without_method[snapshot_helper.METHOD_PATH]
        self.remote.add_revision("2" * 40, without_method)

        checked = self.run_cli(
            "check",
            "--cache-dir",
            str(self.cache_dir),
            "--api-base-url",
            self.remote.api_base_url,
        )
        self.assertTrue(checked["upstream_commit_changed"])
        self.assertTrue(checked["method_content_changed"])
        self.assertEqual(
            [snapshot_helper.METHOD_PATH],
            checked["missing_upstream_documents"],
        )


class SnapshotSyncTests(SnapshotFixture):
    def test_update_replaces_the_cache_atomically_and_records_the_check_time(self) -> None:
        first_checked_at = "2030-01-01T00:00:00+00:00"
        second_checked_at = "2030-01-02T00:00:00+00:00"
        with mock.patch.object(snapshot_helper, "utc_now", return_value=first_checked_at):
            summary = self.refresh()
        self.assertTrue(summary["changed"])
        snapshot = snapshot_helper.read_snapshot(snapshot_helper.cache_snapshot_path(self.cache_dir))
        self.assertEqual("1" * 40, snapshot["upstream"]["revision"])

        stable_bytes = self.cache_bytes()
        with mock.patch.object(snapshot_helper, "utc_now", return_value=second_checked_at):
            unchanged = self.refresh()
        self.assertFalse(unchanged["changed"])
        self.assertEqual(stable_bytes, self.cache_bytes())
        freshness = snapshot_helper.read_cache_status(self.cache_dir)
        self.assertEqual(second_checked_at, freshness["checked_at"])
        self.assertEqual(snapshot["upstream"]["revision"], freshness["revision"])
        self.assertEqual(snapshot["snapshot_sha256"], freshness["snapshot_sha256"])

    def test_status_reports_a_due_check_until_a_successful_check_is_recorded(self) -> None:
        status = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertTrue(status["check_due"])
        self.assertIsNone(status["cache_status"])

        self.refresh()
        checked = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertFalse(checked["check_due"])
        self.assertIsNotNone(checked["cache_status"])

    def test_status_treats_a_stale_check_time_as_due(self) -> None:
        self.refresh()
        stale_time = "2020-01-01T00:00:00+00:00"
        with mock.patch.object(snapshot_helper, "utc_now", return_value=stale_time):
            self.refresh()
        freshness = snapshot_helper.read_cache_status(self.cache_dir)
        self.assertEqual(stale_time, freshness["checked_at"])
        status = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertTrue(status["check_due"])

    def test_freshness_uses_a_single_injectable_clock(self) -> None:
        self.refresh()
        checked_at = "2030-01-01T00:00:00+00:00"
        with mock.patch.object(snapshot_helper, "utc_now", return_value=checked_at):
            self.refresh()
            snapshot = snapshot_helper.read_snapshot(
                snapshot_helper.cache_snapshot_path(self.cache_dir)
            )
            fresh = snapshot_helper.snapshot_status(snapshot, self.cache_dir)
        self.assertFalse(fresh["check_due"])
        with mock.patch.object(snapshot_helper, "utc_now", return_value="2030-01-03T00:00:00+00:00"):
            stale = snapshot_helper.snapshot_status(snapshot, self.cache_dir)
        self.assertTrue(stale["check_due"])

    def test_unchanged_upstream_still_records_a_successful_check(self) -> None:
        self.refresh()
        self.remote.requests.clear()
        summary = self.refresh()
        self.assertFalse(summary["changed"])
        self.assertEqual([], summary["fetched_paths"])
        self.assertIsNotNone(snapshot_helper.read_cache_status(self.cache_dir))

    def test_update_fetches_only_changed_documents(self) -> None:
        self.refresh()
        changed = remote_files()
        changed["skills/unslop/references/signs.md"] = "# Signs of slop\n\nRevised.\n"
        self.remote.add_revision("4" * 40, changed)
        self.remote.requests.clear()

        summary = self.refresh()

        self.assertTrue(summary["changed"])
        self.assertEqual(["skills/unslop/references/signs.md"], summary["changed_documents"])
        self.assertEqual(
            ["skills/unslop/references/signs.md"],
            summary["fetched_paths"],
        )

    def test_network_failure_and_missing_document_keep_the_previous_snapshot(self) -> None:
        self.refresh()
        previous = self.cache_bytes()

        changed = remote_files(" v2")
        self.remote.add_revision("5" * 40, changed)
        failed_hash = git_blob_sha(changed["skills/unslop/SKILL.md"])
        self.remote.fail_blob_hashes.add(failed_hash)
        with self.assertRaises(snapshot_helper.UnslopError):
            self.refresh()
        self.assertEqual(previous, self.cache_bytes())
        self.remote.fail_blob_hashes.clear()

        without_method = remote_files(" v3")
        del without_method["skills/unslop/SKILL.md"]
        self.remote.add_revision("6" * 40, without_method)
        with self.assertRaises(snapshot_helper.UnslopError):
            self.refresh()
        self.assertEqual(previous, self.cache_bytes())

    def test_invalid_cache_falls_back_to_the_bundled_snapshot_without_overwriting(self) -> None:
        self.refresh()
        cache_path = snapshot_helper.cache_snapshot_path(self.cache_dir)
        cache_path.write_text("{}\n", encoding="utf-8")
        invalid_bytes = self.cache_bytes()

        status = self.run_cli("status", "--cache-dir", str(self.cache_dir))
        self.assertEqual(
            str(snapshot_helper.BUNDLED_SNAPSHOT_PATH),
            status["snapshot_path"],
        )
        self.assertTrue(status["check_due"])
        self.assertTrue(any("invalid" in warning.lower() for warning in status["warnings"]))

        shown = self.run_cli("show", "--cache-dir", str(self.cache_dir), "--document", "signs.md")
        self.assertTrue(shown["warnings"])
        self.assertEqual(invalid_bytes, self.cache_bytes())

        with self.assertRaises(snapshot_helper.UnslopError):
            self.refresh()
        self.assertEqual(invalid_bytes, self.cache_bytes())

    def test_foreign_lock_and_concurrent_edit_preserve_the_previous_snapshot(self) -> None:
        self.refresh()
        previous = self.cache_bytes()
        target_path = snapshot_helper.cache_snapshot_path(self.cache_dir)
        lock_path = snapshot_helper.catalog_lock_path(target_path)
        lock_path.write_text("foreign lock\n", encoding="utf-8")
        with self.assertRaises(snapshot_helper.UnslopError):
            self.refresh()
        self.assertEqual(previous, self.cache_bytes())
        lock_path.unlink()

        self.remote.add_revision("7" * 40, remote_files(" v2"))
        with self.assertRaises(OSError):
            self.refresh(before_replace=lambda: (_ for _ in ()).throw(OSError("interrupted")))
        self.assertEqual(previous, self.cache_bytes())

    def test_bundle_builds_a_validated_snapshot_from_a_pinned_input(self) -> None:
        files = remote_files()
        pinned = {
            "repository": snapshot_helper.UPSTREAM_REPOSITORY,
            "ref": "main",
            "commit": "8" * 40,
            "fetched_at": "2030-01-01T00:00:00+00:00",
            "files": {
                path: {"sha": git_blob_sha(content), "content": content}
                for path, content in files.items()
            },
        }
        input_path = self.temporary_directory / "pinned.json"
        input_path.write_text(json.dumps(pinned, ensure_ascii=False), encoding="utf-8")
        output_path = self.temporary_directory / "snapshot.json"

        completed = subprocess.run(
            [
                sys.executable,
                str(HELPER_PATH),
                "bundle",
                "--input",
                str(input_path),
                "--output",
                str(output_path),
            ],
            check=True,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        result = json.loads(completed.stdout)
        self.assertEqual("8" * 40, result["revision"])
        snapshot = snapshot_helper.read_snapshot(output_path)
        self.assertEqual(set(snapshot_helper.INCLUDED_PATHS), set(snapshot["files"]))

    def test_bundle_rejects_an_input_outside_the_approved_source(self) -> None:
        pinned = {
            "repository": "someone/else",
            "ref": "main",
            "commit": "9" * 40,
            "fetched_at": "2030-01-01T00:00:00+00:00",
            "files": {},
        }
        input_path = self.temporary_directory / "pinned.json"
        input_path.write_text(json.dumps(pinned), encoding="utf-8")
        output_path = self.temporary_directory / "snapshot.json"

        completed = subprocess.run(
            [
                sys.executable,
                str(HELPER_PATH),
                "bundle",
                "--input",
                str(input_path),
                "--output",
                str(output_path),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(0, completed.returncode)
        self.assertFalse(output_path.exists())

    def test_show_rejects_a_document_outside_the_import_scope(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(HELPER_PATH), "show", "--document", "snapshot.mjs"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(0, completed.returncode)
        self.assertIn("import scope", completed.stderr)


if __name__ == "__main__":
    unittest.main()
