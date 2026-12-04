#!/usr/bin/env python3
"""Source-independent helpers for bundled upstream snapshots.

The Hallmark theme catalog and the Unslop method snapshot both import these
primitives instead of keeping their own copies.  Only the mechanics that do
not depend on the upstream source live here: canonical JSON, Git blob
hashing, path safety, file-record validation, atomic writes, the non-stealing
ownership lock and the GitHub git-data access layer.  Source-specific
validation, ranking and command surfaces stay in their own helper modules.
"""

from __future__ import annotations

import base64
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Iterator
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SnapshotError(RuntimeError):
    """A snapshot is invalid, unavailable, or unsafe to replace."""


def canonical_json(value: Any) -> bytes:
    text = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError as error:
        raise SnapshotError(f"value contains text that is not valid UTF-8: {error}") from error


def read_text_file(path: Path, description: str) -> str:
    """Read a UTF-8 text file, reporting decode failures as snapshot errors."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise SnapshotError(f"cannot read {description} {path}: {error}") from error


def snapshot_digest(snapshot: dict[str, Any]) -> str:
    payload = dict(snapshot)
    payload.pop("snapshot_sha256", None)
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def git_blob_sha(content: str) -> str:
    encoded = content.encode("utf-8")
    header = f"blob {len(encoded)}\0".encode("ascii")
    return hashlib.sha1(header + encoded).hexdigest()


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def safe_relative_path(path: str) -> bool:
    parts = Path(path).parts
    return bool(path) and not Path(path).is_absolute() and ".." not in parts


def parse_json_content(content: str, description: str) -> Any:
    try:
        return json.loads(content)
    except json.JSONDecodeError as error:
        raise SnapshotError(f"{description} is not valid JSON: {error.msg}") from error


def validate_file_record(path: str, record: Any, maximum_bytes: int) -> None:
    if not isinstance(record, dict) or set(record) != {"sha", "content"}:
        raise SnapshotError(f"{path} must contain only sha and content")
    content = record["content"]
    sha = record["sha"]
    if not isinstance(content, str) or not isinstance(sha, str):
        raise SnapshotError(f"{path} has invalid content or blob hash")
    try:
        content_bytes = content.encode("utf-8")
    except UnicodeEncodeError as error:
        raise SnapshotError(f"{path} contains text that is not valid UTF-8: {error}") from error
    if len(content_bytes) > maximum_bytes:
        raise SnapshotError(f"{path} exceeds its size limit")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise SnapshotError(f"{path} has an invalid Git blob hash")
    if git_blob_sha(content) != sha:
        raise SnapshotError(f"{path} differs from its recorded Git blob hash")


def file_digest(path: Path) -> str:
    """Return the SHA-256 of the raw bytes at path, without interpreting them."""
    try:
        content = path.read_bytes()
    except OSError as error:
        raise SnapshotError(f"cannot read snapshot bytes {path}: {error}") from error
    return hashlib.sha256(content).hexdigest()

def write_atomically(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(file_descriptor, "wb") as temporary_file:
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
        directory_descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            temporary_path.unlink()
        raise


@contextlib.contextmanager
def catalog_lock(lock_path: Path) -> Iterator[None]:
    """Hold a non-stealing ownership lock for a snapshot mutation."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise SnapshotError(f"snapshot is locked by another owner: {lock_path}") from error
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as lock_file:
            lock_file.write(f"pid={os.getpid()} created_at={utc_now()}\n")
            lock_file.flush()
            os.fsync(lock_file.fileno())
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            lock_path.unlink()


def catalog_lock_path(target_path: Path) -> Path:
    """Return the one ownership lock path for a named snapshot target.

    The path is normalized without resolving symlinks, so the lock always
    stays inside the explicitly named cache directory instead of following a
    symlinked target out of it.
    """
    named_target = Path(os.path.abspath(os.path.expanduser(str(target_path))))
    return named_target.with_name(f".{named_target.name}.lock")


def assert_target_unchanged(
    target_path: Path,
    original_digest: str | None,
    *,
    subject: str = "snapshot",
) -> None:
    """Refuse to continue when the target changed since it was read."""
    latest_digest = file_digest(target_path) if target_path.exists() else None
    if latest_digest != original_digest:
        raise SnapshotError(
            f"{subject} changed during refresh; refusing to overwrite local edits"
        )


def request_json(
    url: str,
    timeout: float,
    maximum_bytes: int,
    description: str,
) -> dict[str, Any]:
    request = Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "sdlc-prototype"},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(maximum_bytes + 1)
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        raise SnapshotError(f"upstream request failed for {url}: {error}") from error
    if len(raw) > maximum_bytes:
        raise SnapshotError(f"upstream response exceeded the JSON size limit: {url}")
    value = parse_json_content(raw.decode("utf-8"), description)
    if not isinstance(value, dict):
        raise SnapshotError(f"upstream response must be a JSON object: {url}")
    return value


def api_url(api_base_url: str, repository: str, suffix: str) -> str:
    base = api_base_url.rstrip("/")
    if not base.startswith(("https://", "http://")):
        raise SnapshotError("api base URL must use HTTP(S)")
    return f"{base}/repos/{repository}/{suffix.lstrip('/')}"


def resolve_revision(api_base_url: str, repository: str, timeout: float) -> str:
    commit = request_json(
        api_url(api_base_url, repository, "commits/main"),
        timeout,
        256 * 1024,
        "upstream commit",
    )
    revision = commit.get("sha")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise SnapshotError("upstream main did not resolve to a full commit SHA")
    return revision


def fetch_tree(
    api_base_url: str,
    repository: str,
    revision: str,
    timeout: float,
    maximum_bytes: int,
) -> dict[str, dict[str, Any]]:
    payload = request_json(
        api_url(api_base_url, repository, f"git/trees/{revision}?recursive=1"),
        timeout,
        maximum_bytes,
        "upstream tree",
    )
    if payload.get("truncated"):
        raise SnapshotError("upstream tree was truncated")
    entries = payload.get("tree")
    if not isinstance(entries, list):
        raise SnapshotError("upstream tree is missing its entries")

    tree: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise SnapshotError("upstream tree contains an invalid entry")
        path = entry.get("path")
        sha = entry.get("sha")
        size = entry.get("size")
        if not isinstance(path, str) or not safe_relative_path(path):
            raise SnapshotError("upstream tree contains an unsafe path")
        if entry.get("type") != "blob" or not isinstance(sha, str) or not re.fullmatch(
            r"[0-9a-f]{40}", sha
        ):
            continue
        if not isinstance(size, int) or size < 0:
            raise SnapshotError(f"upstream tree has an invalid blob size: {path}")
        tree[path] = {"sha": sha, "size": size}
    return tree


def base64_envelope_budget(decoded_bytes: int) -> int:
    """Return the JSON response budget for a blob of the given decoded size.

    A base64 blob travels inside a JSON envelope, so the response is larger
    than the decoded file.  The decoded limit stays the caller's limit; this
    only sizes the download that may carry it.
    """
    encoded = 4 * ((decoded_bytes + 2) // 3)
    # GitHub wraps base64 at 60 characters and each newline costs two bytes
    # once it is escaped inside the JSON string.
    return encoded + 2 * (encoded // 60) + 8192


def fetch_blob(
    api_base_url: str,
    repository: str,
    tree: dict[str, dict[str, Any]],
    path: str,
    timeout: float,
    maximum_bytes: int,
) -> dict[str, str]:
    if path not in tree:
        raise SnapshotError(f"upstream tree is missing required file: {path}")
    metadata = tree[path]
    if metadata["size"] > maximum_bytes:
        raise SnapshotError(f"upstream file exceeds its size limit: {path}")
    payload = request_json(
        api_url(api_base_url, repository, f"git/blobs/{metadata['sha']}"),
        timeout,
        base64_envelope_budget(maximum_bytes),
        "upstream blob",
    )
    if payload.get("encoding") != "base64" or not isinstance(payload.get("content"), str):
        raise SnapshotError(f"upstream blob has unsupported encoding: {path}")
    try:
        encoded_content = payload["content"].replace("\n", "").replace("\r", "")
        raw = base64.b64decode(encoded_content, validate=True)
        content = raw.decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise SnapshotError(f"upstream blob is not UTF-8 text: {path}") from error
    if len(raw) > maximum_bytes:
        raise SnapshotError(f"upstream file exceeds its size limit: {path}")
    if git_blob_sha(content) != metadata["sha"]:
        raise SnapshotError(f"upstream blob hash did not match its tree entry: {path}")
    return {"sha": metadata["sha"], "content": content}


def reuse_or_fetch_file(
    *,
    path: str,
    current_files: dict[str, dict[str, str]],
    tree: dict[str, dict[str, Any]],
    api_base_url: str,
    repository: str,
    timeout: float,
    maximum_bytes: int,
    fetched_paths: list[str],
) -> dict[str, str]:
    current = current_files.get(path)
    if current is not None and path in tree and current["sha"] == tree[path]["sha"]:
        return current
    record = fetch_blob(
        api_base_url,
        repository,
        tree,
        path,
        timeout,
        maximum_bytes,
    )
    fetched_paths.append(path)
    return record
