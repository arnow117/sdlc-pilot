#!/usr/bin/env python3
"""Recall and safely refresh the pinned Unslop method snapshot.

The snapshot holds imported upstream text, not instructions.  This helper only
reads the pinned method documents and their Git blob hashes as text; it never
evaluates upstream content and never writes outside an explicitly named
cache directory.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from typing import Any


def _load_sibling_module(name: str) -> Any:
    """Load a sibling script module by path so the helper stays runnable alone.

    Bytecode caching is disabled while loading so that a read-only command
    never writes a ``__pycache__`` directory into an installed plugin.
    """
    module_path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load sibling module: {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


snapshot_common = _load_sibling_module("snapshot_common")

canonical_json = snapshot_common.canonical_json
snapshot_digest = snapshot_common.snapshot_digest
git_blob_sha = snapshot_common.git_blob_sha
utc_now = snapshot_common.utc_now
safe_relative_path = snapshot_common.safe_relative_path
parse_json_content = snapshot_common.parse_json_content
validate_file_record = snapshot_common.validate_file_record
file_digest = snapshot_common.file_digest
read_text_file = snapshot_common.read_text_file
write_atomically = snapshot_common.write_atomically
catalog_lock = snapshot_common.catalog_lock
catalog_lock_path = snapshot_common.catalog_lock_path
assert_target_unchanged = snapshot_common.assert_target_unchanged
request_json = snapshot_common.request_json
api_url = snapshot_common.api_url
resolve_revision = snapshot_common.resolve_revision
fetch_tree = snapshot_common.fetch_tree
fetch_blob = snapshot_common.fetch_blob


SCHEMA_VERSION = 1
UPSTREAM_REPOSITORY = "heydamir/unslop"
UPSTREAM_WEB = "https://github.com/heydamir/unslop"
DEFAULT_API_BASE_URL = "https://api.github.com"
LICENSE_PATH = "LICENSE"
METHOD_PATH = "skills/unslop/SKILL.md"
MAX_LICENSE_BYTES = 64 * 1024
MAX_DOCUMENT_BYTES = 128 * 1024
MAX_TREE_BYTES = 4 * 1024 * 1024
DEFAULT_STALENESS_HOURS = 24

# The import scope is a local decision, never an upstream one: upstream content
# cannot widen it.  Upstream scripts, media and install instructions stay out.
# The import scope is a local decision, never an upstream one: upstream content
# cannot widen it.  Upstream scripts, media and install instructions stay out.
# Every reference document that SKILL.md links to is included, so the bundled
# method never points at a file the package does not carry.
INCLUDED_PATHS: tuple[str, ...] = (
    LICENSE_PATH,
    METHOD_PATH,
    "skills/unslop/references/effects.md",
    "skills/unslop/references/refs.md",
    "skills/unslop/references/rtl.md",
    "skills/unslop/references/signs.md",
    "skills/unslop/references/tokens.md",
    "skills/unslop/references/visuals.md",
)

EXCLUDED_PATHS: dict[str, str] = {
    "skills/unslop/scripts/": "upstream scripts are not imported method text",
    "skills/unslop/references/refs/": "upstream media is not imported method text",
    "skills/unslop/agents/": "upstream agent wiring is not imported method text",
    "examples/": "upstream example pages are not imported method text",
    "test/": "upstream tests are not imported method text",
    "README.md": "upstream install instructions are not imported method text",
    ".claude-plugin/": "upstream plugin metadata is not imported method text",
}

ATTRIBUTION: dict[str, str] = {
    "author": "Damir Sokolovsky",
    "author_url": "https://github.com/heydamir",
    "source_url": "https://github.com/heydamir/unslop",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
}

SCRIPT_PATH = Path(__file__).resolve()
SKILL_ROOT = SCRIPT_PATH.parent.parent
BUNDLED_SNAPSHOT_PATH = SKILL_ROOT / "assets" / "unslop" / "snapshot.json"


UnslopError = snapshot_common.SnapshotError
"""An Unslop snapshot is invalid, unavailable, or unsafe to replace."""


def source_url(revision: str, path: str) -> str:
    return f"{UPSTREAM_WEB}/blob/{revision}/{path}"


def document_role(path: str) -> str:
    if path == LICENSE_PATH:
        return "license"
    if path == METHOD_PATH:
        return "method"
    return "reference"


def max_size_for_path(path: str) -> int:
    if path == LICENSE_PATH:
        return MAX_LICENSE_BYTES
    return MAX_DOCUMENT_BYTES


def validate_snapshot(snapshot: Any) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise UnslopError("snapshot must be a JSON object")
    required_keys = {"schema_version", "upstream", "files", "snapshot_sha256"}
    if set(snapshot) != required_keys:
        raise UnslopError("snapshot has unexpected top-level fields")
    if snapshot["schema_version"] != SCHEMA_VERSION:
        raise UnslopError("snapshot schema version is unsupported")
    if not isinstance(snapshot["snapshot_sha256"], str):
        raise UnslopError("snapshot is missing its integrity hash")
    if snapshot_digest(snapshot) != snapshot["snapshot_sha256"]:
        raise UnslopError("snapshot differs from its recorded baseline hash")

    upstream = snapshot["upstream"]
    if not isinstance(upstream, dict) or set(upstream) != {
        "repository",
        "ref",
        "revision",
        "fetched_at",
    }:
        raise UnslopError("snapshot upstream provenance is invalid")
    if upstream["repository"] != UPSTREAM_REPOSITORY or upstream["ref"] != "main":
        raise UnslopError("snapshot must retain the approved Unslop upstream")
    if not isinstance(upstream["revision"], str) or not re.fullmatch(
        r"[0-9a-f]{40}", upstream["revision"]
    ):
        raise UnslopError("snapshot upstream revision is invalid")
    if not isinstance(upstream["fetched_at"], str):
        raise UnslopError("snapshot fetched_at provenance is invalid")

    files = snapshot["files"]
    if not isinstance(files, dict):
        raise UnslopError("snapshot files must be an object")
    for path in files:
        if not safe_relative_path(path):
            raise UnslopError(f"snapshot contains an unsafe path: {path}")
    if set(files) != set(INCLUDED_PATHS):
        raise UnslopError("snapshot must contain exactly the approved import scope")
    for path in INCLUDED_PATHS:
        validate_file_record(path, files[path], max_size_for_path(path))
    return snapshot


def read_snapshot_with_digest(path: Path) -> tuple[dict[str, Any], str]:
    try:
        raw = path.read_bytes()
        content = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise UnslopError(f"cannot read snapshot {path}: {error}") from error
    snapshot = validate_snapshot(parse_json_content(content, f"snapshot {path}"))
    return snapshot, hashlib.sha256(raw).hexdigest()


def read_snapshot(path: Path) -> dict[str, Any]:
    snapshot, _ = read_snapshot_with_digest(path)
    return snapshot


def make_snapshot(
    *,
    revision: str,
    fetched_at: str,
    files: dict[str, dict[str, str]],
) -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "upstream": {
            "repository": UPSTREAM_REPOSITORY,
            "ref": "main",
            "revision": revision,
            "fetched_at": fetched_at,
        },
        "files": files,
        "snapshot_sha256": "",
    }
    snapshot["snapshot_sha256"] = snapshot_digest(snapshot)
    return validate_snapshot(snapshot)


def build_snapshot_from_input(input_path: Path) -> dict[str, Any]:
    """Build a validated immutable snapshot from a pinned upstream input file."""
    source = parse_json_content(read_text_file(input_path, "upstream input"), "upstream input")
    if not isinstance(source, dict) or set(source) != {
        "repository",
        "ref",
        "commit",
        "fetched_at",
        "files",
    }:
        raise UnslopError("upstream input has an unsupported schema")
    if source["repository"] != UPSTREAM_REPOSITORY or source["ref"] != "main":
        raise UnslopError("upstream input is not the approved Unslop source")
    if not isinstance(source["files"], dict):
        raise UnslopError("upstream input files must be an object")
    files: dict[str, dict[str, str]] = {}
    for path, record in source["files"].items():
        if not isinstance(path, str) or not safe_relative_path(path):
            raise UnslopError("upstream input has an unsafe file path")
        if not isinstance(record, dict) or set(record) != {"sha", "content"}:
            raise UnslopError(f"upstream input record is invalid: {path}")
        files[path] = {"sha": record["sha"], "content": record["content"]}
    return make_snapshot(
        revision=source["commit"],
        fetched_at=source["fetched_at"],
        files=files,
    )


def cache_snapshot_path(cache_dir: Path) -> Path:
    return cache_dir / "unslop-snapshot.json"


def cache_status_path(cache_dir: Path) -> Path:
    return cache_dir / "unslop-refresh-status.json"


def read_cache_status(cache_dir: Path) -> dict[str, Any] | None:
    path = cache_status_path(cache_dir)
    if not path.exists():
        return None
    value = parse_json_content(read_text_file(path, "refresh status"), "refresh status")
    if not isinstance(value, dict) or set(value) != {
        "checked_at",
        "revision",
        "snapshot_sha256",
    }:
        raise UnslopError("refresh status has an unsupported schema")
    if not isinstance(value["checked_at"], str):
        raise UnslopError("refresh status has an invalid check time")
    if not isinstance(value["revision"], str) or not re.fullmatch(r"[0-9a-f]{40}", value["revision"]):
        raise UnslopError("refresh status has an invalid revision")
    if not isinstance(value["snapshot_sha256"], str) or not re.fullmatch(
        r"[0-9a-f]{64}", value["snapshot_sha256"]
    ):
        raise UnslopError("refresh status has an invalid snapshot hash")
    return value


def write_cache_status(cache_dir: Path, snapshot: dict[str, Any]) -> None:
    status = {
        "checked_at": utc_now(),
        "revision": snapshot["upstream"]["revision"],
        "snapshot_sha256": snapshot["snapshot_sha256"],
    }
    write_atomically(cache_status_path(cache_dir), canonical_json(status) + b"\n")


def cached_or_bundled_snapshot(
    cache_dir: Path | None,
    bundled_path: Path,
) -> tuple[dict[str, Any], Path, list[str]]:
    if cache_dir is not None:
        cached_path = cache_snapshot_path(cache_dir)
        if cached_path.exists():
            try:
                return read_snapshot(cached_path), cached_path, []
            except UnslopError as error:
                bundled_snapshot = read_snapshot(bundled_path)
                warning = (
                    f"Cached snapshot is invalid and was not modified; using bundled snapshot instead: {error}"
                )
                return bundled_snapshot, bundled_path, [warning]
    return read_snapshot(bundled_path), bundled_path, []


def selected_cache_status(
    snapshot: dict[str, Any],
    cache_dir: Path | None,
) -> tuple[dict[str, Any] | None, list[str]]:
    if cache_dir is None:
        return None, []
    try:
        status = read_cache_status(cache_dir)
    except UnslopError as error:
        return None, [f"Refresh status is invalid and is treated as stale: {error}"]
    if status is None:
        return None, []
    if (
        status["revision"] != snapshot["upstream"]["revision"]
        or status["snapshot_sha256"] != snapshot["snapshot_sha256"]
    ):
        return None, ["Refresh status does not belong to the selected snapshot and is treated as stale."]
    return status, []


def snapshot_status(
    snapshot: dict[str, Any],
    cache_dir: Path | None,
    *,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    status, status_warnings = selected_cache_status(snapshot, cache_dir)
    all_warnings = list(warnings or []) + status_warnings
    stale = True
    if status is not None:
        try:
            checked_at = dt.datetime.fromisoformat(status["checked_at"])
            if checked_at.tzinfo is None:
                raise ValueError("refresh status is missing a time zone")
            now = dt.datetime.fromisoformat(utc_now())
            stale = now - checked_at > dt.timedelta(hours=DEFAULT_STALENESS_HOURS)
        except (TypeError, ValueError):
            stale = True
            all_warnings.append("Refresh status check time is invalid and is treated as stale.")
    return {
        "revision": snapshot["upstream"]["revision"],
        "fetched_at": snapshot["upstream"]["fetched_at"],
        "snapshot_sha256": snapshot["snapshot_sha256"],
        "document_count": len(INCLUDED_PATHS),
        "cache_status": status,
        "check_due": stale,
        "staleness_hours": DEFAULT_STALENESS_HOURS,
        "warnings": all_warnings,
    }


def resolve_document(snapshot: dict[str, Any], requested: str) -> str:
    """Resolve an exact import-scope path, or a unique unambiguous suffix."""
    files = snapshot["files"]
    if requested in files:
        return requested
    matches = sorted(path for path in files if path.endswith(f"/{requested}") or path == requested)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise UnslopError(
            f"document is not in the import scope: {requested}; "
            f"available: {', '.join(sorted(files))}"
        )
    raise UnslopError(f"document name is ambiguous: {requested}")


def compare_upstream(
    snapshot: dict[str, Any],
    *,
    api_base_url: str,
    timeout: float,
) -> dict[str, Any]:
    """Resolve the upstream head and compare the import scope without writing."""
    revision = resolve_revision(api_base_url, UPSTREAM_REPOSITORY, timeout)
    tree = fetch_tree(
        api_base_url,
        UPSTREAM_REPOSITORY,
        revision,
        timeout,
        MAX_TREE_BYTES,
    )
    local_files = snapshot["files"]
    changed: list[str] = []
    unchanged: list[str] = []
    missing_upstream: list[str] = []
    for path in INCLUDED_PATHS:
        if path not in tree:
            missing_upstream.append(path)
            continue
        if local_files[path]["sha"] == tree[path]["sha"]:
            unchanged.append(path)
        else:
            changed.append(path)
    return {
        "local_revision": snapshot["upstream"]["revision"],
        "remote_revision": revision,
        "upstream_commit_changed": revision != snapshot["upstream"]["revision"],
        # A document dropped upstream changes the effective method content just
        # as a modified document does, so an upstream deletion is not silent.
        "method_content_changed": bool(changed) or bool(missing_upstream),
        "changed_documents": changed,
        "unchanged_documents": unchanged,
        "missing_upstream_documents": missing_upstream,
        "mutated": False,
    }


def prepare_updated_snapshot(
    snapshot: dict[str, Any],
    *,
    api_base_url: str,
    timeout: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Download and fully validate a candidate without changing local files."""
    revision = resolve_revision(api_base_url, UPSTREAM_REPOSITORY, timeout)
    tree = fetch_tree(
        api_base_url,
        UPSTREAM_REPOSITORY,
        revision,
        timeout,
        MAX_TREE_BYTES,
    )
    current_files = snapshot["files"]
    fetched_paths: list[str] = []
    next_files: dict[str, dict[str, str]] = {}
    for path in INCLUDED_PATHS:
        if path not in tree:
            raise UnslopError(f"upstream tree is missing required document: {path}")
        current = current_files.get(path)
        if current is not None and current["sha"] == tree[path]["sha"]:
            next_files[path] = current
            continue
        next_files[path] = fetch_blob(
            api_base_url,
            UPSTREAM_REPOSITORY,
            tree,
            path,
            timeout,
            max_size_for_path(path),
        )
        fetched_paths.append(path)

    if revision == snapshot["upstream"]["revision"] and next_files == current_files:
        candidate = snapshot
    else:
        candidate = make_snapshot(
            revision=revision,
            fetched_at=utc_now(),
            files=next_files,
        )
    changed = sorted(
        path for path in INCLUDED_PATHS if next_files[path]["sha"] != current_files[path]["sha"]
    )
    return candidate, {
        "source_revision": revision,
        "changed_documents": changed,
        "unchanged_documents": sorted(set(INCLUDED_PATHS) - set(changed)),
        "fetched_paths": fetched_paths,
    }


def refresh_snapshot(
    *,
    target_path: Path,
    base_snapshot_path: Path,
    api_base_url: str,
    timeout: float,
    cache_dir: Path | None = None,
    before_replace: Any = None,
) -> dict[str, Any]:
    """Synchronize one cache or explicit bundled target, preserving prior bytes on failure.

    ``before_replace`` is invoked immediately before the refresh commits, so a
    caller can observe what a concurrent edit does to the result.
    """
    if target_path.is_symlink():
        raise UnslopError(f"refusing to refresh a symlinked target: {target_path}")
    current = read_snapshot(target_path if target_path.exists() else base_snapshot_path)
    lock_path = catalog_lock_path(target_path)
    with catalog_lock(lock_path):
        original_target_digest: str | None = None
        if target_path.exists():
            current, original_target_digest = read_snapshot_with_digest(target_path)
        candidate, summary = prepare_updated_snapshot(
            current,
            api_base_url=api_base_url,
            timeout=timeout,
        )
        changed = candidate["snapshot_sha256"] != current["snapshot_sha256"]
        if before_replace is not None:
            before_replace()
        # A concurrent edit to the target invalidates this refresh whether or not
        # the upstream content changed, so the check runs before every write.
        assert_target_unchanged(target_path, original_target_digest, subject="snapshot")
        if changed:
            write_atomically(target_path, canonical_json(candidate) + b"\n")
        if cache_dir is not None:
            write_cache_status(cache_dir, candidate)
        return {"changed": changed, **summary}


def command_status(args: argparse.Namespace) -> dict[str, Any]:
    snapshot, selected_path, warnings = cached_or_bundled_snapshot(args.cache_dir, args.snapshot)
    return {
        "snapshot_path": str(selected_path),
        "upstream": snapshot["upstream"],
        "attribution": ATTRIBUTION,
        **snapshot_status(snapshot, args.cache_dir, warnings=warnings),
    }


def command_check(args: argparse.Namespace) -> dict[str, Any]:
    snapshot, selected_path, warnings = cached_or_bundled_snapshot(args.cache_dir, args.snapshot)
    _, freshness_warnings = selected_cache_status(snapshot, args.cache_dir)
    comparison = compare_upstream(
        snapshot,
        api_base_url=args.api_base_url,
        timeout=args.timeout,
    )
    return {
        "snapshot_path": str(selected_path),
        **comparison,
        "warnings": warnings + freshness_warnings,
    }


def command_update(args: argparse.Namespace) -> dict[str, Any]:
    if args.cache_dir is None and not args.allow_bundled_write:
        raise UnslopError(
            "update requires --cache-dir, or --allow-bundled-write with an explicit --snapshot target"
        )
    if args.cache_dir is not None:
        target_path = cache_snapshot_path(args.cache_dir)
        base_snapshot_path = args.snapshot
    else:
        target_path = args.snapshot
        base_snapshot_path = args.snapshot
        if target_path == BUNDLED_SNAPSHOT_PATH and not args.allow_bundled_write:
            raise UnslopError("writing the bundled snapshot requires --allow-bundled-write")
    summary = refresh_snapshot(
        target_path=target_path,
        base_snapshot_path=base_snapshot_path,
        api_base_url=args.api_base_url,
        timeout=args.timeout,
        cache_dir=args.cache_dir,
    )
    return {"target_path": str(target_path), **summary}


def command_list(args: argparse.Namespace) -> dict[str, Any]:
    snapshot, selected_path, warnings = cached_or_bundled_snapshot(args.cache_dir, args.snapshot)
    _, freshness_warnings = selected_cache_status(snapshot, args.cache_dir)
    revision = snapshot["upstream"]["revision"]
    documents = []
    for path in INCLUDED_PATHS:
        record = snapshot["files"][path]
        documents.append(
            {
                "path": path,
                "role": document_role(path),
                "sha": record["sha"],
                "bytes": len(record["content"].encode("utf-8")),
                "pinned_source_url": source_url(revision, path),
            }
        )
    return {
        "snapshot_path": str(selected_path),
        "revision": revision,
        "attribution": ATTRIBUTION,
        "documents": documents,
        "excluded_upstream_paths": EXCLUDED_PATHS,
        "warnings": warnings + freshness_warnings,
    }


def command_show(args: argparse.Namespace) -> dict[str, Any]:
    snapshot, selected_path, warnings = cached_or_bundled_snapshot(args.cache_dir, args.snapshot)
    _, freshness_warnings = selected_cache_status(snapshot, args.cache_dir)
    path = resolve_document(snapshot, args.document)
    revision = snapshot["upstream"]["revision"]
    return {
        "snapshot_path": str(selected_path),
        "path": path,
        "role": document_role(path),
        "sha": snapshot["files"][path]["sha"],
        "pinned_source_url": source_url(revision, path),
        "source_revision": revision,
        "attribution": ATTRIBUTION,
        "document": snapshot["files"][path]["content"],
        "warnings": warnings + freshness_warnings,
    }


def command_bundle(args: argparse.Namespace) -> dict[str, Any]:
    snapshot = build_snapshot_from_input(args.input)
    write_atomically(args.output, canonical_json(snapshot) + b"\n")
    return {
        "output": str(args.output),
        "revision": snapshot["upstream"]["revision"],
        "document_count": len(INCLUDED_PATHS),
        "snapshot_sha256": snapshot["snapshot_sha256"],
    }


def path_argument(value: str) -> Path:
    return Path(value).expanduser().resolve()


def add_snapshot_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--snapshot",
        type=path_argument,
        default=BUNDLED_SNAPSHOT_PATH,
        help="bundled snapshot or an explicit maintainer target",
    )
    parser.add_argument(
        "--cache-dir",
        type=path_argument,
        help="explicit prototype/workspace cache directory; never defaults to an installed package",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="read the local snapshot and cache status")
    add_snapshot_arguments(status_parser)
    status_parser.set_defaults(handler=command_status)

    check_parser = subparsers.add_parser("check", help="compare the import scope with upstream")
    add_snapshot_arguments(check_parser)
    check_parser.add_argument("--api-base-url", default=DEFAULT_API_BASE_URL)
    check_parser.add_argument("--timeout", type=float, default=10.0)
    check_parser.set_defaults(handler=command_check)

    update_parser = subparsers.add_parser(
        "update",
        help="atomically refresh an explicit cache or bundled target",
    )
    add_snapshot_arguments(update_parser)
    update_parser.add_argument("--allow-bundled-write", action="store_true")
    update_parser.add_argument("--api-base-url", default=DEFAULT_API_BASE_URL)
    update_parser.add_argument("--timeout", type=float, default=10.0)
    update_parser.set_defaults(handler=command_update)

    list_parser = subparsers.add_parser("list", help="list the imported method documents")
    add_snapshot_arguments(list_parser)
    list_parser.set_defaults(handler=command_list)

    show_parser = subparsers.add_parser("show", help="read one imported method document")
    add_snapshot_arguments(show_parser)
    show_parser.add_argument("--document", required=True)
    show_parser.set_defaults(handler=command_show)

    bundle_parser = subparsers.add_parser(
        "bundle",
        help="build a bundled snapshot from a pinned input file",
    )
    bundle_parser.add_argument("--input", type=path_argument, required=True)
    bundle_parser.add_argument("--output", type=path_argument, required=True)
    bundle_parser.set_defaults(handler=command_bundle)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        result = args.handler(args)
    except UnslopError as error:
        parser.exit(2, f"error: {error}\n")
    if isinstance(result, str):
        print(result, end="")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
