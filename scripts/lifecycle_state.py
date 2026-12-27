#!/usr/bin/env python3
"""Small Git-tracked state store for the default SDLC lifecycle.

``.sdlc-v1/state.json`` is the only progress source. Product and engineering
context remains ordinary Markdown under ``.sdlc-v1/context/`` and is referenced
by path. Git provides history and cross-clone transport; there is no event
ledger, hash chain, journal, compatibility runtime, or automatic Git action.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
from typing import Callable, Iterator, Mapping, Sequence


STATE_DIRECTORY = ".sdlc-v1"
STATE_FILENAME = "state.json"
STATE_FORMAT = "sdlc-lightweight-state-v1"
STATE_VERSION = 3

_STATE_FIELDS = frozenset({"state_format", "state_version", "requirements", "features"})
_REQUIREMENT_FIELDS = frozenset({
    "id", "title", "description", "domain", "priority", "status", "depends_on", "feature_id",
    "product_context_ref", "created_at", "updated_at",
})
_FEATURE_FIELDS = frozenset({
    "id", "requirement_id", "branch", "status", "tasks", "validation", "review", "release",
    "engineering_context_ref", "created_at", "updated_at",
})
_REQUIREMENT_FIELDS_WITH_ACCEPTANCE = _REQUIREMENT_FIELDS | {"acceptance"}
_FEATURE_FIELDS_WITH_ACCEPTANCE = _FEATURE_FIELDS | {"acceptance"}
_TASK_FIELDS = frozenset({"id", "title", "status", "depends_on", "updated_at"})
_VALIDATION_FIELDS = frozenset({"result", "command", "commit", "at"})
_REVIEW_FIELDS = frozenset({"decision", "by", "at"})
_RELEASE_FIELDS = frozenset({"status", "commit", "at"})
_SNAPSHOT_FIELDS = frozenset({"algorithm", "normalization", "at", "documents"})
_SNAPSHOT_ALGORITHM = "sha256"
_SNAPSHOT_NORMALIZATION = "context-v1"
_REQUIREMENT_ACCEPTANCE_POINTS = frozenset({"spec_ready"})
_FEATURE_ACCEPTANCE_POINTS = frozenset({"plan", "validation", "review"})
_ACCEPTANCE_POINT_ORDER = ("spec_ready", "plan", "validation", "review")
_DIGEST_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_FRONTMATTER_METADATA_KEYS = ("updated_at", "status", "document_status")
_DOCUMENT_STATUS_PREFIXES = ("- 文档状态：", "**状态**：", "**上次确认**：")

_ID = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,127}$")
_REQUIREMENT_STATUSES = frozenset({"captured", "ready", "in_delivery", "validated", "released", "cancelled"})
_FEATURE_STATUSES = frozenset({"planned", "in_progress", "validated", "reviewed", "released", "cancelled"})
_TASK_STATUSES = frozenset({"todo", "in_progress", "done", "blocked", "cancelled"})
_PRIORITIES = frozenset({"P0", "P1", "P2", "P3"})
_PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
_TASK_TRANSITIONS = {
    "todo": frozenset({"in_progress", "blocked", "cancelled"}),
    "in_progress": frozenset({"todo", "done", "blocked", "cancelled"}),
    "blocked": frozenset({"todo", "in_progress", "cancelled"}),
    "done": frozenset({"todo"}),
    "cancelled": frozenset(),
}
_GIT_LOCAL_ENVIRONMENT_VARIABLES = frozenset({
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
})
_GIT_CONFIG_ENVIRONMENT_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")


class LifecycleStateError(RuntimeError):
    """The lightweight lifecycle state is missing, invalid, or inconsistent."""

    def __init__(self, code: str, *, details: Mapping[str, object] | None = None) -> None:
        super().__init__(code)
        self.details = None if details is None else dict(details)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise LifecycleStateError(f"duplicate-json-field:{key}")
        result[key] = value
    return result


def _repo_root(repo: str | os.PathLike[str]) -> Path:
    path = Path(repo)
    try:
        root = path.resolve(strict=True)
    except OSError as exc:
        raise LifecycleStateError("repository-root-not-found") from exc
    if not root.is_dir():
        raise LifecycleStateError("repository-root-not-directory")
    return root


def _state_directory(root: Path, *, create: bool) -> Path:
    directory = root / STATE_DIRECTORY
    if directory.is_symlink():
        raise LifecycleStateError("state-directory-cannot-be-symlink")
    if not directory.exists():
        if not create:
            return directory
        directory.mkdir(mode=0o755)
    if not directory.is_dir():
        raise LifecycleStateError("state-directory-not-directory")
    return directory


def state_path(repo: str | os.PathLike[str] = ".") -> Path:
    root = _repo_root(repo)
    return _state_directory(root, create=False) / STATE_FILENAME


def _state_file(root: Path, *, require_exists: bool) -> Path:
    """Return the canonical state path without inspecting historical runtimes."""
    path = _state_directory(root, create=False) / STATE_FILENAME
    if path.is_symlink():
        raise LifecycleStateError("state-file-cannot-be-symlink")
    if path.exists() and not path.is_file():
        raise LifecycleStateError("state-file-not-regular")
    if require_exists and not path.exists():
        raise LifecycleStateError("state-not-initialized")
    return path


def _id(value: object, *, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise LifecycleStateError(f"invalid-{label}")
    return value


def _text(value: object, *, label: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or "\x00" in value or (not allow_empty and not value.strip()):
        raise LifecycleStateError(f"invalid-{label}")
    return value


def _optional_text(value: object, *, label: str) -> str | None:
    if value is None:
        return None
    return _text(value, label=label)


def _context_ref(value: object, *, label: str) -> str:
    raw = _text(value, label=label)
    if "\\" in raw:
        raise LifecycleStateError(f"invalid-{label}")
    path = PurePosixPath(raw)
    parts = path.parts
    if (
        path.is_absolute()
        or path.as_posix() != raw
        or any(part in {"", ".", ".."} for part in raw.split("/"))
        or len(parts) < 3
        or parts[:2] != (STATE_DIRECTORY, "context")
        or path.suffix.lower() != ".md"
    ):
        raise LifecycleStateError(f"invalid-{label}")
    return raw


def _require_context_file(root: Path, ref: str, *, label: str) -> None:
    current = root
    try:
        # is_symlink() can raise PermissionError before resolve() is reached.
        for part in PurePosixPath(ref).parts:
            current = current / part
            if current.is_symlink():
                raise LifecycleStateError(f"{label}-cannot-be-symlink:{ref}")
        resolved = current.resolve(strict=True)
        resolved.relative_to(root)
    except FileNotFoundError as exc:
        raise LifecycleStateError(f"{label}-not-found:{ref}") from exc
    except ValueError as exc:
        raise LifecycleStateError(f"{label}-not-found:{ref}") from exc
    except OSError as exc:
        # Existence cannot be confirmed (for example EACCES); report that
        # distinctly instead of claiming the file is missing.
        raise LifecycleStateError(f"{label}-cannot-confirm:{ref}") from exc
    if not resolved.is_file():
        raise LifecycleStateError(f"{label}-not-regular:{ref}")


def _context_file_path(root: Path, ref: str) -> Path:
    path = root
    for part in PurePosixPath(ref).parts:
        path = path / part
    return path


def _read_context_bytes(root: Path, ref: str) -> bytes:
    """Read one context file strictly: inside the repo, no symlinks, must exist."""
    _require_context_file(root, ref, label="context")
    try:
        return _context_file_path(root, ref).read_bytes()
    except OSError as exc:
        raise LifecycleStateError(f"cannot-read-context:{ref}") from exc


def _read_verification_context_bytes(root: Path, ref: str) -> bytes | None:
    """Read one context file for a query; a vanished bound file is drift, not an error."""
    current = root
    try:
        # Treat errors from is_symlink() and stat() consistently.
        for part in PurePosixPath(ref).parts:
            current = current / part
            if current.is_symlink():
                raise LifecycleStateError(f"context-cannot-be-symlink:{ref}")
        path = current
        info = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        # Existence cannot be confirmed (for example a permission error);
        # that is an explicit error, not a three-state result.
        raise LifecycleStateError(f"cannot-confirm-context:{ref}") from exc
    if not stat.S_ISREG(info.st_mode):
        raise LifecycleStateError(f"context-not-regular:{ref}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise LifecycleStateError(f"cannot-read-context:{ref}") from exc


def _split_physical_lines(text: str) -> list[str]:
    """Split only on ``\\n`` so other Unicode separators stay byte-faithful content."""
    lines: list[str] = []
    start = 0
    for index, character in enumerate(text):
        if character == "\n":
            lines.append(text[start:index + 1])
            start = index + 1
    if start < len(text):
        lines.append(text[start:])
    return lines


def _line_content(line: str) -> str:
    if line.endswith("\r\n"):
        return line[:-2]
    if line.endswith("\n") or line.endswith("\r"):
        return line[:-1]
    return line


def _frontmatter_close_index(lines: list[str]) -> int | None:
    """Return the closing marker index of a complete opening frontmatter block."""
    if not lines or _line_content(lines[0]) != "---":
        return None
    open_quote: str | None = None
    flow_stack: list[str] = []
    for index in range(1, len(lines)):
        content = _line_content(lines[index])
        if content == "---":
            if open_quote is not None or flow_stack:
                return None
            return index
        if flow_stack:
            open_quote = _advance_flow_context(content, flow_stack, open_quote)
        elif open_quote is not None:
            if _line_closes_open_quote(content, open_quote):
                open_quote = None
        else:
            open_quote = _unterminated_quoted_value(content)
            if open_quote is None:
                open_quote = _advance_flow_context(content, flow_stack, None)
    return None


_FRONTMATTER_METADATA_KEY_PATTERN = re.compile(r"(updated_at|status|document_status):[ \t]+(\S.*)")
_QUOTE_CHARACTERS = {"\"", "'"}


def _metadata_scalar_value(content: str) -> str | None:
    """Return the value part when the line names a documented top-level key."""
    match = _FRONTMATTER_METADATA_KEY_PATTERN.fullmatch(content)
    if match is None:
        return None
    return match.group(2)


def _quoted_scalar_closing_index(value: str, quote: str) -> int | None:
    """Index of the unescaped closing quote, or None while the scalar stays open."""
    index = 1  # skip the opening quote
    while index < len(value):
        character = value[index]
        if quote == '"' and character == "\\":
            index += 2
            continue
        if character == quote:
            if quote == "'" and value[index + 1:index + 2] == "'":
                index += 2
                continue
            return index
        index += 1
    return None


def _line_closes_open_quote(content: str, quote: str) -> bool:
    """Whether an open quoted scalar closes somewhere within this line."""
    index = 0
    while index < len(content):
        character = content[index]
        if quote == '"' and character == "\\":
            index += 2
            continue
        if character == quote:
            if quote == "'" and content[index + 1:index + 2] == "'":
                index += 2
                continue
            return True
        index += 1
    return False


def _node_start_index(content: str) -> int:
    """Skip indentation and block-sequence indicators before a node."""
    index = len(content) - len(content.lstrip(" \t"))
    while content[index:index + 2] in {"- ", "-\t"}:
        index += 2
        while index < len(content) and content[index] in " \t":
            index += 1
    return index


def _mapping_value_index(content: str) -> int | None:
    """Find the value after a recognizable block mapping key, without parsing it."""
    start = _node_start_index(content)
    if start == len(content):
        return None
    if content[start] in _QUOTE_CHARACTERS:
        closing = _quoted_scalar_closing_index(content[start:], content[start])
        if closing is None:
            return None
        index = start + closing + 1
        while index < len(content) and content[index] in " \t":
            index += 1
        if index >= len(content) or content[index] != ":":
            return None
        if index + 1 < len(content) and content[index + 1] not in " \t":
            return None
    else:
        index = start
        while index < len(content):
            character = content[index]
            if character == "#" and (index == start or content[index - 1] in " \t"):
                return None
            if character == ":" and (index + 1 == len(content) or content[index + 1] in " \t"):
                break
            index += 1
        if index == len(content):
            return None
    index += 1
    while index < len(content) and content[index] in " \t":
        index += 1
    return index


def _value_index(content: str) -> int:
    """Locate a mapping/sequence value or standalone node, including properties."""
    properties_pattern = r"(?:[&!][^ \t]+[ \t]+)*"
    start = _node_start_index(content)
    properties = re.match(properties_pattern, content[start:])
    node_index = start + properties.end()
    if content[node_index:node_index + 1] in {"[", "{"}:
        return node_index
    index = _mapping_value_index(content)
    if index is None:
        return node_index
    properties = re.match(properties_pattern, content[index:])
    return index + properties.end()


def _unterminated_quoted_value(content: str) -> str | None:
    """Quote character when a value leaves its scalar open on this line."""
    value = content[_value_index(content):]
    if not value or value[0] not in _QUOTE_CHARACTERS:
        return None
    if _quoted_scalar_closing_index(value, value[0]) is not None:
        return None
    return value[0]


def _is_complete_metadata_scalar(value: str, following: str | None) -> bool:
    """Confirm one complete single-line scalar for a documented top-level key.

    An indented following line may continue the value as a nested block or a
    multi-line scalar, which stays byte-sensitive. Quoted values must close on
    the same line; flow collections, block scalars, and anchored values are not
    confirmable plain scalars. Without full YAML parsing, anything unconfirmed
    is conservatively kept.
    """
    if following is not None and _line_content(following)[:1] in {" ", "\t"}:
        return False
    if value[0] in _QUOTE_CHARACTERS:
        closing = _quoted_scalar_closing_index(value, value[0])
        if closing is None:
            return False
        if value[0] == '"':
            quoted = value[1:closing]
            valid_escape = r'\\(?:[0abtnvfre "\\/N_LP]|x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})'
            if re.search(r'\\', re.sub(valid_escape, "", quoted)):
                return False
        return value[closing + 1:].strip(" \t") == ""
    if value[0] in {"[", "{", "|", ">", "&", "*", "!", "%", "@", "`", "#", ",", "]", "}"}:
        return False
    if re.match(r"[-?:](?:[ \t]|$)", value):
        return False
    if re.search(r":(?:[ \t]|$)|[ \t]#|[\x00-\x08\x0b-\x1f\x7f]", value):
        return False
    return True


def _next_significant_frontmatter_line(lines: list[str], start: int, end: int) -> str | None:
    """Skip blank and comment lines, which cannot establish scalar closure."""
    for line in lines[start:end]:
        content = _line_content(line)
        if not content.strip(" \t") or content.lstrip(" \t").startswith("#"):
            continue
        return line
    return None


def _advance_flow_context(
    content: str, stack: list[str], quote: str | None,
) -> str | None:
    """Track flow collections and quoted strings without interpreting their values.

    Unclosed or mismatched collections remain open so ambiguous later lines are
    retained. Outside a collection, only a value beginning with a flow opener is
    recognized; quoted block values are handled separately by the caller.
    """
    index = 0
    if not stack:
        index = _value_index(content)
        value = content[index:]
        if not value or value[0] not in "[{":
            return None

    while index < len(content):
        character = content[index]
        if quote is not None:
            if quote == '"' and character == "\\":
                index += 2
                continue
            if character == quote:
                if quote == "'" and content[index + 1:index + 2] == "'":
                    index += 2
                    continue
                quote = None
        elif character == "#" and (index == 0 or content[index - 1] in " \t"):
            break
        elif character in _QUOTE_CHARACTERS and (
            index == 0 or content[index - 1] in " \t,:[{?"
        ):
            quote = character
        elif character in "[{":
            stack.append(character)
        elif character in "]}":
            if not stack or stack[-1] != {']': '[', '}': '{'}[character]:
                # An invalid collection is uncertain: keep all remaining lines.
                stack.append("?")
                return quote
            stack.pop()
            # A closed collection can be a mapping key. Continue through the
            # rest of the line to retain its following flow or quoted value.
        index += 1
    return quote


def _drop_frontmatter_metadata_lines(lines: list[str]) -> list[str]:
    close_index = _frontmatter_close_index(lines)
    if close_index is None:
        # No complete frontmatter block: nothing is excluded, conservatively.
        return lines
    kept = []
    open_quote: str | None = None
    flow_stack: list[str] = []
    for index, line in enumerate(lines):
        if not 0 < index < close_index:
            kept.append(line)
            continue
        content = _line_content(line)
        following = _next_significant_frontmatter_line(lines, index + 1, close_index)
        if flow_stack:
            open_quote = _advance_flow_context(content, flow_stack, open_quote)
            kept.append(line)
            continue
        if open_quote is not None:
            # Conservatively keep every line inside a cross-line quoted value;
            # a metadata-like line there is content, not a top-level key.
            if _line_closes_open_quote(content, open_quote):
                open_quote = None
            kept.append(line)
            continue
        value = _metadata_scalar_value(content)
        if value is not None and _is_complete_metadata_scalar(value, following):
            continue
        opened = _unterminated_quoted_value(content)
        if opened is not None:
            open_quote = opened
        else:
            open_quote = _advance_flow_context(content, flow_stack, None)
        kept.append(line)
    return kept


def _heading_level(content: str) -> int | None:
    match = re.match(r"(#{1,6})(\s|$)", content)
    if match is None:
        return None
    return len(match.group(1))


_CODE_FENCE_PATTERN = re.compile(r" {0,3}(`{3,}|~{3,})")


def _code_fence_marker(content: str) -> tuple[str, int] | None:
    """Return the fence character and length for an opening fence-shaped line."""
    match = _CODE_FENCE_PATTERN.match(content)
    if match is None:
        return None
    marker = match.group(1)
    return marker[0], len(marker)


def _closes_code_fence(content: str, character: str, length: int) -> bool:
    """Whether this line is a bare fence closing the given opening fence."""
    indent = len(content) - len(content.lstrip(" "))
    if indent > 3:
        return False
    stripped = content[indent:]
    if len(stripped) < length or any(part != character for part in stripped[:length]):
        return False
    return stripped[length:].strip(" \t") == ""


def _fenced_code_line_flags(lines: list[str], start: int) -> list[bool]:
    """Per-line flags: True when the line belongs to a fenced code block.

    A fence opens with three or more backticks or tildes (up to three leading
    spaces, optional info string) and closes with a bare fence of the same
    character at least as long. An unterminated fence conservatively keeps the
    rest of the document inside the block.
    """
    flags = []
    in_fence = False
    fence_character = ""
    fence_length = 0
    for line in lines[start:]:
        content = _line_content(line)
        marker = _code_fence_marker(content)
        if marker is not None:
            character, length = marker
            if (
                in_fence
                and character == fence_character
                and length >= fence_length
                and _closes_code_fence(content, character, length)
            ):
                in_fence = False
                flags.append(True)
                continue
            if not in_fence:
                match = _CODE_FENCE_PATTERN.match(content)
                if character == "`" and "`" in content[match.end():]:
                    flags.append(False)
                    continue
                fence_character = character
                fence_length = length
                in_fence = True
            flags.append(True)
            continue
        flags.append(in_fence)
    return flags


def _drop_document_status_lines(lines: list[str]) -> list[str]:
    opens_frontmatter = bool(lines) and _line_content(lines[0]) == "---"
    close_index = _frontmatter_close_index(lines)
    if opens_frontmatter and close_index is None:
        # Incomplete frontmatter: nothing is excluded, conservatively.
        return lines
    body_start = 0 if close_index is None else close_index + 1
    fenced = _fenced_code_line_flags(lines, body_start)
    first_heading = None
    for offset, line in enumerate(lines[body_start:]):
        if fenced[offset]:
            continue
        if _heading_level(_line_content(line)) is not None:
            first_heading = body_start + offset
            break
    if first_heading is None:
        return lines
    drop = set()
    for offset in range(first_heading + 1 - body_start, len(fenced)):
        if fenced[offset]:
            continue
        content = _line_content(lines[body_start + offset])
        if _heading_level(content) == 2:
            break
        if any(content.startswith(prefix) for prefix in _DOCUMENT_STATUS_PREFIXES):
            drop.add(body_start + offset)
    return [line for index, line in enumerate(lines) if index not in drop]


def _normalize_context_v1(text: str) -> str:
    """Drop only the documented lifecycle metadata lines; keep every other byte."""
    lines = _split_physical_lines(text)
    lines = _drop_frontmatter_metadata_lines(lines)
    lines = _drop_document_status_lines(lines)
    return "".join(lines)


def _context_digest(raw: bytes, *, ref: str) -> str:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LifecycleStateError(f"context-not-valid-utf8:{ref}") from exc
    return hashlib.sha256(_normalize_context_v1(text).encode("utf-8")).hexdigest()


def _timestamp(value: object, *, label: str) -> str:
    raw = _text(value, label=label)
    parseable = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    # Python 3.9 rejects ISO 8601 basic timezone offsets (for example,
    # ``+0800``) that later supported Python versions accept. Normalize only a
    # terminal basic offset for parsing; state continues to retain the original
    # timestamp spelling.
    parseable = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", parseable)
    try:
        parsed = datetime.fromisoformat(parseable)
    except ValueError as exc:
        raise LifecycleStateError(f"invalid-{label}") from exc
    if parsed.tzinfo is None:
        raise LifecycleStateError(f"invalid-{label}")
    return raw


def _id_list(value: object, *, label: str) -> list[str]:
    if not isinstance(value, list):
        raise LifecycleStateError(f"invalid-{label}")
    result = [_id(item, label=f"{label}-item") for item in value]
    if len(set(result)) != len(result):
        raise LifecycleStateError(f"duplicate-{label}")
    return result


def _cycle(nodes: Mapping[str, list[str]]) -> list[str] | None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(node: str, trail: list[str]) -> list[str] | None:
        if node in visiting:
            return trail[trail.index(node):] + [node]
        if node in visited:
            return None
        visiting.add(node)
        for dependency in nodes[node]:
            found = walk(dependency, [*trail, node])
            if found:
                return found
        visiting.remove(node)
        visited.add(node)
        return None

    for node in sorted(nodes):
        found = walk(node, [])
        if found:
            return found
    return None


def _validate_validation(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != _VALIDATION_FIELDS:
        raise LifecycleStateError("invalid-feature-validation-fields")
    result = dict(value)
    if result.get("result") not in {"pending", "pass", "fail"}:
        raise LifecycleStateError("invalid-feature-validation-result")
    result["command"] = _optional_text(result.get("command"), label="feature-validation-command")
    result["commit"] = _optional_text(result.get("commit"), label="feature-validation-commit")
    at = result.get("at")
    result["at"] = None if at is None else _timestamp(at, label="feature-validation-at")
    if result["result"] == "pending" and any(result[field] is not None for field in ("command", "commit", "at")):
        raise LifecycleStateError("pending-feature-validation-cannot-have-record")
    if result["result"] != "pending" and (
        result["commit"] is None or result["at"] is None
    ):
        raise LifecycleStateError("completed-feature-validation-requires-commit-and-at")
    return result


def _validate_review(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != _REVIEW_FIELDS:
        raise LifecycleStateError("invalid-feature-review-fields")
    result = dict(value)
    if result.get("decision") not in {"pending", "approved", "changes_requested"}:
        raise LifecycleStateError("invalid-feature-review-decision")
    result["by"] = _optional_text(result.get("by"), label="feature-review-by")
    at = result.get("at")
    result["at"] = None if at is None else _timestamp(at, label="feature-review-at")
    if result["decision"] == "pending" and (result["by"] is not None or result["at"] is not None):
        raise LifecycleStateError("pending-feature-review-cannot-have-record")
    if result["decision"] != "pending" and result["at"] is None:
        raise LifecycleStateError("completed-feature-review-requires-at")
    return result


def _validate_release(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != _RELEASE_FIELDS:
        raise LifecycleStateError("invalid-feature-release-fields")
    result = dict(value)
    if result.get("status") not in {"pending", "released"}:
        raise LifecycleStateError("invalid-feature-release-status")
    result["commit"] = _optional_text(result.get("commit"), label="feature-release-commit")
    at = result.get("at")
    result["at"] = None if at is None else _timestamp(at, label="feature-release-at")
    if result["status"] == "pending" and (result["commit"] is not None or result["at"] is not None):
        raise LifecycleStateError("pending-feature-release-cannot-have-record")
    if result["status"] == "released" and (
        result["commit"] is None or result["at"] is None
    ):
        raise LifecycleStateError("released-feature-requires-commit-and-at")
    return result


def _validate_snapshot(value: object, *, label: str) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != _SNAPSHOT_FIELDS:
        raise LifecycleStateError(f"invalid-{label}-fields")
    result = dict(value)
    if result.get("algorithm") != _SNAPSHOT_ALGORITHM:
        raise LifecycleStateError(f"invalid-{label}-algorithm")
    if result.get("normalization") != _SNAPSHOT_NORMALIZATION:
        raise LifecycleStateError(f"invalid-{label}-normalization")
    result["at"] = _timestamp(result.get("at"), label=f"{label}-at")
    documents = result.get("documents")
    if not isinstance(documents, Mapping) or not documents:
        raise LifecycleStateError(f"invalid-{label}-documents")
    checked_documents: dict[str, object] = {}
    for ref, digest in documents.items():
        checked_documents[_context_ref(ref, label=f"{label}-document-ref")] = digest
        if not isinstance(digest, str) or _DIGEST_PATTERN.fullmatch(digest) is None:
            raise LifecycleStateError(f"invalid-{label}-digest:{ref}")
    result["documents"] = checked_documents
    return result


def _validate_acceptance(value: object, *, label: str, allowed_points: frozenset[str]) -> dict[str, object]:
    if not isinstance(value, Mapping):
        raise LifecycleStateError(f"invalid-{label}-fields")
    unknown_points = sorted(set(value) - allowed_points)
    if unknown_points:
        raise LifecycleStateError(f"invalid-{label}-fields:" + ",".join(unknown_points))
    result: dict[str, object] = {}
    for point in _ACCEPTANCE_POINT_ORDER:
        if point in value:
            result[point] = _validate_snapshot(value[point], label="acceptance-snapshot")
    return result


def _validate_state(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != _STATE_FIELDS:
        raise LifecycleStateError("invalid-state-fields")
    state = deepcopy(dict(value))
    if state.get("state_format") != STATE_FORMAT or state.get("state_version") != STATE_VERSION:
        raise LifecycleStateError("unsupported-state-format")
    requirements = state.get("requirements")
    features = state.get("features")
    if not isinstance(requirements, Mapping) or not isinstance(features, Mapping):
        raise LifecycleStateError("invalid-state-collections")
    requirement_records: dict[str, dict[str, object]] = {}
    for key, raw in requirements.items():
        requirement_id = _id(key, label="requirement-key")
        if not isinstance(raw, Mapping) or set(raw) not in (
            _REQUIREMENT_FIELDS, _REQUIREMENT_FIELDS_WITH_ACCEPTANCE,
        ):
            raise LifecycleStateError(f"invalid-requirement-fields:{requirement_id}")
        record = deepcopy(dict(raw))
        if _id(record.get("id"), label="requirement-id") != requirement_id:
            raise LifecycleStateError(f"requirement-key-id-mismatch:{requirement_id}")
        record["title"] = _text(record.get("title"), label="requirement-title")
        record["description"] = _text(record.get("description"), label="requirement-description", allow_empty=True)
        record["domain"] = _text(record.get("domain"), label="requirement-domain")
        record["product_context_ref"] = _context_ref(
            record.get("product_context_ref"), label="requirement-product-context-ref",
        )
        if record.get("priority") not in _PRIORITIES:
            raise LifecycleStateError(f"invalid-requirement-priority:{requirement_id}")
        if record.get("status") not in _REQUIREMENT_STATUSES:
            raise LifecycleStateError(f"invalid-requirement-status:{requirement_id}")
        record["depends_on"] = _id_list(record.get("depends_on"), label=f"requirement-depends-on:{requirement_id}")
        feature_id = record.get("feature_id")
        record["feature_id"] = None if feature_id is None else _id(feature_id, label="requirement-feature-id")
        record["created_at"] = _timestamp(record.get("created_at"), label="requirement-created-at")
        record["updated_at"] = _timestamp(record.get("updated_at"), label="requirement-updated-at")
        if "acceptance" in record:
            record["acceptance"] = _validate_acceptance(
                record["acceptance"],
                label="requirement-acceptance",
                allowed_points=_REQUIREMENT_ACCEPTANCE_POINTS,
            )
        requirement_records[requirement_id] = record
    missing_requirements = sorted({dependency for record in requirement_records.values()
                                   for dependency in record["depends_on"] if dependency not in requirement_records})
    if missing_requirements:
        raise LifecycleStateError("unknown-requirement-dependency:" + ",".join(missing_requirements))
    requirement_cycle = _cycle({key: list(record["depends_on"]) for key, record in requirement_records.items()})
    if requirement_cycle:
        raise LifecycleStateError("requirement-dependency-cycle:" + "->".join(requirement_cycle))

    feature_records: dict[str, dict[str, object]] = {}
    for key, raw in features.items():
        feature_id = _id(key, label="feature-key")
        if not isinstance(raw, Mapping) or set(raw) not in (
            _FEATURE_FIELDS, _FEATURE_FIELDS_WITH_ACCEPTANCE,
        ):
            raise LifecycleStateError(f"invalid-feature-fields:{feature_id}")
        record = deepcopy(dict(raw))
        if _id(record.get("id"), label="feature-id") != feature_id:
            raise LifecycleStateError(f"feature-key-id-mismatch:{feature_id}")
        requirement_id = _id(record.get("requirement_id"), label="feature-requirement-id")
        if requirement_id not in requirement_records:
            raise LifecycleStateError(f"unknown-feature-requirement:{feature_id}")
        record["requirement_id"] = requirement_id
        record["branch"] = _text(record.get("branch"), label="feature-branch")
        record["engineering_context_ref"] = _context_ref(
            record.get("engineering_context_ref"), label="feature-engineering-context-ref",
        )
        if record.get("status") not in _FEATURE_STATUSES:
            raise LifecycleStateError(f"invalid-feature-status:{feature_id}")
        record["created_at"] = _timestamp(record.get("created_at"), label="feature-created-at")
        record["updated_at"] = _timestamp(record.get("updated_at"), label="feature-updated-at")
        tasks = record.get("tasks")
        if not isinstance(tasks, Mapping):
            raise LifecycleStateError(f"invalid-feature-tasks:{feature_id}")
        task_records: dict[str, dict[str, object]] = {}
        for task_key, task_raw in tasks.items():
            task_id = _id(task_key, label="task-key")
            if not isinstance(task_raw, Mapping) or set(task_raw) != _TASK_FIELDS:
                raise LifecycleStateError(f"invalid-task-fields:{feature_id}/{task_id}")
            task = deepcopy(dict(task_raw))
            if _id(task.get("id"), label="task-id") != task_id:
                raise LifecycleStateError(f"task-key-id-mismatch:{feature_id}/{task_id}")
            task["title"] = _text(task.get("title"), label="task-title")
            if task.get("status") not in _TASK_STATUSES:
                raise LifecycleStateError(f"invalid-task-status:{feature_id}/{task_id}")
            task["depends_on"] = _id_list(task.get("depends_on"), label=f"task-depends-on:{feature_id}/{task_id}")
            task["updated_at"] = _timestamp(task.get("updated_at"), label="task-updated-at")
            task_records[task_id] = task
        unknown_tasks = sorted({dependency for task in task_records.values()
                                for dependency in task["depends_on"] if dependency not in task_records})
        if unknown_tasks:
            raise LifecycleStateError(f"unknown-task-dependency:{feature_id}/" + ",".join(unknown_tasks))
        task_cycle = _cycle({task_id: list(task["depends_on"]) for task_id, task in task_records.items()})
        if task_cycle:
            raise LifecycleStateError(f"task-dependency-cycle:{feature_id}/" + "->".join(task_cycle))
        record["tasks"] = task_records
        record["validation"] = _validate_validation(record.get("validation"))
        record["review"] = _validate_review(record.get("review"))
        record["release"] = _validate_release(record.get("release"))
        if "acceptance" in record:
            record["acceptance"] = _validate_acceptance(
                record["acceptance"],
                label="feature-acceptance",
                allowed_points=_FEATURE_ACCEPTANCE_POINTS,
            )
        feature_records[feature_id] = record

    for requirement_id, requirement in requirement_records.items():
        linked_feature = requirement["feature_id"]
        if linked_feature is None:
            if requirement["status"] not in {"captured", "ready", "cancelled"}:
                raise LifecycleStateError(f"unlinked-requirement-has-delivery-status:{requirement_id}")
            continue
        feature = feature_records.get(linked_feature)
        if feature is None or feature["requirement_id"] != requirement_id:
            raise LifecycleStateError(f"requirement-feature-link-mismatch:{requirement_id}")
        expected_status = {
            "planned": "in_delivery", "in_progress": "in_delivery", "validated": "validated",
            "reviewed": "validated", "released": "released", "cancelled": "cancelled",
        }[str(feature["status"])]
        if requirement["status"] != expected_status:
            raise LifecycleStateError(f"requirement-feature-status-mismatch:{requirement_id}")
    for feature_id, feature in feature_records.items():
        requirement = requirement_records[str(feature["requirement_id"])]
        if requirement["feature_id"] != feature_id:
            raise LifecycleStateError(f"feature-requirement-link-mismatch:{feature_id}")
        validation = feature["validation"]
        review = feature["review"]
        release = feature["release"]
        status = str(feature["status"])
        if status in {"validated", "reviewed", "released"} and validation["result"] != "pass":
            raise LifecycleStateError(f"feature-status-requires-passing-validation:{feature_id}")
        if status in {"reviewed", "released"} and review["decision"] != "approved":
            raise LifecycleStateError(f"feature-status-requires-approved-review:{feature_id}")
        if status == "released" and release["status"] != "released":
            raise LifecycleStateError(f"feature-status-requires-release-record:{feature_id}")
        if status != "released" and release["status"] == "released":
            raise LifecycleStateError(f"release-record-status-mismatch:{feature_id}")
    return {
        "state_format": STATE_FORMAT,
        "state_version": STATE_VERSION,
        "requirements": requirement_records,
        "features": feature_records,
    }


def _empty_state() -> dict[str, object]:
    return {
        "state_format": STATE_FORMAT,
        "state_version": STATE_VERSION,
        "requirements": {},
        "features": {},
    }


def _decode_state(raw: bytes) -> dict[str, object]:
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except LifecycleStateError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LifecycleStateError("invalid-state-json") from exc
    return _validate_state(source)


def _read_state(root: Path) -> dict[str, object]:
    path = _state_file(root, require_exists=True)
    try:
        return _decode_state(path.read_bytes())
    except LifecycleStateError:
        raise
    except OSError as exc:
        raise LifecycleStateError("cannot-read-state") from exc


def _state_identity(path: Path) -> tuple[int, int, int, int]:
    try:
        info = os.stat(path, follow_symlinks=False)
    except OSError as exc:
        raise LifecycleStateError("cannot-stat-state") from exc
    if not stat.S_ISREG(info.st_mode):
        raise LifecycleStateError("state-file-not-regular")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _read_descriptor(descriptor: int) -> bytes:
    with os.fdopen(os.dup(descriptor), "rb", closefd=True) as handle:
        return handle.read()


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise LifecycleStateError("git-is-required-for-lightweight-state") from exc


def _reject_git_local_environment_for_branch_migration() -> None:
    """Keep one migration's Git identity bound to its supplied checkout.

    The explicit names come from ``git rev-parse --local-env-vars`` in the
    supported Git version. ``GIT_NAMESPACE`` and numbered config entries also
    change ref or config resolution, so the migration rejects them as well.
    Other lifecycle commands retain their existing environment behavior.
    """
    redirected = [
        name
        for name in os.environ
        if name in _GIT_LOCAL_ENVIRONMENT_VARIABLES
        or name.startswith(_GIT_CONFIG_ENVIRONMENT_PREFIXES)
    ]
    if redirected:
        raise LifecycleStateError(
            "branch-migration-rejects-git-local-environment:" + ",".join(sorted(redirected)),
        )


def _require_explicit_local_branch(root: Path, branch: str) -> str:
    """Return a validated local branch name without accepting Git shorthand."""
    if branch in {"@", "HEAD"} or branch.startswith("refs/"):
        raise LifecycleStateError("invalid-feature-branch")
    result = _git(root, "check-ref-format", "--branch", branch)
    if result.returncode != 0 or result.stdout.strip() != branch:
        raise LifecycleStateError("invalid-feature-branch")
    return f"refs/heads/{branch}"


def _migration_git_paths(directory: Path) -> tuple[str, str, str]:
    result = _git(
        directory, "rev-parse", "--absolute-git-dir", "--path-format=absolute", "--git-path", "index", "--git-common-dir",
    )
    paths = result.stdout.splitlines()
    if result.returncode or len(paths) != 3 or not all(Path(path).is_absolute() for path in paths):
        raise LifecycleStateError("branch-migration-cannot-check-git-paths")
    return paths[0], paths[1], paths[2]


def _current_branch_migration_identity(
    root: Path, *, branch: str, expected_head: str,
) -> dict[str, str]:
    """Read the current attached checkout identity for a branch migration."""
    actual_root = _git(root, "rev-parse", "--show-toplevel")
    if actual_root.returncode != 0 or not actual_root.stdout.strip():
        raise LifecycleStateError("branch-migration-requires-git-worktree")
    canonical_root = Path(actual_root.stdout.removesuffix("\n")).resolve()
    if canonical_root != root and canonical_root not in root.parents:
        raise LifecycleStateError("branch-migration-repository-root-mismatch")

    # A nested Git directory can set core.worktree to the enclosing checkout.
    # The component's ref and the top-level index must belong to one checkout.
    checkout = {}
    if root != canonical_root:
        git_dir, index, common = _migration_git_paths(root)
        if (git_dir, index, common) != _migration_git_paths(canonical_root):
            raise LifecycleStateError("branch-migration-repository-root-mismatch")
        _verify_component_git_layout(canonical_root, Path(git_dir), Path(index), Path(common))
        checkout = {"git_dir": git_dir, "index": index, "common": common}

    expected_ref = _require_explicit_local_branch(root, branch)
    symbolic_head = _git(root, "symbolic-ref", "--quiet", "HEAD")
    if symbolic_head.returncode != 0 or not symbolic_head.stdout.strip():
        raise LifecycleStateError("branch-migration-requires-attached-local-branch")
    if symbolic_head.stdout.strip() != expected_ref:
        raise LifecycleStateError("branch-migration-branch-not-current-checkout")

    head = _git(root, "rev-parse", "--verify", "HEAD^{commit}")
    if head.returncode != 0 or not head.stdout.strip():
        raise LifecycleStateError("branch-migration-requires-head-commit")
    actual_head = head.stdout.strip()
    if actual_head != expected_head:
        raise LifecycleStateError("branch-migration-head-mismatch")
    return {"head": actual_head, "repo_root": str(canonical_root), **checkout}


def _migration_path_identity(supplied: Path, root: Path, worktree: Path) -> tuple[int, int]:
    """Check the original spelling before trusting a resolved component path."""
    if _repo_root(supplied) != root:
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    if ".." in supplied.parts and (root != worktree or any(p.is_symlink() for p in supplied.parents)):
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    current = supplied
    for _ in root.relative_to(worktree).parts:
        if current.is_symlink():
            raise LifecycleStateError("branch-migration-component-cannot-be-symlink")
        current = current.parent
    # Preserve external aliases to the top level, but never redirect a
    # component inside the checkout to the top-level state.
    if current.is_symlink() and (root != worktree or current.parent.resolve().is_relative_to(worktree)):
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    if _repo_root(current) != worktree:
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    if root != worktree and not _state_file(root, require_exists=False).is_file():
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    try:
        info = root.stat()
    except OSError as exc:
        raise LifecycleStateError("branch-migration-cannot-stat-root") from exc
    return info.st_dev, info.st_ino


def _component_staged_diff(
    worktree: Path, head: str, paths: set[str], *, git_options: Sequence[str] = (),
) -> int:
    # An intent-to-add placeholder can match an empty blob's mode, OID, and stage.
    return _git(
        worktree, "--no-optional-locks", "--no-replace-objects", "--literal-pathspecs",
        "-c", "core.fsmonitor=false", *git_options,
        "diff", "--cached", "--ita-invisible-in-index", "--quiet", "--no-ext-diff", head, "--", *sorted(paths),
    ).returncode


def _component_path_children(
    paths: set[PurePosixPath], *, alias_error: str,
) -> dict[PurePosixPath, dict[str, str]]:
    """Map each selected parent to the exact spellings that may be traversed below it."""
    children: dict[PurePosixPath, dict[str, str]] = {}
    for path in paths:
        for entry in (path, *path.parents):
            if not entry.name:
                continue
            names = children.setdefault(entry.parent, {})
            spelling = names.setdefault(entry.name.casefold(), entry.name)
            if spelling != entry.name:
                raise LifecycleStateError(alias_error)
    # Visit each directory before its children when checking Git and the filesystem.
    return dict(sorted(children.items(), key=lambda item: (len(item[0].parts), item[0])))


def _component_head_entries(
    head: str, children: Mapping[PurePosixPath, dict[str, str]], *,
    read_tree: Callable[[str], str], alias_error: str, entry_error: str,
) -> set[str]:
    trees = {PurePosixPath("."): head}
    expected: set[str] = set()
    for parent, names in children.items():
        tree = trees.get(parent)
        if tree is None:
            continue
        # Literal pathspecs hide aliases. List this level and only descend into selected directories.
        for entry in read_tree(tree).split("\0")[:-1]:
            metadata, _, name = entry.partition("\t")
            spelling = names.get(name.casefold())
            if spelling is None:
                continue
            if spelling != name:
                raise LifecycleStateError(alias_error)
            mode, kind, oid = metadata.split()
            path = parent / name
            if path in children and kind == "tree":
                trees[path] = oid
            elif path not in children and kind == "blob" and mode in {"100644", "100755"}:
                expected.add(f"{mode} {oid} 0\t{path.as_posix()}")
            else:
                raise LifecycleStateError(entry_error)
    return expected


def _component_index_entries(
    listing: str, paths: set[PurePosixPath], children: Mapping[PurePosixPath, dict[str, str]], *,
    alias_error: str, include_parent_entries: bool = False,
) -> set[str]:
    observed = set()
    root_names = children[PurePosixPath(".")]
    for entry in listing.split("\0")[:-1]:
        name = entry.partition("\t")[2]
        if name.partition("/")[0].casefold() not in root_names:
            continue
        path = PurePosixPath(name)
        if include_parent_entries and path in children:
            observed.add(entry)
        for part in (path, *path.parents):
            spelling = children.get(part.parent, {}).get(part.name.casefold())
            if spelling is not None and spelling != part.name:
                raise LifecycleStateError(alias_error)
            if part in paths:
                observed.add(entry)
    return observed


def _component_migration_files(
    worktree: Path, root: Path, head: str, product: str, engineering: str,
) -> dict[str, tuple[int, int, int, int]]:
    """Require exact stage-zero regular blobs identical to HEAD, allowing unstaged edits."""
    prefix = PurePosixPath(root.relative_to(worktree).as_posix())
    refs = (f"{STATE_DIRECTORY}/{STATE_FILENAME}", product, engineering)
    paths = {prefix / ref for ref in refs}
    alias_error = "branch-migration-component-path-ambiguous"
    children = _component_path_children(paths, alias_error=alias_error)

    def read_tree(tree: str) -> str:
        result = _git(worktree, "--no-replace-objects", "ls-tree", "-z", tree)
        if result.returncode:
            raise LifecycleStateError("branch-migration-cannot-check-component-index")
        return result.stdout

    expected = _component_head_entries(
        head, children, read_tree=read_tree, alias_error=alias_error,
        entry_error="branch-migration-invalid-component-tree-entry",
    )
    index = _git(worktree, "--no-replace-objects", "ls-files", "--stage", "-z")
    if index.returncode:
        raise LifecycleStateError("branch-migration-cannot-check-component-index")

    observed = _component_index_entries(index.stdout, paths, children, alias_error=alias_error)
    if len(expected) != len(paths) or observed != expected:
        raise LifecycleStateError("branch-migration-component-files-must-be-tracked-and-unstaged")
    staged = _component_staged_diff(worktree, head, {path.as_posix() for path in paths})
    if staged == 1:
        raise LifecycleStateError("branch-migration-component-files-must-be-tracked-and-unstaged")
    if staged != 0:
        raise LifecycleStateError("branch-migration-cannot-check-component-index")

    for parent, names in children.items():
        for name in names.values():
            entry = _prose_entry(worktree / parent, name)
            is_required_type = stat.S_ISDIR if parent / name in children else stat.S_ISREG
            if entry is None or not is_required_type(entry.st_mode):
                raise LifecycleStateError("branch-migration-invalid-component-path")
    return {ref: _context_file_identity(root, ref) for ref in (product, engineering)}


def _require_git_repository(root: Path) -> None:
    result = _git(root, "rev-parse", "--is-inside-work-tree")
    if result.returncode != 0 or result.stdout.strip() != "true":
        raise LifecycleStateError("git-repository-required")


def _ensure_state_can_be_tracked(root: Path) -> None:
    """Fail early when a repository ignore rule would defeat cross-clone sync."""
    _require_git_repository(root)
    relative = f"{STATE_DIRECTORY}/{STATE_FILENAME}"
    ignored = _git(root, "check-ignore", "-q", "--", relative)
    if ignored.returncode == 0:
        raise LifecycleStateError("state-path-is-gitignored")
    if ignored.returncode != 1:
        raise LifecycleStateError("cannot-check-state-git-ignore")


def _state_git_status(root: Path) -> dict[str, bool]:
    relative = f"{STATE_DIRECTORY}/{STATE_FILENAME}"
    tracked_result = _git(root, "ls-files", "--error-unmatch", "--", relative)
    if tracked_result.returncode not in {0, 1}:
        raise LifecycleStateError("cannot-check-state-tracking")
    unmerged_result = _git(root, "ls-files", "-u", "--", relative)
    if unmerged_result.returncode != 0:
        raise LifecycleStateError("cannot-check-state-conflicts")
    staged_result = _git(root, "diff", "--cached", "--quiet", "--", relative)
    if staged_result.returncode not in {0, 1}:
        raise LifecycleStateError("cannot-check-staged-state")
    return {
        "tracked": tracked_result.returncode == 0,
        "unmerged": bool(unmerged_result.stdout.strip()),
        "staged": staged_result.returncode == 1,
    }


def _require_tracked_state(root: Path) -> None:
    state_git = _state_git_status(root)
    if state_git["unmerged"]:
        raise LifecycleStateError("state-has-unmerged-index-entries")
    if not state_git["tracked"]:
        raise LifecycleStateError("state-must-be-git-tracked-before-validation")


def _require_tracked_feature_contexts(
    root: Path, state: Mapping[str, object], feature: Mapping[str, object],
) -> None:
    requirements = state["requirements"]
    assert isinstance(requirements, Mapping)
    requirement = requirements[str(feature["requirement_id"])]
    assert isinstance(requirement, Mapping)
    refs = (
        (str(requirement["product_context_ref"]), "product-context"),
        (str(feature["engineering_context_ref"]), "engineering-context"),
    )
    for ref, label in refs:
        _require_context_file(root, ref, label=label)
        tracked = _git(root, "ls-files", "--error-unmatch", "--", ref)
        if tracked.returncode != 0:
            raise LifecycleStateError(f"context-must-be-git-tracked-before-validation:{ref}")
        unmerged = _git(root, "ls-files", "-u", "--", ref)
        if unmerged.returncode != 0:
            raise LifecycleStateError(f"cannot-check-context-conflicts:{ref}")
        if unmerged.stdout.strip():
            raise LifecycleStateError(f"context-has-unmerged-index-entries:{ref}")


def _reject_staged_state(root: Path) -> None:
    """Do not overwrite the index after a caller has started a handoff commit."""
    state_git = _state_git_status(root)
    if state_git["unmerged"]:
        raise LifecycleStateError("state-has-unmerged-index-entries")
    if state_git["staged"]:
        raise LifecycleStateError("state-is-staged-commit-or-unstage-before-update")


def _reject_installed_legacy_hooks(root: Path) -> None:
    """Refuse initialization while copied hooks from the removed runtime remain active."""
    hooks_result = _git(root, "rev-parse", "--git-path", "hooks")
    if hooks_result.returncode != 0 or not hooks_result.stdout.strip():
        raise LifecycleStateError("cannot-locate-git-hooks-directory")
    hooks_directory = Path(hooks_result.stdout.strip())
    if not hooks_directory.is_absolute():
        hooks_directory = root / hooks_directory
    markers = ("sdlc-pilot", "sdlc-guard", ".sdlc/STATE.md", ".sdlc-control/")
    installed: list[str] = []
    for name in ("pre-commit", "pre-push", "post-checkout", "sdlc-guard"):
        candidate = hooks_directory / name
        if not candidate.is_file():
            continue
        try:
            source = candidate.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise LifecycleStateError(f"cannot-read-git-hook:{name}") from exc
        if name == "sdlc-guard" or any(marker in source for marker in markers):
            installed.append(name)
    if installed:
        names = ",".join(installed)
        raise LifecycleStateError(
            f"unsupported-sdlc-hooks-installed:{names};remove-manually-from:{hooks_directory}",
        )


def _code_head(
    root: Path, state: Mapping[str, object], feature: Mapping[str, object],
) -> str:
    """Return HEAD when code is clean and lifecycle handoff files are tracked.

    ``.sdlc-v1`` is excluded from code cleanliness so validation evidence and
    progress can be committed after the implementation without invalidating
    the tested code tree.
    """
    _require_git_repository(root)
    _require_tracked_state(root)
    _require_tracked_feature_contexts(root, state, feature)
    dirty = _git(
        root,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
        "--",
        ".",
        f":(glob,exclude){STATE_DIRECTORY}/**",
    )
    if dirty.returncode != 0:
        raise LifecycleStateError("cannot-check-worktree-status")
    if dirty.stdout:
        raise LifecycleStateError("validation-and-release-require-clean-worktree")
    head = _git(root, "rev-parse", "--verify", "HEAD")
    if head.returncode != 0:
        raise LifecycleStateError("validation-and-release-require-head-commit")
    return head.stdout.strip()


def _implementation_unchanged(root: Path, validated_commit: str, current_head: str) -> bool:
    result = _git(
        root,
        "diff",
        "--quiet",
        validated_commit,
        current_head,
        "--",
        ".",
        f":(glob,exclude){STATE_DIRECTORY}/**",
    )
    if result.returncode not in {0, 1}:
        raise LifecycleStateError("cannot-compare-validation-implementation")
    return result.returncode == 0


@contextmanager
def _locked_state(root: Path) -> Iterator[tuple[dict[str, object], Path, tuple[int, int, int, int]]]:
    """Lock the current state inode; retry if another writer replaced it first."""
    path = _state_file(root, require_exists=True)
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    for _ in range(4):
        try:
            descriptor = os.open(path, flags)
        except OSError as exc:
            raise LifecycleStateError("cannot-open-state") from exc
        locked = False
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise LifecycleStateError("state-file-not-regular")
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            locked = True
            identity = _state_identity(path)
            if (info.st_dev, info.st_ino) != identity[:2]:
                continue
            state = _decode_state(_read_descriptor(descriptor))
            yield state, path, identity
            return
        finally:
            if locked:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)
    raise LifecycleStateError("state-changed-during-lock-acquisition")


def _sync_directory(directory: Path) -> None:
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    try:
        descriptor = os.open(directory, flags)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise LifecycleStateError("cannot-sync-state-directory") from exc


def _write_replacement(
    root: Path, path: Path, state: Mapping[str, object], *, expected_identity: tuple[int, int, int, int],
    before_replace: Callable[[], None] | None = None,
) -> None:
    """Atomically replace an unchanged state file while holding its advisory lock."""
    checked = _validate_state(state)
    if _state_identity(path) != expected_identity:
        raise LifecycleStateError("state-changed-before-write")
    try:
        descriptor, temporary_name = tempfile.mkstemp(prefix=".state-", suffix=".json", dir=path.parent)
    except OSError as exc:
        raise LifecycleStateError("cannot-create-state-temporary-file") from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(checked, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if before_replace is not None:
            before_replace()
        if _state_identity(path) != expected_identity:
            raise LifecycleStateError("state-changed-before-replace")
        os.replace(temporary_name, path)
        _sync_directory(path.parent)
    except OSError as exc:
        raise LifecycleStateError("cannot-write-state") from exc
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def _create_state(path: Path, state: Mapping[str, object]) -> None:
    checked = _validate_state(state)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags, 0o644)
    except FileExistsError as exc:
        raise LifecycleStateError("state-already-initialized") from exc
    except OSError as exc:
        raise LifecycleStateError("cannot-create-state") from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(checked, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise LifecycleStateError("cannot-write-state") from exc
    _sync_directory(path.parent)


def _initialize_locked(repo: str | os.PathLike[str] = ".", *, at: str | None = None) -> dict[str, object]:
    root = _repo_root(repo)
    _ensure_state_can_be_tracked(root)
    _reject_installed_legacy_hooks(root)
    _require_normal_layout(root, initializing=True)
    path = _state_file(root, require_exists=False)
    if path.exists():
        raise LifecycleStateError("state-already-initialized")
    path = _state_directory(root, create=True) / STATE_FILENAME
    if at is not None:
        _timestamp(at, label="state-initialized-at")
    state = _empty_state()
    _create_state(path, state)
    return status(root)


def initialize(repo: str | os.PathLike[str] = ".", *, at: str | None = None) -> dict[str, object]:
    root = _repo_root(repo)
    with _worktree_locks(root):
        return _initialize_locked(root, at=at)


def load(repo: str | os.PathLike[str] = ".") -> dict[str, object]:
    return deepcopy(_read_state(_repo_root(repo)))


def _mutate(
    repo: str | os.PathLike[str], operation: Callable[[dict[str, object], str], dict[str, object]], *, at: str | None,
) -> dict[str, object]:
    root = _repo_root(repo)
    with _worktree_locks(root):
        _require_normal_layout(root, initializing=False)
        _ensure_state_can_be_tracked(root)
        with _locked_state(root) as (state, path, identity):
            _reject_staged_state(root)
            timestamp = _timestamp(at, label="operation-at") if at is not None else _now()
            result = operation(state, timestamp)
            if result.get("state_changed") is False:
                return result
            _write_replacement(root, path, state, expected_identity=identity)
            return result


def _requirement(state: Mapping[str, object], requirement_id: str) -> dict[str, object]:
    requirements = state["requirements"]
    assert isinstance(requirements, dict)
    record = requirements.get(requirement_id)
    if not isinstance(record, dict):
        raise LifecycleStateError(f"requirement-not-found:{requirement_id}")
    return record


def _feature(state: Mapping[str, object], feature_id: str) -> dict[str, object]:
    features = state["features"]
    assert isinstance(features, dict)
    record = features.get(feature_id)
    if not isinstance(record, dict):
        raise LifecycleStateError(f"feature-not-found:{feature_id}")
    return record


def _set_acceptance_snapshot(record: dict[str, object], point: str, snapshot: Mapping[str, object]) -> None:
    acceptance = record.get("acceptance")
    if not isinstance(acceptance, dict):
        acceptance = {}
        record["acceptance"] = acceptance
    acceptance[point] = deepcopy(dict(snapshot))


def _clear_acceptance_snapshot(record: dict[str, object], *points: str) -> None:
    acceptance = record.get("acceptance")
    if not isinstance(acceptance, dict):
        return
    for point in points:
        acceptance.pop(point, None)


def _context_file_identity(root: Path, ref: str) -> tuple[int, int, int, int]:
    """Read-time identity of one context file, recorded for the later re-check."""
    path = _context_file_path(root, ref)
    try:
        info = os.stat(path, follow_symlinks=False)
    except FileNotFoundError as exc:
        raise LifecycleStateError(f"context-not-found:{ref}") from exc
    except OSError as exc:
        raise LifecycleStateError(f"cannot-confirm-context:{ref}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise LifecycleStateError(f"context-cannot-be-symlink:{ref}")
    if not stat.S_ISREG(info.st_mode):
        raise LifecycleStateError(f"context-not-regular:{ref}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _build_acceptance_snapshot(
    root: Path, refs: Sequence[str], *, at: str,
) -> tuple[dict[str, object], dict[str, str], dict[str, tuple[int, int, int, int]]]:
    ordered_refs = sorted(set(refs))
    if not ordered_refs:
        raise LifecycleStateError("acceptance-references-empty")
    documents: dict[str, object] = {}
    raw_digests: dict[str, str] = {}
    identities: dict[str, tuple[int, int, int, int]] = {}
    for ref in ordered_refs:
        identities[ref] = _context_file_identity(root, ref)
        raw = _read_context_bytes(root, ref)
        raw_digests[ref] = hashlib.sha256(raw).hexdigest()
        documents[ref] = _context_digest(raw, ref=ref)
    snapshot = {
        "algorithm": _SNAPSHOT_ALGORITHM,
        "normalization": _SNAPSHOT_NORMALIZATION,
        "at": at,
        "documents": documents,
    }
    return snapshot, raw_digests, identities


def _verify_snapshot_identity(
    root: Path,
    raw_digests: Mapping[str, str],
    identities: Mapping[str, tuple[int, int, int, int]],
) -> None:
    """Re-read every bound file once more before the caller replaces the state."""
    for ref, expected_raw_digest in raw_digests.items():
        raw = _read_context_bytes(root, ref)
        if hashlib.sha256(raw).hexdigest() != expected_raw_digest:
            raise LifecycleStateError(f"context-changed-during-snapshot:{ref}")
        if _context_file_identity(root, ref) != identities[ref]:
            raise LifecycleStateError(f"context-changed-during-snapshot:{ref}")


def capture_requirement(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str, title: str,
    description: str = "", domain: str = "general", priority: str = "P2",
    product_context_ref: str, depends_on: Sequence[str] = (), at: str | None = None,
) -> dict[str, object]:
    root = _repo_root(repo)
    requirement_id = _id(requirement_id, label="requirement-id")
    title = _text(title, label="requirement-title")
    description = _text(description, label="requirement-description", allow_empty=True)
    domain = _text(domain, label="requirement-domain")
    product_context_ref = _context_ref(
        product_context_ref, label="requirement-product-context-ref",
    )
    _require_context_file(root, product_context_ref, label="product-context")
    if priority not in _PRIORITIES:
        raise LifecycleStateError("invalid-requirement-priority")
    dependencies = [_id(item, label="requirement-depends-on-item") for item in depends_on]
    if len(set(dependencies)) != len(dependencies) or requirement_id in dependencies:
        raise LifecycleStateError("invalid-requirement-depends-on")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        requirements = state["requirements"]
        assert isinstance(requirements, dict)
        if requirement_id in requirements:
            raise LifecycleStateError(f"requirement-already-exists:{requirement_id}")
        missing = [item for item in dependencies if item not in requirements]
        if missing:
            raise LifecycleStateError("unknown-requirement-dependency:" + ",".join(sorted(missing)))
        record = {
            "id": requirement_id, "title": title, "description": description, "domain": domain,
            "priority": priority, "status": "captured", "depends_on": list(dependencies), "feature_id": None,
            "product_context_ref": product_context_ref,
            "created_at": timestamp, "updated_at": timestamp,
        }
        requirements[requirement_id] = record
        return {"operation": "capture-requirement", "requirement": deepcopy(record)}

    return _mutate(root, operation, at=at)


def revise_requirement(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str,
    title: str | None = None, description: str | None = None, domain: str | None = None,
    priority: str | None = None, product_context_ref: str | None = None,
    depends_on: Sequence[str] | None = None, at: str | None = None,
) -> dict[str, object]:
    """Revise an unbound captured requirement without rewriting state by hand."""
    root = _repo_root(repo)
    requirement_id = _id(requirement_id, label="requirement-id")
    if all(value is None for value in (
        title, description, domain, priority, product_context_ref, depends_on,
    )):
        raise LifecycleStateError("requirement-revision-has-no-changes")
    if title is not None:
        title = _text(title, label="requirement-title")
    if description is not None:
        description = _text(description, label="requirement-description", allow_empty=True)
    if domain is not None:
        domain = _text(domain, label="requirement-domain")
    if priority is not None and priority not in _PRIORITIES:
        raise LifecycleStateError("invalid-requirement-priority")
    if product_context_ref is not None:
        product_context_ref = _context_ref(
            product_context_ref, label="requirement-product-context-ref",
        )
        _require_context_file(root, product_context_ref, label="product-context")
    dependencies = None
    if depends_on is not None:
        dependencies = [_id(item, label="requirement-depends-on-item") for item in depends_on]
        if len(set(dependencies)) != len(dependencies) or requirement_id in dependencies:
            raise LifecycleStateError("invalid-requirement-depends-on")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        requirement = _requirement(state, requirement_id)
        if requirement["status"] != "captured" or requirement["feature_id"] is not None:
            raise LifecycleStateError(f"requirement-not-revisable:{requirement_id}")
        if dependencies is not None:
            requirements = state["requirements"]
            assert isinstance(requirements, dict)
            missing = [item for item in dependencies if item not in requirements]
            if missing:
                raise LifecycleStateError(
                    "unknown-requirement-dependency:" + ",".join(sorted(missing))
                )
            requirement["depends_on"] = list(dependencies)
        for field, value in (
            ("title", title), ("description", description), ("domain", domain),
            ("priority", priority), ("product_context_ref", product_context_ref),
        ):
            if value is not None:
                requirement[field] = value
        requirement["updated_at"] = timestamp
        return {"operation": "revise-requirement", "requirement": deepcopy(requirement)}

    return _mutate(root, operation, at=at)


def cancel_requirement(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str, reason: str,
    at: str | None = None,
) -> dict[str, object]:
    """Cancel an unbound backlog item while retaining its history and context."""
    requirement_id = _id(requirement_id, label="requirement-id")
    reason = _text(reason, label="requirement-cancellation-reason")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        requirement = _requirement(state, requirement_id)
        if requirement["status"] not in {"captured", "ready"} or requirement["feature_id"] is not None:
            raise LifecycleStateError(f"requirement-not-cancellable:{requirement_id}")
        requirements = state["requirements"]
        assert isinstance(requirements, dict)
        dependents = sorted(
            item_id for item_id, item in requirements.items()
            if item_id != requirement_id
            and isinstance(item, dict)
            and item["status"] != "cancelled"
            and requirement_id in item["depends_on"]
        )
        if dependents:
            raise LifecycleStateError(
                "requirement-has-active-dependents:" + ",".join(dependents)
            )
        requirement["status"] = "cancelled"
        requirement["updated_at"] = timestamp
        return {
            "operation": "cancel-requirement", "reason": reason,
            "requirement": deepcopy(requirement),
        }

    return _mutate(repo, operation, at=at)


def mark_requirement_ready(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str, at: str | None = None,
    refresh_acceptance: bool = False,
) -> dict[str, object]:
    root = _repo_root(repo)
    requirement_id = _id(requirement_id, label="requirement-id")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        requirement = _requirement(state, requirement_id)
        if refresh_acceptance:
            if requirement["status"] in {"released", "cancelled"}:
                raise LifecycleStateError(f"requirement-not-open-for-refresh:{requirement_id}")
            acceptance = requirement.get("acceptance")
            if not isinstance(acceptance, dict) or "spec_ready" not in acceptance:
                raise LifecycleStateError(f"acceptance-snapshot-missing:{requirement_id}/spec_ready")
        else:
            if requirement["status"] != "captured":
                raise LifecycleStateError(f"requirement-not-captured:{requirement_id}")
            unmet = [item for item in requirement["depends_on"] if _requirement(state, item)["status"] != "released"]
            if unmet:
                raise LifecycleStateError("requirement-dependencies-not-released:" + ",".join(sorted(unmet)))
        snapshot, raw_digests, identities = _build_acceptance_snapshot(
            root, [str(requirement["product_context_ref"])], at=timestamp,
        )
        if not refresh_acceptance:
            requirement["status"] = "ready"
        requirement["updated_at"] = timestamp
        _set_acceptance_snapshot(requirement, "spec_ready", snapshot)
        _verify_snapshot_identity(root, raw_digests, identities)
        return {"operation": "mark-requirement-ready", "requirement": deepcopy(requirement)}

    return _mutate(root, operation, at=at)


def start_feature(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str, feature_id: str, branch: str,
    engineering_context_ref: str, at: str | None = None, refresh_acceptance: bool = False,
) -> dict[str, object]:
    root = _repo_root(repo)
    requirement_id = _id(requirement_id, label="requirement-id")
    feature_id = _id(feature_id, label="feature-id")
    branch = _text(branch, label="feature-branch")
    engineering_context_ref = _context_ref(
        engineering_context_ref, label="feature-engineering-context-ref",
    )
    _require_context_file(root, engineering_context_ref, label="engineering-context")

    def feature_identity_matches(feature: Mapping[str, object]) -> bool:
        return (
            feature["requirement_id"] == requirement_id
            and feature["branch"] == branch
            and feature["engineering_context_ref"] == engineering_context_ref
        )

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        requirement = _requirement(state, requirement_id)
        features = state["features"]
        assert isinstance(features, dict)
        if refresh_acceptance:
            existing = features.get(feature_id)
            if not isinstance(existing, dict):
                raise LifecycleStateError(f"feature-not-found:{feature_id}")
            if existing["status"] in {"released", "cancelled"}:
                raise LifecycleStateError(f"feature-not-open-for-refresh:{feature_id}")
            if (
                not feature_identity_matches(existing)
                or requirement["feature_id"] != feature_id
            ):
                raise LifecycleStateError(f"feature-identity-mismatch:{feature_id}")
            acceptance = existing.get("acceptance")
            if not isinstance(acceptance, dict) or "plan" not in acceptance:
                raise LifecycleStateError(f"acceptance-snapshot-missing:{feature_id}/plan")
            feature = existing
            snapshot, raw_digests, identities = _build_acceptance_snapshot(
                root,
                sorted({str(requirement["product_context_ref"]), engineering_context_ref}),
                at=timestamp,
            )
            feature["updated_at"] = timestamp
            _set_acceptance_snapshot(feature, "plan", snapshot)
            _verify_snapshot_identity(root, raw_digests, identities)
            return {"operation": "start-feature", "feature": deepcopy(feature), "requirement": deepcopy(requirement)}
        if requirement["status"] != "ready" or requirement["feature_id"] is not None:
            raise LifecycleStateError(f"requirement-not-ready-for-feature:{requirement_id}")
        if feature_id in features:
            raise LifecycleStateError(f"feature-already-exists:{feature_id}")
        snapshot, raw_digests, identities = _build_acceptance_snapshot(
            root,
            sorted({str(requirement["product_context_ref"]), engineering_context_ref}),
            at=timestamp,
        )
        record = {
            "id": feature_id, "requirement_id": requirement_id, "branch": branch, "status": "planned", "tasks": {},
            "engineering_context_ref": engineering_context_ref,
            "validation": {"result": "pending", "command": None, "commit": None, "at": None},
            "review": {"decision": "pending", "by": None, "at": None},
            "release": {"status": "pending", "commit": None, "at": None},
            "created_at": timestamp, "updated_at": timestamp,
        }
        _set_acceptance_snapshot(record, "plan", snapshot)
        _verify_snapshot_identity(root, raw_digests, identities)
        features[feature_id] = record
        requirement["feature_id"] = feature_id
        requirement["status"] = "in_delivery"
        requirement["updated_at"] = timestamp
        return {"operation": "start-feature", "feature": deepcopy(record), "requirement": deepcopy(requirement)}

    return _mutate(root, operation, at=at)


def _migrate_feature_branch_locked(
    *,
    repo: str | os.PathLike[str] = ".",
    locked_root: Path,
    feature_id: str,
    expected_branch: str,
    branch: str,
    expected_head: str,
    reason: str,
    at: str | None = None,
) -> dict[str, object]:
    """Move one open Feature's branch registration to its current checkout.

    This does not checkout code, change delivery progress, or write engineering
    context. The caller records intent and recovery evidence in that context.
    """
    _reject_git_local_environment_for_branch_migration()
    supplied = Path(repo).absolute()
    root = locked_root
    if _repo_root(supplied) != root:
        raise LifecycleStateError("branch-migration-repository-root-mismatch")
    feature_id = _id(feature_id, label="feature-id")
    expected_branch = _text(expected_branch, label="expected-feature-branch")
    branch = _text(branch, label="feature-branch")
    expected_head = _text(expected_head, label="expected-feature-head")
    reason = _text(reason, label="feature-branch-migration-reason")
    _require_explicit_local_branch(root, branch)
    initial = _current_branch_migration_identity(root, branch=branch, expected_head=expected_head)
    worktree = Path(initial["repo_root"])
    directory = _migration_path_identity(supplied, root, worktree)

    def check_checkout() -> None:
        _reject_git_local_environment_for_branch_migration()
        identity = _current_branch_migration_identity(root, branch=branch, expected_head=expected_head)
        if identity != initial or _migration_path_identity(supplied, root, worktree) != directory:
            raise LifecycleStateError("branch-migration-identity-changed-during-operation")

    def check_layout() -> None:
        candidates, _, unmerged, failures = _discovery_candidates(worktree)
        root_scope = {"."} if root == worktree else set()
        failures.extend({"path": scope, "reason": "state-has-unmerged-index-entries"}
                        for scope in sorted(unmerged - root_scope))
        for scope in sorted(candidates - root_scope):
            try:
                component = _discovery_component(worktree, scope, git_root=worktree)
                _state_file(component, require_exists=True)
            except LifecycleStateError as exc:
                failures.append({"path": scope, "reason": str(exc)})
        if failures:
            raise LifecycleStateError("repository-layout-blocks-branch-migration", details={
                "root": str(worktree), "failures": failures,
                "hint": "Inspect state paths and resolve uncertain identities first.",
            })

    check_checkout()
    check_layout()
    _ensure_state_can_be_tracked(root)
    with _locked_state(root) as (state, path, identity):
        timestamp = _timestamp(at, label="operation-at") if at is not None else _now()
        check_checkout()
        feature = _feature(state, feature_id)
        if feature["status"] in {"released", "cancelled"}:
            raise LifecycleStateError(f"feature-not-open-for-branch-migration:{feature_id}")
        old_branch = str(feature["branch"])
        if old_branch != expected_branch:
            raise LifecycleStateError(f"feature-branch-does-not-match-expected:{feature_id}")
        if branch == old_branch:
            raise LifecycleStateError("feature-branch-migration-requires-new-branch")

        engineering_context_ref = _context_ref(
            str(feature["engineering_context_ref"]), label="feature-engineering-context-ref",
        )

        def check_files() -> dict[str, tuple[int, int, int, int]]:
            if root == worktree:
                _reject_staged_state(root)
                _require_context_file(root, engineering_context_ref, label="engineering-context")
                return {}
            requirement = _requirement(state, str(feature["requirement_id"]))
            product = str(requirement["product_context_ref"])
            return _component_migration_files(worktree, root, expected_head, product, engineering_context_ref)

        files = check_files()

        def before_replace() -> None:
            check_checkout()
            check_layout()
            if check_files() != files:
                raise LifecycleStateError("branch-migration-context-changed-during-operation")

        feature["branch"] = branch
        feature["updated_at"] = timestamp
        _write_replacement(root, path, state, expected_identity=identity, before_replace=before_replace)
        return {
            "operation": "migrate-feature-branch",
            "feature_id": feature_id,
            "feature": deepcopy(feature),
            "old_branch": old_branch,
            "new_branch": branch,
            "reason": reason,
            "head": initial["head"],
            "repo_root": initial["repo_root"],
            "at": timestamp,
            "engineering_context_ref": engineering_context_ref,
        }



def migrate_feature_branch(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, expected_branch: str,
    branch: str, expected_head: str, reason: str, at: str | None = None,
) -> dict[str, object]:
    supplied = Path(repo).absolute()
    root = _repo_root(supplied)
    with _worktree_locks(root):
        return _migrate_feature_branch_locked(
            repo=supplied, locked_root=root, feature_id=feature_id, expected_branch=expected_branch,
            branch=branch, expected_head=expected_head, reason=reason, at=at,
        )

def _import_check(condition: object, reason: str) -> None:
    if not condition:
        raise LifecycleStateError("import-feature-" + reason)


def _import_path(value: str) -> Path:
    path = Path(value).absolute()
    _import_check(str(Path(value)) == value and path.resolve() == path and ".." not in path.parts,
                  "noncanonical-path")
    return path


def _import_directory(path: Path) -> list[int]:
    info = path.lstat()
    _import_check(stat.S_ISDIR(info.st_mode) and path.resolve() == path, "unsafe-directory")
    # resolve() does not detect alternate case spellings on every filesystem.
    _import_check(path.name in os.listdir(path.parent), "directory-alias")
    return [info.st_dev, info.st_ino]


def _import_read(path: Path, *, links: int = 1) -> tuple[bytes, dict]:
    info = path.lstat()
    _import_check(stat.S_ISREG(info.st_mode) and info.st_nlink == links
                  and path.name in os.listdir(path.parent), "unsafe-file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        _import_check(os.path.samestat(info, os.fstat(descriptor)), "file-changed")
        raw = _read_descriptor(descriptor)
        after = path.lstat()
        _import_check(os.path.samestat(info, after) and info.st_ctime_ns == after.st_ctime_ns, "file-changed")
    finally:
        os.close(descriptor)
    return raw, {"dev": info.st_dev, "ino": info.st_ino, "mtime_ns": info.st_mtime_ns,
                 "birth_ns": getattr(info, "st_birthtime_ns", None), "mode": info.st_mode,
                 "sha256": hashlib.sha256(raw).hexdigest()}


def _verify_component_git_layout(top: Path, git_dir: Path, index: Path, common: Path) -> None:
    entry = top / ".git"
    error = "component-git-layout-invalid"
    try:
        if (git_dir.resolve(strict=True) != git_dir or not git_dir.is_dir()
                or common.resolve(strict=True) != common or not common.is_dir()
                or index != git_dir / "index" or not stat.S_ISREG(index.lstat().st_mode)):
            raise LifecycleStateError(error)
        if git_dir == common:
            if entry != git_dir:
                raise LifecycleStateError(error)
        else:
            if git_dir.parent != common / "worktrees":
                raise LifecycleStateError(error)
            # A copied checkout can still read the original Git metadata. Its backlink must name this worktree.
            backlink, _ = _import_read(git_dir / "gitdir")
            registered = (git_dir / backlink.decode().removesuffix("\n")).resolve()
            _import_read(entry)
            if registered != entry:
                raise LifecycleStateError(error)
    except (OSError, ValueError) as exc:
        raise LifecycleStateError(error) from exc


def _import_stage(path: Path, raw: bytes) -> dict:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    actual, identity = _import_read(path)
    _import_check(actual == raw, "stage-mismatch")
    return identity


def _import_git(root: Path, *args: str) -> str:
    result = _git(root, "--no-optional-locks", "--no-lazy-fetch", "--no-replace-objects",
                  "-c", "core.fsmonitor=false", *args)
    _import_check(result.returncode == 0, "git-query-failed")
    return result.stdout


def _import_disk_paths(root: Path, children: Mapping[PurePosixPath, dict[str, str]]) -> None:
    # A target parent may not exist yet. Walk only the selected paths that are present.
    directories = {PurePosixPath(".")}
    for parent, names in children.items():
        if parent not in directories:
            continue
        for name in os.listdir(root / parent):
            spelling = names.get(name.casefold())
            if spelling is None:
                continue
            path = parent / spelling
            is_directory = path in children
            _import_check(name == spelling, "directory-alias" if is_directory else "unsafe-file")
            if is_directory:
                _import_check(stat.S_ISDIR((root / path).lstat().st_mode), "unsafe-directory")
                directories.add(path)


def _import_checkout(root: Path, branch: str, head: str, refs: Mapping[str, str], *, source: bool) -> dict:
    # Verify the commit locally before the shared checkout check dereferences HEAD.
    _import_check(_import_git(root, "rev-parse", "--verify", "HEAD^{commit}").strip() == head, "head-mismatch")
    identity = _current_branch_migration_identity(root, branch=branch, expected_head=head)
    top = Path(identity["repo_root"])
    _import_check(top != root, "component-required")
    _migration_path_identity(root, root, top)
    common = Path(identity["common"])
    git_dir = Path(identity["git_dir"])
    # Even read-only Git commands refresh a shared index's timestamp when they load it.
    if any(name.startswith("sharedindex.") for name in os.listdir(git_dir)):
        raise LifecycleStateError("import-feature-split-index-unsupported", details={
            "path": str(git_dir),
            "hint": "Use worktrees with ordinary indexes and no sharedindex files in their Git directories.",
        })
    _import_check(not os.path.lexists(git_dir / "index.lock"), "index-busy")
    prefix = root.relative_to(top)
    components = [top / parent for parent in reversed(prefix.parents)] + [root]
    _import_check(not any(os.path.lexists(path / ".git") for path in components[1:]), "nested-git")
    directories = [*components, root / STATE_DIRECTORY, git_dir, common]
    identity.update(common=str(common), component=str(prefix),
                    directories=[_import_directory(path) for path in directories],
                    index_file=_import_read(git_dir / "index")[1])
    prefix_path = PurePosixPath(prefix.as_posix())
    state = prefix_path / STATE_DIRECTORY / STATE_FILENAME
    paths = {state, *(prefix_path / ref for ref in refs)}
    tree_conflict = "import-feature-tree-conflict"
    children = _component_path_children(paths, alias_error=tree_conflict)
    expected = _component_head_entries(
        head, children, read_tree=lambda tree: _import_git(top, "ls-tree", "-z", tree),
        alias_error=tree_conflict, entry_error=tree_conflict,
    )
    _import_check(source or all(item.endswith("\t" + state.as_posix()) for item in expected), "tree-conflict")
    index = _import_git(top, "ls-files", "--stage", "-z")
    observed = _component_index_entries(
        index, paths, children, alias_error="import-feature-index-conflict", include_parent_entries=True,
    )
    _import_check(any(item.endswith("\t" + state.as_posix()) for item in expected) and observed == expected,
                  "index-conflict")
    staged = _component_staged_diff(top, head, {path.as_posix() for path in paths}, git_options=("--no-lazy-fetch",))
    _import_check(staged == 0, "index-conflict")
    _import_disk_paths(top, children)
    return identity


class _FeatureImport:
    """One immutable receipt. Only the target state inode participates in lifecycle locking."""

    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.source = _import_path(args.source)
        self.target = _import_path(args.repo)
        self.directory = _import_path(args.receipt_dir)
        self.receipt = self.directory / "receipt.json"
        self.state = f"{STATE_DIRECTORY}/{STATE_FILENAME}"
        self.req = _id(args.requirement_id, label="requirement-id")
        self.feat = _id(args.feature_id, label="feature-id")
        _text(args.reason, label="reason")
        product = f"{STATE_DIRECTORY}/context/{self.req}.product.md"
        engineering = f"{STATE_DIRECTORY}/context/{self.feat}.engineering.md"
        checkpoint = f"{STATE_DIRECTORY}/checkpoints/{self.feat}.md"
        self.documents = {
            product: args.product_sha256,
            engineering: args.engineering_sha256,
            checkpoint: args.checkpoint_sha256,
        }
        self.staged_names = {
            self.state: STATE_FILENAME,
            product: "product.md",
            engineering: "engineering.md",
            checkpoint: "checkpoint.md",
        }
        paths = {PurePosixPath(ref) for ref in (self.state, *self.documents)}
        self.path_children = _component_path_children(paths, alias_error="import-feature-tree-conflict")

    def stage_path(self, ref: str) -> Path:
        return self.directory / self.staged_names[ref]

    def inputs(self) -> tuple[dict, dict]:
        a = self.args
        source = _import_checkout(self.source, a.source_branch, a.source_head, self.documents, source=True)
        target = _import_checkout(self.target, a.target_branch, a.target_head, self.documents, source=False)
        _import_check(source["common"] == target["common"] and source["component"] == target["component"]
                      and source["git_dir"] != target["git_dir"] and source["repo_root"] != target["repo_root"],
                      "unrelated-components")
        # Check real ancestors too, including case aliases on case-insensitive volumes.
        for root in (source["repo_root"], target["repo_root"], source["common"]):
            _import_check(not self.directory.is_relative_to(root)
                          and not any(path.samefile(root) for path in self.directory.parents), "receipt-in-worktree")
        parent = _import_directory(self.directory.parent)
        _import_check(parent[0] == (self.target / STATE_DIRECTORY).stat().st_dev, "receipt-device")
        files = {}
        data = {}
        for ref, digest in {self.state: a.source_state_sha256, **self.documents}.items():
            path = self.source / ref
            _import_directory(path.parent)
            data[ref], files[ref] = _import_read(path)
            _import_check(files[ref]["sha256"] == digest, "source-digest")
            data[ref].decode("utf-8")
        return {"parameters": {k: v for k, v in vars(a).items() if k != "resume"},
                "source": source, "target": target, "files": files, "receipt_parent": parent}, data

    def pair(self, data: dict) -> tuple[dict, dict]:
        state = _decode_state(data[self.state])
        req = _requirement(state, self.req)
        feat = _feature(state, self.feat)
        product, engineering, _ = self.documents
        _import_check(req["feature_id"] == self.feat and not req["depends_on"]
                      and req["product_context_ref"] == product and feat["engineering_context_ref"] == engineering
                      and feat["branch"] == self.args.source_branch and feat["status"] == "in_progress"
                      and feat["validation"]["result"] == feat["review"]["decision"] == feat["release"]["status"]
                      == "pending", "ineligible-pair")
        for record, point, paths in ((req, "spec_ready", {product}), (feat, "plan", {product, engineering})):
            snapshots = record.get("acceptance", {})
            _import_check(set(snapshots) == {point} and set(snapshots[point]["documents"]) == paths,
                          "invalid-approval-bindings")
        # Reject non-encodable strings even when JSON expressed them via escapes.
        json.dumps(state, ensure_ascii=False).encode("utf-8")
        return req, dict(feat, branch=self.args.target_branch)

    def merged(self, state: dict, pair: tuple[dict, dict]) -> bytes:
        merged = deepcopy(state)
        for collection, key, record in (("requirements", self.req, pair[0]), ("features", self.feat, pair[1])):
            _import_check(all(other.casefold() != key.casefold() for other in state[collection]), "id-conflict")
            merged[collection][key] = record
        reserved = {ref.casefold() for ref in self.documents}
        for collection, field in (("requirements", "product_context_ref"), ("features", "engineering_context_ref")):
            for existing in state[collection].values():
                refs = [existing[field]]
                for snapshot in existing.get("acceptance", {}).values():
                    refs.extend(snapshot["documents"])
                _import_check(not any(ref.casefold() in reserved for ref in refs), "reference-conflict")
        return (json.dumps(_validate_state(merged), indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()

    def check_directories(self) -> None:
        _import_disk_paths(self.target, self.path_children)
        for ref in self.documents:
            parent = (self.target / ref).parent
            if os.path.lexists(parent):
                _import_check(_import_directory(parent)[0] == self.directory.parent.stat().st_dev, "target-device")

    def prepare(self, inputs: dict, data: dict, before: dict, after: bytes) -> str:
        self.check_directories()
        for ref in self.documents:
            _import_check(not os.path.lexists(self.target / ref), "destination-exists")
        self.directory.mkdir(mode=0o700)
        _sync_directory(self.directory.parent)
        staged = {ref: _import_stage(self.stage_path(ref), raw)
                  for ref, raw in {**data, self.state: after}.items()}
        manifest = {"operation": "import-feature", "at": _now(), "uid": os.getuid(), "inputs": inputs,
                    "directory": _import_directory(self.directory), "before": before, "staged": staged}
        raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        identity = _import_stage(self.receipt, raw)
        _sync_directory(self.directory)
        return identity["sha256"]

    def inspect(self, inputs: dict, digest: str) -> dict:
        directory = _import_directory(self.directory)
        info = self.directory.stat()
        _import_check(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700, "unsafe-receipt")
        raw, identity = _import_read(self.receipt)
        _import_check(identity["sha256"] == digest, "receipt-digest")
        receipt = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
        _import_check(receipt["operation"] == "import-feature" and receipt["uid"] == os.getuid()
                      and receipt["directory"] == directory and receipt["inputs"] == inputs, "receipt-mismatch")
        self.check_directories()
        allowed = {self.receipt.name, *self.staged_names.values()}
        _import_check(set(os.listdir(self.directory)) <= allowed, "foreign-receipt-files")
        return receipt

    def check_files(self, receipt: dict, *, complete: bool) -> None:
        self.check_directories()
        unpublished = False
        for ref, digest in self.documents.items():
            dest = self.target / ref
            stage = self.stage_path(ref)
            existing = [path for path in (dest, stage) if os.path.lexists(path)]
            _import_check(existing and (not complete or existing == [dest]), "incomplete-documents")
            _import_check(not unpublished or existing == [stage], "invalid-publication-order")
            unpublished = stage in existing
            for path in existing:
                _, identity = _import_read(path, links=len(existing))
                _import_check(identity == receipt["staged"][ref] and identity["sha256"] == digest,
                              "document-replaced")

    def publish(self, receipt: dict) -> None:
        for ref in self.documents:
            self.check_files(receipt, complete=False)
            dest = self.target / ref
            stage = self.stage_path(ref)
            if not os.path.lexists(dest):
                dest.parent.mkdir(mode=0o700, exist_ok=True)
                self.check_directories()
                _sync_directory(dest.parent.parent)
                os.link(stage, dest, follow_symlinks=False)
            _sync_directory(dest.parent)
            # A crash between link and unlink leaves two provably identical names.
            if os.path.lexists(stage):
                self.check_files(receipt, complete=False)
                stage.unlink()
                _sync_directory(self.directory)

    def run(self) -> dict:
        _reject_git_local_environment_for_branch_migration()
        inputs, data = self.inputs()
        pair = self.pair(data)
        _, observed = _import_read(self.target / self.state)
        digest = self.args.resume
        with _locked_state(self.target) as (state, path, locked):
            _import_check(self.inputs()[0] == inputs and _import_read(path)[1] == observed
                          and _state_identity(path) == locked, "changed-under-lock")
            before = observed["sha256"] == self.args.target_state_sha256
            if digest is None:
                _import_check(before, "target-digest")
                digest = self.prepare(inputs, data, observed, self.merged(state, pair))
            receipt = self.inspect(inputs, digest)
            stage = self.stage_path(self.state)
            after = receipt["staged"][self.state]
            if before:
                expected = self.merged(state, pair)
                _import_check(observed == receipt["before"] and _import_read(stage) == (expected, after),
                              "preimage-mismatch")
                if self.args.resume is not None:
                    # The receipt can be readable even if prepare's final sync failed.
                    _sync_directory(self.directory)
                self.publish(receipt)
                _import_check(self.inputs()[0] == inputs and self.inspect(inputs, digest) == receipt,
                              "changed-before-replace")
                self.check_files(receipt, complete=True)
                _import_check(_import_read(stage) == (expected, after) and _import_read(path)[1] == observed
                              and _state_identity(path) == locked, "state-replaced")
                os.replace(stage, path)
            # Resume may have found the postimage before either rename sync completed.
            _sync_directory(path.parent)
            _sync_directory(self.directory)
            self.check_files(receipt, complete=True)
            actual, identity = _import_read(path)
            committed = _decode_state(actual)
            _import_check((_requirement(committed, self.req), _feature(committed, self.feat)) == pair,
                          "pair-mismatch")
            _import_check(not os.path.lexists(stage) and identity == after, "postimage-mismatch")
            return {"operation": "import-feature", "receipt": str(self.receipt), "receipt_sha256": digest,
                    "state_sha256": after["sha256"], "confirmed_only": not before}


def _import_feature(args: argparse.Namespace) -> dict:
    try:
        with _worktree_locks(_repo_root(args.repo), _repo_root(args.source)):
            return _FeatureImport(args).run()
    except (OSError, ValueError, RecursionError, KeyError, TypeError) as exc:
        raise LifecycleStateError("import-feature-check-files-and-receipt") from exc


def add_task(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, task_id: str, title: str,
    depends_on: Sequence[str] = (), at: str | None = None,
) -> dict[str, object]:
    feature_id = _id(feature_id, label="feature-id")
    task_id = _id(task_id, label="task-id")
    title = _text(title, label="task-title")
    dependencies = [_id(item, label="task-depends-on-item") for item in depends_on]
    if len(set(dependencies)) != len(dependencies) or task_id in dependencies:
        raise LifecycleStateError("invalid-task-depends-on")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        if feature["status"] not in {"planned", "in_progress"}:
            raise LifecycleStateError(f"feature-not-open-for-task:{feature_id}")
        tasks = feature["tasks"]
        assert isinstance(tasks, dict)
        if task_id in tasks:
            raise LifecycleStateError(f"task-already-exists:{feature_id}/{task_id}")
        missing = [item for item in dependencies if item not in tasks]
        if missing:
            raise LifecycleStateError("unknown-task-dependency:" + feature_id + "/" + ",".join(sorted(missing)))
        cancelled = [item for item in dependencies if tasks[item]["status"] == "cancelled"]
        if cancelled:
            raise LifecycleStateError("cancelled-task-dependency:" + feature_id + "/" + ",".join(sorted(cancelled)))
        record = {"id": task_id, "title": title, "status": "todo", "depends_on": list(dependencies), "updated_at": timestamp}
        tasks[task_id] = record
        feature["updated_at"] = timestamp
        return {"operation": "add-task", "task": deepcopy(record), "feature_id": feature_id}

    return _mutate(repo, operation, at=at)


def _reset_delivery_checks(feature: dict[str, object]) -> None:
    feature["validation"] = {"result": "pending", "command": None, "commit": None, "at": None}
    feature["review"] = {"decision": "pending", "by": None, "at": None}
    feature["release"] = {"status": "pending", "commit": None, "at": None}
    # The pass records these snapshots attest are revoked with the checks.
    _clear_acceptance_snapshot(feature, "validation", "review")


def _task_ancestors(tasks: Mapping[str, object], task_id: str) -> list[str]:
    """Every task the given task transitively depends on."""
    ancestors: set[str] = set()
    stack = [str(dependency) for dependency in tasks[task_id]["depends_on"]]
    while stack:
        node = stack.pop()
        if node in ancestors:
            continue
        ancestors.add(node)
        stack.extend(str(item) for item in tasks[node]["depends_on"])
    return sorted(ancestors)


def _downstream_closure(tasks: Mapping[str, object], task_id: str) -> list[str]:
    """Every task that transitively depends on the given task."""
    dependents: dict[str, list[str]] = {item: [] for item in tasks}
    for item, task in tasks.items():
        for dependency in task["depends_on"]:
            dependents[str(dependency)].append(item)
    downstream: set[str] = set()
    stack = list(dependents[task_id])
    while stack:
        node = stack.pop()
        if node in downstream:
            continue
        downstream.add(node)
        stack.extend(dependents[node])
    return sorted(downstream)


def _unmet_task_dependencies(task: Mapping[str, object], tasks: Mapping[str, object]) -> list[str]:
    """Direct and transitive prerequisites that are not done.

    A task may only start or finish when every prerequisite on the whole path is
    done. Checking only direct prerequisites lets a finished intermediate node
    hide an unfinished ancestor.
    """
    unmet: list[str] = []
    for ancestor in _task_ancestors(tasks, str(task["id"])):
        ancestor_task = tasks[ancestor]
        assert isinstance(ancestor_task, Mapping)
        if ancestor_task["status"] != "done":
            unmet.append(ancestor)
    return sorted(unmet)


def _stale_completed_tasks(tasks: Mapping[str, object]) -> list[str]:
    """Finished tasks whose transitive prerequisites are not all done."""
    stale: list[str] = []
    for task_id in sorted(tasks):
        task = tasks[task_id]
        assert isinstance(task, Mapping)
        if task["status"] != "done":
            continue
        if _unmet_task_dependencies(task, tasks):
            stale.append(task_id)
    return stale


def _available_task_transitions(
    feature: Mapping[str, object], task: Mapping[str, object], tasks: Mapping[str, object],
) -> list[str]:
    if feature["status"] in {"released", "cancelled"}:
        return []

    current_status = str(task["status"])
    available = set(_TASK_TRANSITIONS[current_status])
    if _unmet_task_dependencies(task, tasks):
        available.difference_update({"in_progress", "done"})
    if current_status in {"done", "in_progress"} and any(
        tasks[item]["status"] == "in_progress" for item in _downstream_closure(tasks, str(task["id"]))
    ):
        available.difference_update({"todo", "done"})
    return sorted(available)


def _task_status_rejection(
    code: str,
    *,
    feature_id: str,
    task_id: str,
    current_status: str | None,
    requested_status: str,
    allowed_next: list[str],
    message: str,
    hint: str,
    effect: str,
    feature_status: str | None = None,
    unmet_dependencies: list[str] | None = None,
    in_flight_downstream: list[str] | None = None,
) -> LifecycleStateError:
    details: dict[str, object] = {
        "message": message,
        "hint": hint,
        "effect": effect,
        "operation": "set-task-status",
        "feature_id": feature_id,
        "task_id": task_id,
        "current_status": current_status,
        "requested_status": requested_status,
        "allowed_next": allowed_next,
        "state_changed": False,
    }
    if feature_status is not None:
        details["feature_status"] = feature_status
    if unmet_dependencies:
        details["unmet_dependencies"] = unmet_dependencies
    if in_flight_downstream:
        details["in_flight_downstream"] = in_flight_downstream
    return LifecycleStateError(code, details=details)


def _unknown_task_status_details(
    *, feature_id: str, task_id: str, requested_status: str,
) -> dict[str, object]:
    return {
        "message": "无法确认 Task 状态写入是否完成。",
        "hint": "先运行 feature-projection 和 next 只读查询当前状态，再决定是否继续操作。",
        "effect": "本次操作的写入结果未知；不要根据退出码或错误名称推断状态未变化。",
        "operation": "set-task-status",
        "feature_id": feature_id,
        "task_id": task_id,
        "current_status": None,
        "requested_status": requested_status,
        "allowed_next": None,
        "state_changed": "unknown",
    }


def _cascade_invalidated_downstream(
    feature: Mapping[str, object], tasks: dict[str, object], task_id: str, timestamp: str,
    *, current_status: str, requested_status: str,
) -> list[str]:
    """Withdraw finished downstream work that the current transition invalidates.

    Reopening a task, or finishing a task whose ancestor was reopened, makes the
    finished downstream results unproven. Those tasks return to ``todo`` so their
    evidence is reviewed again. A downstream task that still has a writer is never
    cancelled or rewritten silently: the caller must hand the write right back
    first.
    """
    downstream = _downstream_closure(tasks, task_id)
    in_flight = [item for item in downstream if tasks[item]["status"] == "in_progress"]
    if in_flight:
        raise _task_status_rejection(
            "task-dependency-handover-required:" + feature["id"] + "/" + ",".join(in_flight),
            feature_id=str(feature["id"]),
            task_id=task_id,
            current_status=current_status,
            requested_status=requested_status,
            allowed_next=_available_task_transitions(feature, tasks[task_id], tasks),
            message="下游 Task 仍有执行者写权，本次转换被拒绝。",
            hint=(
                "先让下列下游 Task 交还写权（set-task-status --status todo），"
                "再重新执行本次转换；不得用取消代替交还。"
            ),
            effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
            feature_status=str(feature["status"]),
            in_flight_downstream=in_flight,
        )
    withdrawn: list[str] = []
    for item in downstream:
        if tasks[item]["status"] == "done":
            tasks[item]["status"] = "todo"
            tasks[item]["updated_at"] = timestamp
            withdrawn.append(item)
    return withdrawn


def set_task_status(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, task_id: str, status: str,
    at: str | None = None,
) -> dict[str, object]:
    feature_id = _id(feature_id, label="feature-id")
    task_id = _id(task_id, label="task-id")
    if status not in _TASK_STATUSES:
        raise LifecycleStateError("invalid-task-status")

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        tasks = feature["tasks"]
        assert isinstance(tasks, dict)
        task = tasks.get(task_id)
        current_status = str(task["status"]) if isinstance(task, dict) else None
        if feature["status"] in {"released", "cancelled"}:
            raise _task_status_rejection(
                f"feature-not-open-for-task:{feature_id}",
                feature_id=feature_id,
                task_id=task_id,
                current_status=current_status,
                requested_status=status,
                allowed_next=[],
                message="Feature 已关闭，不能修改其中的 Task。",
                hint="先运行 feature-projection 和 next 只读确认历史状态与后续工作。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                feature_status=str(feature["status"]),
            )
        if not isinstance(task, dict):
            raise LifecycleStateError(f"task-not-found:{feature_id}/{task_id}")
        old_status = str(task["status"])
        if status != old_status and status not in _TASK_TRANSITIONS[old_status]:
            reopens_completed_task = old_status == "done" and status == "in_progress"
            hint = "请从 allowed_next 选择下一状态；必要时先读取 feature-projection 和 next。"
            effect = "本次拒绝未写入状态，对现有状态和交付检查无影响。"
            if reopens_completed_task:
                hint = "请先将 Task 从 done 转为 todo，读取 next 并确认依赖完成后，才能转为 in_progress。"
                effect = (
                    "本次拒绝未写入状态。若改为 done → todo，会清除该 Feature 的 validation、review "
                    "和 release 记录，之后需重新完成交付检查。"
                )
            raise _task_status_rejection(
                f"invalid-task-transition:{old_status}->{status}",
                feature_id=feature_id,
                task_id=task_id,
                current_status=old_status,
                requested_status=status,
                allowed_next=_available_task_transitions(feature, task, tasks),
                message="任务状态转换不被允许。",
                hint=hint,
                effect=effect,
                feature_status=str(feature["status"]),
            )
        if status in {"in_progress", "done"}:
            unmet = _unmet_task_dependencies(task, tasks)
            if unmet:
                raise _task_status_rejection(
                    "task-dependencies-not-done:" + feature_id + "/" + ",".join(unmet),
                    feature_id=feature_id,
                    task_id=task_id,
                    current_status=old_status,
                    requested_status=status,
                    allowed_next=_available_task_transitions(feature, task, tasks),
                    message="任务依赖尚未完成。",
                    hint="先完成 unmet_dependencies 中的 Task，读取 next 后再启动或完成当前 Task。",
                    effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                    feature_status=str(feature["status"]),
                    unmet_dependencies=unmet,
                )
        if status == old_status:
            return {"operation": "set-task-status", "idempotent": True, "task": deepcopy(task), "feature_id": feature_id}
        withdrawn: list[str] = []
        # Completing a prerequisite in an old inconsistent graph must not
        # silently restore trust in downstream evidence.
        if status == "done" or (status == "todo" and old_status in {"done", "in_progress"}):
            withdrawn = _cascade_invalidated_downstream(
                feature, tasks, task_id, timestamp,
                current_status=old_status, requested_status=status,
            )
        task["status"] = status
        task["updated_at"] = timestamp
        if status != "done" or old_status == "done" or withdrawn:
            _reset_delivery_checks(feature)
        feature["status"] = "in_progress"
        feature["updated_at"] = timestamp
        requirement = _requirement(state, str(feature["requirement_id"]))
        requirement["status"] = "in_delivery"
        requirement["updated_at"] = timestamp
        return {
            "operation": "set-task-status", "idempotent": False, "task": deepcopy(task),
            "feature_id": feature_id, "withdrawn_downstream": withdrawn,
        }

    return _mutate(repo, operation, at=at)


def _unknown_dependency_revision_details(
    *, feature_id: str, task_id: str,
) -> dict[str, object]:
    return {
        "message": "无法确认 Task 依赖变更的写入是否完成。",
        "hint": "先运行 feature-projection 和 next 只读查询当前状态，再决定是否重新预览和重试。",
        "effect": "本次操作的写入结果未知；不要根据退出码或错误名称推断状态未变化。",
        "operation": "revise-task-dependencies",
        "feature_id": feature_id,
        "task_id": task_id,
        "state_changed": "unknown",
    }


def _dependency_revision_rejection(
    code: str, *, feature_id: str, task_id: str, message: str, hint: str, effect: str,
    impact: Mapping[str, object] | None = None, **extra: object,
) -> LifecycleStateError:
    details: dict[str, object] = {
        "message": message,
        "hint": hint,
        "effect": effect,
        "operation": "revise-task-dependencies",
        "feature_id": feature_id,
        "task_id": task_id,
        "state_changed": False,
    }
    if impact is not None:
        details["impact"] = dict(impact)
    details.update(extra)
    return LifecycleStateError(code, details=details)


def _dependency_revision_token(
    feature: Mapping[str, object], task_id: str, proposed: Sequence[str],
) -> str:
    """Bind the full visible Feature snapshot, target and proposed set."""
    payload = {"feature": feature, "target_task_id": task_id, "proposed_depends_on": sorted(proposed)}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _dependency_revision_impact(
    feature: Mapping[str, object], task_id: str, proposed: Sequence[str],
) -> dict[str, object]:
    """List the downstream work a dependency revision reaches."""
    tasks = feature["tasks"]
    assert isinstance(tasks, Mapping)
    current = [str(item) for item in tasks[task_id]["depends_on"]]
    proposed_list = [str(item) for item in proposed]
    equivalent = set(current) == set(proposed_list)
    # Replacing incoming edges cannot change the target's descendants in a DAG.
    affected = _downstream_closure(tasks, task_id)
    direct = sorted(item for item in tasks if task_id in tasks[item]["depends_on"])
    indirect = sorted(set(affected) - set(direct))
    in_flight = [item for item in affected if tasks[item]["status"] == "in_progress"]
    needs_reconfirmation = [] if equivalent else [
        item for item in affected if tasks[item]["status"] == "done"
    ]
    steps: list[str] = []
    if in_flight:
        steps.append(
            "先让下列下游 Task 交还写权，再重新预览：" + ",".join(in_flight)
        )
    if needs_reconfirmation:
        steps.append(
            "下列已完成下游 Task 将退回 todo，需重新确认后才能再次完成：" + ",".join(needs_reconfirmation)
        )
    if equivalent:
        steps.append("本次依赖集合与当前一致，不会改变任何 Task 状态或交付检查。")
    else:
        steps.append(
            "应用变更：revise-task-dependencies --feature-id " + str(feature["id"])
            + " --task-id " + task_id + " --depends-on " + (",".join(proposed_list) or '""')
            + " --expect <preview-id> --reason <理由>"
        )
    steps.append("变更后读回 feature-projection，确认依赖集合与下游 Task 状态。")
    return {
        "current_depends_on": current,
        "proposed_depends_on": proposed_list,
        "equivalent": equivalent,
        "direct_downstream": direct,
        "indirect_downstream": indirect,
        "in_flight": in_flight,
        "needs_reconfirmation": needs_reconfirmation,
        "unaffected_tasks": sorted(set(tasks) - {task_id} - set(affected)),
        "steps": steps,
    }


def revise_task_dependencies(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, task_id: str,
    depends_on: Sequence[str] | None = None, dry_run: bool = False,
    expect: str | None = None, reason: str | None = None, at: str | None = None,
) -> dict[str, object]:
    """Preview or apply one task's dependency set inside its own Feature.

    ``--depends-on`` always carries the complete replacement set. The dry run
    writes nothing and returns a preview identifier; the apply repeats the same
    checks under the write lock and only proceeds while the preview still holds.
    """
    try:
        feature_id = _id(feature_id, label="feature-id")
        task_id = _id(task_id, label="task-id")
        if depends_on is None or isinstance(depends_on, (str, bytes)):
            raise LifecycleStateError("task-dependency-revision-requires-dependency-set")
        proposed = [_id(item, label="task-depends-on-item") for item in depends_on]
        if len(set(proposed)) != len(proposed):
            raise LifecycleStateError("duplicate-task-depends-on")
        if task_id in proposed:
            raise LifecycleStateError("invalid-task-depends-on")
        if dry_run:
            if expect is not None or reason is not None:
                raise LifecycleStateError("task-dependency-preview-accepts-no-expect-or-reason")
        else:
            if expect is None:
                raise LifecycleStateError("task-dependency-revision-requires-expect")
            expect = _text(expect, label="task-dependency-expect")
            if reason is None:
                raise LifecycleStateError("task-dependency-revision-requires-reason")
            reason = _text(reason, label="task-dependency-revision-reason")
    except LifecycleStateError as exc:
        raise _dependency_revision_rejection(
            str(exc), feature_id=feature_id, task_id=task_id,
            message="调整依赖的参数不完整或无效。",
            hint='检查 ID、完整依赖集合和预览参数。清空时显式传 --depends-on ""。',
            effect="参数检查未通过，未写入状态。",
        ) from exc

    def evaluate(state: Mapping[str, object]) -> tuple[dict[str, object], dict[str, object], str]:
        features = state["features"]
        assert isinstance(features, dict)
        feature = features.get(feature_id)
        if not isinstance(feature, dict):
            raise _dependency_revision_rejection(
                f"feature-not-found:{feature_id}", feature_id=feature_id, task_id=task_id,
                message="目标 Feature 不存在。",
                hint="先用 discover 或 feature-projection 核对完整 Feature ID。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
            )
        # Check the preview before giving advice about a graph or writer
        # the caller has not seen. Apply evaluates under the state lock.
        preview_id = _dependency_revision_token(feature, task_id, proposed)
        if not dry_run and preview_id != expect:
            raise _dependency_revision_rejection(
                "task-dependency-preview-expired", feature_id=feature_id, task_id=task_id,
                message="预览标识已过期，或与本次请求的目标和依赖集合不匹配。",
                hint="重新运行 --dry-run 预览，并用新的 --expect 标识再次应用。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
            )
        if feature["status"] not in {"planned", "in_progress"}:
            raise _dependency_revision_rejection(
                f"feature-not-open-for-task-dependency-revision:{feature_id}",
                feature_id=feature_id, task_id=task_id,
                message="Feature 已关闭，不能修改其中的 Task 依赖。",
                hint="先运行 feature-projection 和 next 只读确认历史状态与后续工作。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                feature_status=str(feature["status"]),
            )
        tasks = feature["tasks"]
        assert isinstance(tasks, dict)
        task = tasks.get(task_id)
        if not isinstance(task, dict):
            raise _dependency_revision_rejection(
                f"task-not-found:{feature_id}/{task_id}", feature_id=feature_id, task_id=task_id,
                message="目标 Task 不存在。",
                hint="先用 feature-projection 核对本 Feature 内的完整 Task ID。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
            )
        missing = [item for item in proposed if item not in tasks]
        if missing:
            raise _dependency_revision_rejection(
                "unknown-task-dependency:" + feature_id + "/" + ",".join(sorted(missing)),
                feature_id=feature_id, task_id=task_id,
                message="依赖引用了本 Feature 中不存在的 Task。",
                hint="依赖只能引用同一 Feature 内已存在且未取消的其他 Task。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                unknown_dependencies=sorted(missing),
            )
        cancelled = [item for item in proposed if tasks[item]["status"] == "cancelled"]
        if cancelled:
            raise _dependency_revision_rejection(
                "cancelled-task-dependency:" + feature_id + "/" + ",".join(sorted(cancelled)),
                feature_id=feature_id, task_id=task_id,
                message="依赖引用了已取消的 Task。",
                hint="已取消的 Task 不能恢复，也不能充当前置依赖。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                cancelled_dependencies=sorted(cancelled),
            )
        graph = {item: task_record["depends_on"] for item, task_record in tasks.items()}
        graph[task_id] = proposed
        cycle = _cycle(graph)
        if cycle:
            raise _dependency_revision_rejection(
                "task-dependency-cycle:" + feature_id + "/" + "->".join(cycle),
                feature_id=feature_id, task_id=task_id,
                message="本次依赖集合会形成环。",
                hint="依赖必须是本 Feature 内的有向无环关系；自依赖和环都被拒绝。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                cycle=list(cycle),
            )
        impact = _dependency_revision_impact(feature, task_id, proposed)
        current_status = str(task["status"])
        if current_status == "done":
            raise _dependency_revision_rejection(
                f"task-dependency-revision-requires-reopen:{feature_id}/{task_id}",
                feature_id=feature_id, task_id=task_id,
                message="目标 Task 已完成，先重开再调整依赖。",
                hint=(
                    "先执行 set-task-status --status todo 重开该 Task；重开会同时把受影响的"
                    "已完成下游退回 todo，随后重新预览。"
                ),
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                impact=impact, current_status=current_status,
            )
        if current_status == "in_progress":
            raise _dependency_revision_rejection(
                f"task-dependency-revision-requires-handover:{feature_id}/{task_id}",
                feature_id=feature_id, task_id=task_id,
                message="目标 Task 仍在执行中，先交还写权再调整依赖。",
                hint="先让该 Task 的执行者交还写权（set-task-status --status todo），再重新预览。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                impact=impact, current_status=current_status,
            )
        if current_status == "cancelled":
            raise _dependency_revision_rejection(
                f"task-dependency-revision-target-cancelled:{feature_id}/{task_id}",
                feature_id=feature_id, task_id=task_id,
                message="目标 Task 已取消，不能恢复也不能调整依赖。",
                hint="已取消的 Task 不能恢复，也不能充当前置依赖。",
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                impact=impact, current_status=current_status,
            )
        if impact["in_flight"]:
            raise _dependency_revision_rejection(
                "task-dependency-revision-has-in-flight-downstream:"
                + feature_id + "/" + ",".join(impact["in_flight"]),
                feature_id=feature_id, task_id=task_id,
                message="下游 Task 仍有执行者写权，本次变更被拒绝。",
                hint=(
                    "先让下列下游 Task 交还写权（set-task-status --status todo），"
                    "再重新预览；不得用取消代替交还。"
                ),
                effect="本次拒绝未写入状态，对现有状态和交付检查无影响。",
                impact=impact, in_flight_downstream=list(impact["in_flight"]),
            )
        return feature, impact, preview_id

    write_requested = False

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        nonlocal write_requested
        feature, impact, preview_id = evaluate(state)
        tasks = feature["tasks"]
        assert isinstance(tasks, dict)
        task = tasks[task_id]
        if impact["equivalent"]:
            return {
                "operation": "revise-task-dependencies",
                "dry_run": False,
                "feature_id": feature_id,
                "task_id": task_id,
                "preview_id": preview_id,
                "reason": reason,
                "impact": impact,
                "withdrawn_downstream": [],
                "equivalent": True,
                "state_changed": False,
            }
        withdrawn: list[str] = []
        for item in impact["needs_reconfirmation"]:
            tasks[item]["status"] = "todo"
            tasks[item]["updated_at"] = timestamp
            withdrawn.append(item)
        write_requested = True
        task["depends_on"] = list(proposed)
        task["updated_at"] = timestamp
        if withdrawn:
            _reset_delivery_checks(feature)
        feature["updated_at"] = timestamp
        requirement = _requirement(state, str(feature["requirement_id"]))
        requirement["status"] = "in_delivery"
        requirement["updated_at"] = timestamp
        return {
            "operation": "revise-task-dependencies",
            "dry_run": False,
            "feature_id": feature_id,
            "task_id": task_id,
            "preview_id": preview_id,
            "reason": reason,
            "impact": impact,
            "withdrawn_downstream": withdrawn,
            "equivalent": False,
            "state_changed": True,
            "task": deepcopy(task),
        }

    try:
        if dry_run:
            _, impact, preview_id = evaluate(load(repo))
            return {
                "operation": "revise-task-dependencies",
                "dry_run": True,
                "feature_id": feature_id,
                "task_id": task_id,
                "preview_id": preview_id,
                "impact": impact,
                "state_changed": False,
            }
        return _mutate(repo, operation, at=at)
    except (LifecycleStateError, OSError) as exc:
        code = str(exc) if isinstance(exc, LifecycleStateError) else "state-io-error"
        details = exc.details if isinstance(exc, LifecycleStateError) else None
        if details and details.get("operation") == "revise-task-dependencies":
            raise
        # Both identity checks run before os.replace. Another writer may
        # have changed the file, but this operation did not replace it.
        rejected_before_replace = code in {
            "state-changed-before-write", "cannot-create-state-temporary-file", "state-changed-before-replace",
        }
        if write_requested and not rejected_before_replace:
            recovery = _unknown_dependency_revision_details(feature_id=feature_id, task_id=task_id)
            raise LifecycleStateError(code, details={**(details or {}), **recovery}) from exc
        rejection = _dependency_revision_rejection(
            code, feature_id=feature_id, task_id=task_id,
            message="未能读取或准备更新 Task 依赖。",
            hint="核对工作树、状态文件和写入条件后重新预览。",
            effect="未写入状态。",
        )
        raise LifecycleStateError(code, details={**rejection.details, **(details or {})}) from exc


def _require_completed_tasks(feature: Mapping[str, object]) -> None:
    tasks = feature["tasks"]
    assert isinstance(tasks, dict)
    active = [task for task in tasks.values() if task["status"] != "cancelled"]
    if not active or any(task["status"] != "done" for task in active):
        raise LifecycleStateError(f"feature-has-incomplete-active-tasks:{feature['id']}")
    stale = _stale_completed_tasks(tasks)
    if stale:
        raise LifecycleStateError(f"feature-has-stale-task-completions:{feature['id']}/" + ",".join(stale))


def record_validation(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, result: str, command: str | None = None,
    commit: str | None = None, at: str | None = None,
) -> dict[str, object]:
    feature_id = _id(feature_id, label="feature-id")
    if result not in {"pass", "fail"}:
        raise LifecycleStateError("invalid-feature-validation-result")
    command = None if command is None else _text(command, label="feature-validation-command")
    supplied_commit = None if commit is None else _text(commit, label="feature-validation-commit")
    root = _repo_root(repo)

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        head = _code_head(root, state, feature)
        if supplied_commit is not None and supplied_commit != head:
            raise LifecycleStateError("validation-commit-does-not-match-head")
        if feature["status"] in {"released", "cancelled"}:
            raise LifecycleStateError(f"feature-not-open-for-validation:{feature_id}")
        if result == "pass":
            _require_completed_tasks(feature)
        requirement = _requirement(state, str(feature["requirement_id"]))
        validation_snapshot: dict[str, object] | None = None
        raw_digests: dict[str, str] | None = None
        snapshot_identities: dict[str, tuple[int, int, int, int]] | None = None
        if result == "pass":
            validation_snapshot, raw_digests, snapshot_identities = _build_acceptance_snapshot(
                root,
                sorted({str(requirement["product_context_ref"]), str(feature["engineering_context_ref"])}),
                at=timestamp,
            )
        feature["validation"] = {"result": result, "command": command, "commit": head, "at": timestamp}
        feature["review"] = {"decision": "pending", "by": None, "at": None}
        feature["release"] = {"status": "pending", "commit": None, "at": None}
        if result == "pass":
            _set_acceptance_snapshot(feature, "validation", validation_snapshot)
        else:
            # A failed validation cannot keep a passing fingerprint.
            _clear_acceptance_snapshot(feature, "validation")
        # The previous approval is revoked together with the review record.
        _clear_acceptance_snapshot(feature, "review")
        feature["status"] = "validated" if result == "pass" else "in_progress"
        feature["updated_at"] = timestamp
        requirement["status"] = "validated" if result == "pass" else "in_delivery"
        requirement["updated_at"] = timestamp
        if raw_digests is not None and snapshot_identities is not None:
            _verify_snapshot_identity(root, raw_digests, snapshot_identities)
        return {"operation": "record-validation", "feature": deepcopy(feature)}

    return _mutate(root, operation, at=at)


def record_review(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, decision: str, by: str | None = None,
    at: str | None = None,
) -> dict[str, object]:
    feature_id = _id(feature_id, label="feature-id")
    if decision not in {"approved", "changes_requested"}:
        raise LifecycleStateError("invalid-feature-review-decision")
    by = None if by is None else _text(by, label="feature-review-by")
    root = _repo_root(repo)

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        head = _code_head(root, state, feature)
        if feature["status"] not in {"validated", "reviewed"}:
            raise LifecycleStateError(f"feature-not-ready-for-review:{feature_id}")
        validation = feature["validation"]
        validated_commit = str(validation["commit"])
        if not _implementation_unchanged(root, validated_commit, head):
            raise LifecycleStateError("review-commit-does-not-match-validation")
        requirement = _requirement(state, str(feature["requirement_id"]))
        review_snapshot: dict[str, object] | None = None
        raw_digests: dict[str, str] | None = None
        snapshot_identities: dict[str, tuple[int, int, int, int]] | None = None
        if decision == "approved":
            _require_completed_tasks(feature)
            review_snapshot, raw_digests, snapshot_identities = _build_acceptance_snapshot(
                root,
                sorted({str(requirement["product_context_ref"]), str(feature["engineering_context_ref"])}),
                at=timestamp,
            )
        feature["review"] = {"decision": decision, "by": by, "at": timestamp}
        feature["release"] = {"status": "pending", "commit": None, "at": None}
        if decision == "approved":
            _set_acceptance_snapshot(feature, "review", review_snapshot)
        else:
            _clear_acceptance_snapshot(feature, "review")
        feature["status"] = "reviewed" if decision == "approved" else "in_progress"
        feature["updated_at"] = timestamp
        requirement["status"] = "validated" if decision == "approved" else "in_delivery"
        requirement["updated_at"] = timestamp
        if raw_digests is not None and snapshot_identities is not None:
            _verify_snapshot_identity(root, raw_digests, snapshot_identities)
        return {
            "operation": "record-review", "feature": deepcopy(feature),
            "requirement": deepcopy(requirement),
        }

    return _mutate(root, operation, at=at)


def record_release(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, commit: str | None = None,
    at: str | None = None,
) -> dict[str, object]:
    feature_id = _id(feature_id, label="feature-id")
    supplied_commit = None if commit is None else _text(commit, label="feature-release-commit")
    root = _repo_root(repo)

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        head = _code_head(root, state, feature)
        if feature["status"] != "reviewed":
            raise LifecycleStateError(f"feature-not-ready-for-release:{feature_id}")
        _require_completed_tasks(feature)
        validation = feature["validation"]
        validated_commit = str(validation["commit"])
        if supplied_commit is not None and supplied_commit != validated_commit:
            raise LifecycleStateError("release-commit-does-not-match-validation")
        if not _implementation_unchanged(root, validated_commit, head):
            raise LifecycleStateError("release-commit-does-not-match-validation")
        feature["release"] = {
            "status": "released", "commit": validated_commit, "at": timestamp,
        }
        feature["status"] = "released"
        feature["updated_at"] = timestamp
        requirement = _requirement(state, str(feature["requirement_id"]))
        requirement["status"] = "released"
        requirement["updated_at"] = timestamp
        return {"operation": "record-release", "feature": deepcopy(feature), "requirement": deepcopy(requirement)}

    return _mutate(root, operation, at=at)


def retract_release(
    *, repo: str | os.PathLike[str] = ".", feature_id: str, reason: str,
    at: str | None = None,
) -> dict[str, object]:
    """Correct a release record that did not represent a completed deployment.

    Git retains the prior record and the corrective commit. Long-form incident
    evidence belongs in the Feature engineering context; ``reason`` is required
    so CLI/audit output can state why the correction was made without expanding
    the lightweight state schema.
    """
    feature_id = _id(feature_id, label="feature-id")
    reason = _text(reason, label="release-retraction-reason")
    root = _repo_root(repo)

    def operation(state: dict[str, object], timestamp: str) -> dict[str, object]:
        feature = _feature(state, feature_id)
        if feature["status"] != "released" or feature["release"]["status"] != "released":
            raise LifecycleStateError(f"feature-not-released:{feature_id}")
        _code_head(root, state, feature)
        feature["release"] = {"status": "pending", "commit": None, "at": None}
        feature["status"] = "reviewed"
        feature["updated_at"] = timestamp
        requirement = _requirement(state, str(feature["requirement_id"]))
        requirement["status"] = "validated"
        requirement["updated_at"] = timestamp
        return {
            "operation": "retract-release",
            "reason": reason,
            "feature": deepcopy(feature),
            "requirement": deepcopy(requirement),
        }

    return _mutate(root, operation, at=at)


def readyqueue(repo: str | os.PathLike[str] = ".") -> list[dict[str, object]]:
    return _readyqueue_state(load(repo))


def _readyqueue_state(state: Mapping[str, object]) -> list[dict[str, object]]:
    requirements = state["requirements"]
    assert isinstance(requirements, dict)
    result = [{
        "requirement_id": requirement_id,
        "title": record["title"],
        "priority": record["priority"],
        "domain": record["domain"],
        "status": record["status"],
        "product_context_ref": record["product_context_ref"],
    } for requirement_id, record in requirements.items()
              if record["status"] == "ready" and record["feature_id"] is None]
    result.sort(key=lambda item: (_PRIORITY_ORDER[str(item["priority"])], str(item["requirement_id"])))
    return result


def _dependency_review(feature: Mapping[str, object]) -> dict[str, object]:
    """Report graph facts that the stored Task statuses do not yet reflect."""
    tasks = feature["tasks"]
    assert isinstance(tasks, Mapping)
    unmet: dict[str, list[str]] = {}
    for task_id in sorted(tasks):
        task = tasks[task_id]
        assert isinstance(task, Mapping)
        if task["status"] == "done":
            continue
        missing = _unmet_task_dependencies(task, tasks)
        if missing:
            unmet[task_id] = missing
    return {
        "stale_completed_tasks": _stale_completed_tasks(tasks),
        "unmet_prerequisites": unmet,
    }


def product_projection(*, repo: str | os.PathLike[str] = ".", requirement_id: str) -> dict[str, object]:
    state = load(repo)
    requirement = _requirement(state, _id(requirement_id, label="requirement-id"))
    feature_id = requirement["feature_id"]
    feature = None if feature_id is None else _feature(state, str(feature_id))
    result: dict[str, object] = {"requirement": deepcopy(requirement), "feature": deepcopy(feature)}
    if feature is not None:
        result["dependency_review"] = _dependency_review(feature)
    return result


def feature_projection(*, repo: str | os.PathLike[str] = ".", feature_id: str) -> dict[str, object]:
    state = load(repo)
    feature = _feature(state, _id(feature_id, label="feature-id"))
    requirement = _requirement(state, str(feature["requirement_id"]))
    return {
        "feature": deepcopy(feature),
        "requirement": deepcopy(requirement),
        "dependency_review": _dependency_review(feature),
    }


def _compare_snapshot_with_current(
    root: Path, snapshot: Mapping[str, object], refs: Sequence[str],
) -> tuple[bool, list[dict[str, object]]]:
    expected_documents = snapshot["documents"]
    assert isinstance(expected_documents, Mapping)
    current_refs = set(refs)
    files: list[dict[str, object]] = []
    is_stale = False
    for ref in sorted(set(expected_documents) | current_refs):
        expected = expected_documents.get(ref)
        current_digest: str | None = None
        if ref in current_refs:
            raw = _read_verification_context_bytes(root, ref)
            if raw is not None:
                confirmation = _read_verification_context_bytes(root, ref)
                if confirmation is None or hashlib.sha256(confirmation).hexdigest() != hashlib.sha256(raw).hexdigest():
                    raise LifecycleStateError(f"context-changed-during-verification:{ref}")
                current_digest = _context_digest(raw, ref=ref)
        if ref not in expected_documents:
            reason = "ref-added"
            is_stale = True
        elif ref not in current_refs:
            reason = "ref-removed"
            is_stale = True
        elif current_digest is None:
            reason = "missing-file"
            is_stale = True
        elif current_digest != expected:
            reason = "content-drift"
            is_stale = True
        else:
            reason = "match"
        files.append({
            "path": ref,
            "expected_digest": expected,
            "current_digest": current_digest,
            "reason": reason,
        })
    return is_stale, files


def verify_acceptance(
    *, repo: str | os.PathLike[str] = ".", requirement_id: str | None = None,
    feature_id: str | None = None, point: str | None = None,
) -> dict[str, object]:
    """Read-only acceptance fingerprint comparison; this writes nothing."""
    if (requirement_id is None) == (feature_id is None):
        raise LifecycleStateError("invalid-acceptance-target")
    if point is not None and point not in _ACCEPTANCE_POINT_ORDER:
        raise LifecycleStateError(f"invalid-acceptance-point:{point}")
    root = _repo_root(repo)
    state = _read_state(root)
    if requirement_id is not None:
        if point is not None and point != "spec_ready":
            raise LifecycleStateError(f"invalid-acceptance-point:{point}")
        requirement = _requirement(state, _id(requirement_id, label="requirement-id"))
        target_type = "requirement"
        target_id = str(requirement["id"])
        product_ref = str(requirement["product_context_ref"])
        engineering_ref = None
        sources = [("spec_ready", requirement)]
    else:
        feature = _feature(state, _id(feature_id, label="feature-id"))
        requirement = _requirement(state, str(feature["requirement_id"]))
        target_type = "feature"
        target_id = str(feature["id"])
        product_ref = str(requirement["product_context_ref"])
        engineering_ref = str(feature["engineering_context_ref"])
        if point is None:
            sources = [
                ("spec_ready", requirement), ("plan", feature),
                ("validation", feature), ("review", feature),
            ]
        elif point == "spec_ready":
            sources = [("spec_ready", requirement)]
        else:
            sources = [(point, feature)]
    points: list[dict[str, object]] = []
    for point_name, record in sources:
        if point_name == "spec_ready":
            refs = [product_ref]
        else:
            assert engineering_ref is not None
            refs = sorted({product_ref, engineering_ref})
        acceptance = record.get("acceptance")
        snapshot = acceptance.get(point_name) if isinstance(acceptance, Mapping) else None
        if snapshot is None:
            points.append({"point": point_name, "result": "missing", "files": []})
            continue
        is_stale, files = _compare_snapshot_with_current(root, snapshot, refs)
        points.append({"point": point_name, "result": "stale" if is_stale else "match", "files": files})
    results = {item["result"] for item in points}
    overall = "stale" if "stale" in results else ("missing" if "missing" in results else "match")
    return {"target_type": target_type, "target_id": target_id, "result": overall, "points": points}


def _feature_next_stage(feature: Mapping[str, object]) -> tuple[str, str]:
    status_value = str(feature["status"])
    tasks = feature["tasks"]
    review = feature["review"]
    assert isinstance(tasks, Mapping) and isinstance(review, Mapping)
    if _stale_completed_tasks(tasks):
        return "build", "stale-task-completion-requires-review"
    if status_value == "planned":
        if not tasks:
            return "plan", "feature-needs-task-plan"
        return "build", "planned-tasks-are-ready"
    if status_value == "in_progress":
        if review["decision"] == "changes_requested":
            return "build", "review-requested-changes"
        if any(task["status"] == "blocked" for task in tasks.values()):
            return "build", "blocked-tasks-require-work"
        active_tasks = [task for task in tasks.values() if task["status"] != "cancelled"]
        if active_tasks and all(task["status"] == "done" for task in active_tasks):
            return "validate", "all-active-tasks-are-complete"
        return "build", "feature-has-incomplete-tasks"
    if status_value == "validated":
        return "review", "validation-passed"
    if status_value == "reviewed":
        return "ship", "review-approved"
    raise LifecycleStateError(f"feature-has-no-next-stage:{feature['id']}")


def next_action(repo: str | os.PathLike[str] = ".") -> dict[str, object]:
    """Return one deterministic stage, or explicit candidates when selection is needed."""
    return _next_state(load(repo))


def _next_state(state: Mapping[str, object]) -> dict[str, object]:
    requirements = state["requirements"]
    features = state["features"]
    assert isinstance(requirements, dict) and isinstance(features, dict)

    active_features = [
        feature for feature in features.values()
        if feature["status"] not in {"released", "cancelled"}
    ]
    active_features.sort(key=lambda feature: (
        _PRIORITY_ORDER[str(requirements[str(feature["requirement_id"])]["priority"])],
        str(feature["requirement_id"]),
        str(feature["id"]),
    ))
    if len(active_features) > 1:
        candidates = []
        for feature in active_features:
            stage, _ = _feature_next_stage(feature)
            candidates.append({
                "requirement_id": feature["requirement_id"],
                "feature_id": feature["id"],
                "stage": stage,
            })
        return {
            "stage": "needs_selection", "requirement_id": None, "feature_id": None,
            "reason": "multiple-active-features", "candidates": candidates,
        }
    if active_features:
        feature = active_features[0]
        stage, reason = _feature_next_stage(feature)
        return {
            "stage": stage, "requirement_id": feature["requirement_id"], "feature_id": feature["id"],
            "reason": reason, "candidates": [],
        }

    def pending(status_value: str) -> list[dict[str, object]]:
        records = [
            requirement for requirement in requirements.values()
            if requirement["status"] == status_value and requirement["feature_id"] is None
        ]
        records.sort(key=lambda requirement: (
            _PRIORITY_ORDER[str(requirement["priority"])], str(requirement["id"]),
        ))
        return records

    for requirement_status, stage, reason in (
        ("ready", "plan", "requirement-ready-for-engineering"),
        ("captured", "spec", "requirement-needs-product-definition"),
    ):
        records = pending(requirement_status)
        if len(records) > 1:
            return {
                "stage": "needs_selection", "requirement_id": None, "feature_id": None,
                "reason": f"multiple-{requirement_status}-requirements",
                "candidates": [
                    {"requirement_id": requirement["id"], "feature_id": None, "stage": stage}
                    for requirement in records
                ],
            }
        if records:
            return {
                "stage": stage, "requirement_id": records[0]["id"], "feature_id": None,
                "reason": reason, "candidates": [],
            }

    if requirements:
        return {
            "stage": "done", "requirement_id": None, "feature_id": None,
            "reason": "all-requirements-are-terminal", "candidates": [],
        }
    return {
        "stage": "intake", "requirement_id": None, "feature_id": None,
        "reason": "no-requirements-captured", "candidates": [],
    }



def _path_present(path: Path) -> bool:
    """Distinguish a missing entry from an entry whose status cannot be read."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise LifecycleStateError(f"cannot-inspect-path:{path}") from exc
    return True

def _discovery_git_root(root: Path) -> Path | None:
    result = _git(root, "--no-optional-locks", "rev-parse", "--show-toplevel")
    if result.returncode == 0 and result.stdout:
        return Path(result.stdout.removesuffix("\n")).resolve()
    # A broken or inaccessible Git checkout is not an ordinary non-Git directory.
    if any(_path_present(directory / ".git") for directory in (root, *root.parents)):
        raise LifecycleStateError("discovery-cannot-determine-git-root")
    return None


# Shared with the future repository migration implementation. A pending marker is
# deliberately fail-closed, including an unreadable or malformed marker.
_REPO_MIGRATION_PENDING = "sdlc-repo-migration-pending"
_WORKTREE_LOCK = "sdlc-worktree.lock"


def _worktree_git_dir(root: Path) -> tuple[Path, Path]:
    _reject_git_local_environment_for_branch_migration()
    top = _discovery_git_root(root)
    if top is None:
        raise LifecycleStateError("git-repository-required")
    result = _git(top, "rev-parse", "--absolute-git-dir")
    if result.returncode or not result.stdout.strip():
        raise LifecycleStateError("cannot-determine-worktree-git-dir")
    try:
        directory = Path(result.stdout.strip()).resolve(strict=True)
    except OSError as exc:
        raise LifecycleStateError("cannot-determine-worktree-git-dir") from exc
    if not directory.is_dir():
        raise LifecycleStateError("cannot-determine-worktree-git-dir")
    return top, directory


def _verify_worktree_lock(root: Path, identity: tuple[Path, Path], info: os.stat_result) -> None:
    if _worktree_git_dir(root) != identity:
        raise LifecycleStateError("worktree-identity-changed")
    directory = identity[1]
    path = directory / _WORKTREE_LOCK
    try:
        current = path.lstat()
    except OSError as exc:
        raise LifecycleStateError("worktree-lock-changed", details={"path": str(path)}) from exc
    if not os.path.samestat(info, current):
        raise LifecycleStateError("worktree-lock-changed", details={"path": str(path)})
    pending = directory / _REPO_MIGRATION_PENDING
    if _path_present(pending):
        raise LifecycleStateError("repo-migration-pending", details={
            "path": str(pending),
            "hint": "Inspect and recover the pending repository migration.",
        })


@contextmanager
def _worktree_locks(*roots: Path) -> Iterator[None]:
    worktrees: dict[Path, tuple[Path, Path]] = {}
    for root in roots:
        top, directory = _worktree_git_dir(root)
        if directory in worktrees:
            raise LifecycleStateError("worktrees-share-git-dir", details={"path": str(directory)})
        worktrees[directory] = (root, top)

    acquired: list[tuple[Path, tuple[Path, Path], os.stat_result]] = []
    with ExitStack() as stack:
        for directory, (root, top) in sorted(worktrees.items(), key=lambda item: str(item[0])):
            path = directory / _WORKTREE_LOCK
            flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
            try:
                descriptor = os.open(path, flags, 0o600)
                stack.callback(os.close, descriptor)
                info = os.fstat(descriptor)
                if not stat.S_ISREG(info.st_mode):
                    raise LifecycleStateError("invalid-worktree-lock", details={"path": str(path)})
                if any(os.path.samestat(info, previous) for _, _, previous in acquired):
                    raise LifecycleStateError("worktrees-share-lock-file", details={"path": str(path)})
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                stack.callback(fcntl.flock, descriptor, fcntl.LOCK_UN)
            except OSError as exc:
                raise LifecycleStateError("cannot-lock-worktree", details={
                    "path": str(path),
                    "hint": "The worktree lock must be a regular file that can be created or opened read-write and locked.",
                }) from exc
            identity = (top, directory)
            _verify_worktree_lock(root, identity, info)
            acquired.append((root, identity, info))
        # Earlier locks may have been replaced while we waited for a later one.
        for root, identity, info in acquired[:-1]:
            _verify_worktree_lock(root, identity, info)
        yield


def _require_normal_layout(root: Path, *, initializing: bool) -> None:
    top, _ = _worktree_git_dir(root)
    if root != top:
        raise LifecycleStateError("ordinary-write-requires-worktree-root", details={
            "root": str(top), "hint": "Use the Git worktree root; inspect legacy component states before migration."})
    candidates, tracked, unmerged, failures = _discovery_candidates(top)
    noncanonical = any(item["reason"] == "state-path-noncanonical" for item in failures)
    if not noncanonical and unmerged == {"."} and candidates == {"."}:
        raise LifecycleStateError("state-has-unmerged-index-entries")
    state = top / STATE_DIRECTORY / STATE_FILENAME
    if not noncanonical and initializing and "." in tracked and not _path_present(state):
        raise LifecycleStateError("tracked-root-state-missing", details={
            "path": str(state),
            "hint": "Inspect the Git index and history, then recover the missing state before initialization.",
        })
    if failures or unmerged or candidates - {"."}:
        raise LifecycleStateError("repository-layout-blocks-ordinary-write", details={
            "root": str(top), "paths": sorted(candidates), "failures": failures,
            "hint": "Inspect discover output and resolve or migrate the layout first."})
    if not initializing and candidates != {"."}:
        raise LifecycleStateError("state-not-initialized")
    if not initializing:
        _read_state(top)



def _prose_entry(parent: Path, name: str) -> os.stat_result | None:
    """Inspect an exact directory entry without accepting case aliases or links."""
    path = parent / name
    try:
        matches = [entry for entry in os.listdir(parent) if entry.casefold() == name.casefold()]
        if matches and (len(matches) != 1 or matches[0] != name):
            raise LifecycleStateError(f"prose-path-ambiguous:{path}")
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            if matches:
                raise LifecycleStateError(f"prose-path-changed:{path}")
            return None
        if not matches:
            raise LifecycleStateError(f"prose-path-changed:{path}")
    except OSError as exc:
        raise LifecycleStateError(f"cannot-inspect-prose-path:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise LifecycleStateError(f"prose-path-cannot-be-symlink:{path}")
    return info


def _prose_file_is_writable(path: Path, info: os.stat_result) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not os.access(path, os.W_OK):
        raise LifecycleStateError(f"prose-file-not-writable-regular-single-link:{path}")


def _prose_target(root: Path, value: str) -> dict[str, object]:
    raw = _text(value, label="prose-path")
    parts = raw.split("/")
    path = PurePosixPath(raw)
    if ("\\" in raw or any(ord(char) < 32 or ord(char) == 127 for char in raw)
            or path.is_absolute() or path.as_posix() != raw
            or any(part in {"", ".", ".."} for part in parts)
            or parts[0] != STATE_DIRECTORY
            or not (parts == [STATE_DIRECTORY, "project.md"] or
                    (len(parts) >= 3 and parts[1] in {"context", "checkpoints"}
                     and path.suffix.lower() == ".md"))):
        raise LifecycleStateError("invalid-prose-path")

    try:
        root_info = os.lstat(root)
    except OSError as exc:
        raise LifecycleStateError(f"cannot-inspect-prose-root:{root}") from exc
    if not stat.S_ISDIR(root_info.st_mode):
        raise LifecycleStateError(f"prose-root-not-directory:{root}")
    directory = root / STATE_DIRECTORY
    directory_info = _prose_entry(root, STATE_DIRECTORY)
    if directory_info is None or not stat.S_ISDIR(directory_info.st_mode):
        raise LifecycleStateError(f"prose-directory-not-directory:{directory}")
    checks: list[dict[str, object]] = []

    def record(relative: str, info: os.stat_result | None) -> None:
        if info is None:
            checks.append({"path": relative, "exists": False})
        else:
            checks.append({"path": relative, "exists": True, "dev": info.st_dev, "ino": info.st_ino,
                           "mode": info.st_mode, "nlink": info.st_nlink})

    record(".", root_info)
    record(STATE_DIRECTORY, directory_info)
    parent = directory
    for index, name in enumerate(parts[1:], start=1):
        if not os.access(parent, os.X_OK):
            raise LifecycleStateError(f"prose-directory-not-searchable:{parent}")
        current = parent / name
        info = _prose_entry(parent, name)
        relative = "/".join(parts[:index + 1])
        record(relative, info)
        if info is None:
            if not os.access(parent, os.W_OK | os.X_OK):
                raise LifecycleStateError(f"prose-parent-not-writable:{parent}")
            break
        if index == len(parts) - 1:
            _prose_file_is_writable(current, info)
        elif not stat.S_ISDIR(info.st_mode):
            raise LifecycleStateError(f"prose-directory-not-directory:{current}")
        parent = current
    return {"path": raw, "checked": checks}


def check_write(repo: str | os.PathLike[str] = ".", *, path: str | None = None) -> dict[str, object]:
    """Check ordinary layout and optionally one prose target without creating files."""
    root = _repo_root(repo)
    with _worktree_locks(root):
        _require_normal_layout(root, initializing=False)
        _ensure_state_can_be_tracked(root)
        _reject_staged_state(root)
        directory = _state_directory(root, create=False)
        if not os.access(directory, os.W_OK | os.X_OK):
            raise LifecycleStateError(f"project-directory-not-writable:{directory}")
        # These standard entry points are never safe as links, even when no
        # particular prose path was requested.
        for name in ("context", "checkpoints"):
            info = _prose_entry(directory, name)
            if info is not None and not stat.S_ISDIR(info.st_mode):
                raise LifecycleStateError(f"prose-directory-not-directory:{directory / name}")
        project = directory / "project.md"
        info = _prose_entry(directory, "project.md")
        if info is not None:
            _prose_file_is_writable(project, info)
        result: dict[str, object] = {"result": "writable", "root": str(root)}
        if path is not None:
            result.update(_prose_target(root, path))
        return result


def projection_root(start: str | os.PathLike[str]) -> Path:
    """Resolve a backlog/board root without treating a legacy component as a repository."""
    candidate = Path(start).resolve(strict=False)
    while not candidate.exists():
        candidate = candidate.parent
    if candidate.is_file():
        candidate = candidate.parent
    top = _discovery_git_root(candidate)
    if top is None:
        for directory in (candidate, *candidate.parents):
            if _path_present(directory / STATE_DIRECTORY / STATE_FILENAME):
                _read_state(directory)
                return directory
        raise LifecycleStateError(f"state-not-initialized-from:{candidate}")
    _require_normal_layout(top, initializing=False)
    return top


def _discovery_candidates(root: Path, selected: Path | None = None) -> tuple[set[str], set[str], set[str], list[dict[str, str]]]:
    """Enumerate index, HEAD and disk markers without entering other repositories."""
    indexed = _git(root, "--no-optional-locks", "ls-files", "--stage", "-z")
    if indexed.returncode:
        raise LifecycleStateError("discovery-cannot-read-index")
    selected_scope = (selected.relative_to(root).as_posix() or ".") if selected is not None else None
    entries: list[tuple[str, str, str]] = []
    gitlinks: set[str] = set()
    for entry in indexed.stdout.split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        mode, _, stage = metadata.split()
        if mode == "160000":
            gitlinks.add(name)
        entries.append((name, mode, stage))

    def marker_scope(name: str) -> tuple[str, bool] | None:
        parts = PurePosixPath(name).parts
        if (len(parts) < 2 or parts[-2].casefold() != STATE_DIRECTORY.casefold()
                or parts[-1].casefold() != STATE_FILENAME.casefold()):
            return None
        scope = "/".join(parts[:-2]) or "."
        canonical = parts[-2:] == (STATE_DIRECTORY, STATE_FILENAME)
        return scope, canonical

    def in_selection(scope: str) -> bool:
        return selected_scope is None or scope == selected_scope

    def excluded(scope: str) -> bool:
        parts = Path(scope).parts if scope != "." else ()
        current = root
        for part in parts:
            current = current / part
            relative = current.relative_to(root).as_posix()
            if relative in gitlinks or _path_present(current / ".git"):
                return True
        return False

    tracked: set[str] = set()
    unmerged: set[str] = set()
    failures: list[dict[str, str]] = []
    for name, mode, stage in entries:
        marker = marker_scope(name)
        if marker is None:
            continue
        scope, canonical = marker
        # Do not inspect unrelated component paths for an explicit read-only selection.
        if not in_selection(scope) or excluded(scope):
            continue
        tracked.add(scope)
        if not canonical:
            failures.append({"path": name, "reason": "state-path-noncanonical"})
        if mode not in {"100644", "100755"}:
            failures.append({"path": scope, "reason": "state-index-not-regular"})
        if stage != "0":
            unmerged.add(scope)

    head = _git(root, "--no-optional-locks", "rev-parse", "--verify", "HEAD^{commit}")
    head_scopes: set[str] = set()
    if head.returncode == 0:
        tree = _git(root, "--no-optional-locks", "ls-tree", "-r", "-z", "HEAD")
        if tree.returncode:
            raise LifecycleStateError("discovery-cannot-read-head")
        for entry in tree.stdout.split("\0"):
            if not entry:
                continue
            _, name = entry.split("\t", 1)
            marker = marker_scope(name)
            if marker is None:
                continue
            scope, canonical = marker
            if not in_selection(scope) or excluded(scope):
                continue
            head_scopes.add(scope)
            if not canonical:
                failures.append({"path": name, "reason": "state-path-noncanonical"})
    else:
        unborn = _git(root, "symbolic-ref", "-q", "HEAD")
        if unborn.returncode != 0 or not unborn.stdout.strip():
            raise LifecycleStateError("discovery-cannot-read-head")
        ref = _git(root, "--no-optional-locks", "show-ref", "--verify", "--quiet", unborn.stdout.strip())
        if ref.returncode != 1:
            raise LifecycleStateError("discovery-cannot-read-head")
    missing_from_index = head_scopes - tracked
    tracked |= head_scopes
    failures.extend({"path": scope, "reason": "state-missing-from-index"}
                    for scope in sorted(missing_from_index))
    candidates = set(tracked)

    def inspect_marker(entry: os.DirEntry[str], scope: str) -> None:
        path = Path(entry.path)
        marker_path = path.relative_to(root).as_posix()
        if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
            candidates.add(scope)
            if entry.name != STATE_DIRECTORY:
                failures.append({"path": marker_path, "reason": "state-path-noncanonical"})
            return
        try:
            with os.scandir(path) as children:
                for child in children:
                    if child.name.casefold() != STATE_FILENAME.casefold():
                        continue
                    candidates.add(scope)
                    if entry.name != STATE_DIRECTORY or child.name != STATE_FILENAME:
                        failures.append({"path": f"{marker_path}/{child.name}",
                                         "reason": "state-path-noncanonical"})
        except OSError:
            failures.append({"path": marker_path, "reason": "cannot-enumerate-directory"})

    def visit(directory: Path, *, recurse: bool) -> None:
        scope = directory.relative_to(root).as_posix() or "."
        try:
            with os.scandir(directory) as children:
                for entry in children:
                    if entry.name == ".git":
                        continue
                    if entry.name.casefold() == STATE_DIRECTORY.casefold():
                        inspect_marker(entry, scope)
                    elif recurse and entry.is_dir(follow_symlinks=False):
                        path = Path(entry.path)
                        relative = path.relative_to(root).as_posix()
                        if relative not in gitlinks and not _path_present(path / ".git"):
                            visit(path, recurse=True)
        except OSError:
            failures.append({"path": scope, "reason": "cannot-enumerate-directory"})

    if selected is not None:
        if excluded(selected_scope):
            raise LifecycleStateError("invalid-component-path")
        visit(selected, recurse=False)
    else:
        visit(root, recurse=True)
    return candidates, tracked, unmerged, failures


def _discovery_component(root: Path, component: str, *, git_root: Path | None) -> Path:
    if component == ".":
        return root
    path = PurePosixPath(component)
    if (not component or "\\" in component or path.is_absolute() or
            any(part in {".", "..", ""} for part in component.split("/")) or
            str(path) != component or git_root is None):
        raise LifecycleStateError("invalid-component-path")
    current = root
    for part in path.parts:
        try:
            if part not in os.listdir(current):
                raise LifecycleStateError("invalid-component-path")
            current = current / part
            if current.is_symlink() or not current.is_dir() or _path_present(current / ".git"):
                raise LifecycleStateError("invalid-component-path")
        except OSError as exc:
            raise LifecycleStateError("invalid-component-path") from exc
    return current


def discover(repo: str | os.PathLike[str] = ".", *, requirement_id: str | None = None,
             feature_id: str | None = None, component: str | None = None) -> dict[str, object]:
    root = _repo_root(repo)
    result: dict[str, object] = {"result": "overview", "scopes": [], "matches": [], "failures": [],
                                 "git": "unavailable", "hint": "Select a scope and use its exact ID."}
    try:
        git_root = _discovery_git_root(root)
        result["git"] = "worktree" if git_root else "none"
        if git_root is not None and git_root != root:
            raise LifecycleStateError("discovery-requires-worktree-root")
        selected = _discovery_component(root, component, git_root=git_root) if component is not None else None
        if git_root is None:
            marker = root / STATE_DIRECTORY
            candidates = {"."} if _path_present(marker) and (
                marker.is_symlink() or not marker.is_dir() or _path_present(marker / STATE_FILENAME)
            ) else set()
            tracked, unmerged, failures = set(), set(), []
        else:
            candidates, tracked, unmerged, failures = _discovery_candidates(root, selected)
        if selected is not None:
            scope = selected.relative_to(root).as_posix() or "."
            candidates = {scope} if scope in candidates else set()
        scopes: list[dict[str, object]] = []
        matches: list[str] = []
        target = requirement_id if requirement_id is not None else feature_id
        for scope in sorted(candidates):
            entry: dict[str, object] = {"path": scope, "tracked": scope in tracked, "readable": False}
            try:
                directory = root if scope == "." else _discovery_component(root, scope, git_root=git_root)
                if scope in unmerged:
                    raise LifecycleStateError("state-has-unmerged-index-entries")
                state = _read_state(directory)
                requirements, features = state["requirements"], state["features"]
                entry.update(readable=True, requirements=len(requirements), features=len(features),
                             ready=len(_readyqueue_state(state)), next=_next_state(state))
                records = requirements if requirement_id is not None else features
                if target is not None and target in records:
                    matches.append(scope)
            except (LifecycleStateError, OSError, RecursionError) as exc:
                reason = str(exc) if isinstance(exc, LifecycleStateError) else "cannot-read-state"
                entry["reason"] = reason
                failures.append({"path": scope, "reason": reason})
            scopes.append(entry)
        result.update(scopes=scopes, matches=matches, failures=failures)
        if target is not None and target.isdecimal():
            result.update(result="full_id_required", hint="Use the complete ID from an overview or component query.")
        elif failures:
            result.update(result="blocked", hint="Inspect the affected paths or select a healthy component explicitly.")
        elif target is not None:
            if not _ID.fullmatch(target):
                result.update(result="not_found", hint="Check the complete ID or selected component.")
            elif len(matches) == 1:
                result.update(result="resolved", owner=matches[0],
                              hint="Use the absolute owner path with --repo and the exact projection.")
            elif matches:
                result.update(result="needs_selection", hint="Select an exact component path.")
            else:
                result.update(result="not_found", hint="Check the complete ID or selected component.")
    except (LifecycleStateError, OSError, RecursionError) as exc:
        result.update(result="blocked", failures=[{"path": component or ".", "reason": str(exc)}],
                      hint="Check the selected root or component path.")
    return result


def status(repo: str | os.PathLike[str] = ".") -> dict[str, object]:
    root = _repo_root(repo)
    state = _read_state(root)
    requirements = state["requirements"]
    features = state["features"]
    assert isinstance(requirements, dict) and isinstance(features, dict)
    git_status = _state_git_status(root)
    return {
        "state_format": STATE_FORMAT,
        "state_version": STATE_VERSION,
        "state_path": str(_state_directory(root, create=False) / STATE_FILENAME),
        "git": git_status,
        "requirements": len(requirements),
        "features": len(features),
        "ready_requirements": len(readyqueue(root)),
    }


def _split_ids(value: str) -> list[str]:
    if not value:
        return []
    result = [item.strip() for item in value.split(",") if item.strip()]
    if len(set(result)) != len(result):
        raise LifecycleStateError("duplicate-id-list-item")
    return result


def _split_task_dependency_ids(value: str) -> list[str]:
    # Only an explicit empty value clears the set. Validate empty items as invalid IDs.
    return [] if value == "" else [item.strip() for item in value.split(",")]


def _emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def _emit_error_details(details: Mapping[str, object]) -> None:
    rendered = json.dumps(details, ensure_ascii=False, sort_keys=True)
    print(f"error-details: {rendered}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Git-tracked lightweight SDLC lifecycle state")
    parser.add_argument("--repo", help="target repository root (default: current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    transfer = commands.add_parser("import-feature", help="import one open pair from a linked component",
                                   allow_abbrev=False)
    for option in ("source", "requirement-id", "feature-id", "source-branch", "target-branch",
                   "source-head", "target-head", "source-state-sha256", "target-state-sha256",
                   "product-sha256", "engineering-sha256", "checkpoint-sha256", "reason", "receipt-dir"):
        transfer.add_argument("--" + option, required=True)
    transfer.add_argument("--resume", metavar="RECEIPT_SHA256", help="reconcile this exact operation")
    init = commands.add_parser("init", help="create .sdlc-v1/state.json")
    init.add_argument("--at")
    commands.add_parser("status", help="show state summary")
    check = commands.add_parser("check-write", help="check ordinary-write layout and an optional prose target")
    check.add_argument("--path", help="exact root-relative .sdlc-v1 Markdown target")
    discovery = commands.add_parser("discover", help="read repository scopes and locate an exact ID")
    target = discovery.add_mutually_exclusive_group()
    target.add_argument("--requirement-id")
    target.add_argument("--feature-id")
    discovery.add_argument("--component", help="exact path relative to the selected worktree root")
    capture = commands.add_parser("capture-requirement", help="capture a product requirement")
    capture.add_argument("--id", required=True)
    capture.add_argument("--title", required=True)
    capture.add_argument("--description", default="")
    capture.add_argument("--domain", default="general")
    capture.add_argument("--priority", default="P2", choices=sorted(_PRIORITIES))
    capture.add_argument("--product-context-ref", required=True)
    capture.add_argument("--depends-on", default="", help="comma-separated requirement IDs")
    capture.add_argument("--at")
    revise = commands.add_parser("revise-requirement", help="revise an unbound captured requirement")
    revise.add_argument("--requirement-id", required=True)
    revise.add_argument("--title")
    revise.add_argument("--description")
    revise.add_argument("--domain")
    revise.add_argument("--priority", choices=sorted(_PRIORITIES))
    revise.add_argument("--product-context-ref")
    revise.add_argument(
        "--depends-on", default=None,
        help="comma-separated requirement IDs; pass an empty value to clear dependencies",
    )
    revise.add_argument("--at")
    cancel = commands.add_parser("cancel-requirement", help="cancel an unbound backlog requirement")
    cancel.add_argument("--requirement-id", required=True)
    cancel.add_argument("--reason", required=True)
    cancel.add_argument("--at")
    ready = commands.add_parser("mark-requirement-ready", help="mark a captured requirement ready for delivery")
    ready.add_argument("--requirement-id", required=True)
    ready.add_argument(
        "--refresh-acceptance", action="store_true",
        help="re-record the existing spec_ready fingerprint after renewed approval; changes no progress",
    )
    ready.add_argument("--at")
    start = commands.add_parser("start-feature", help="link a ready requirement to one feature branch")
    start.add_argument("--requirement-id", required=True)
    start.add_argument("--feature-id", required=True)
    start.add_argument("--branch", required=True)
    start.add_argument("--engineering-context-ref", required=True)
    start.add_argument(
        "--refresh-acceptance", action="store_true",
        help="re-record the existing plan fingerprint after renewed approval; creates no feature",
    )
    start.add_argument("--at")
    add = commands.add_parser("add-task", help="add a delivery task")
    add.add_argument("--feature-id", required=True)
    add.add_argument("--task-id", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--depends-on", default="", help="comma-separated task IDs")
    add.add_argument("--at")
    task = commands.add_parser("set-task-status", help="update one task")
    task.add_argument("--feature-id", required=True)
    task.add_argument("--task-id", required=True)
    task.add_argument("--status", required=True, choices=sorted(_TASK_STATUSES))
    task.add_argument("--at")
    dependencies = commands.add_parser(
        "revise-task-dependencies",
        help="preview or apply one task's dependency set",
        description=(
            "Replace the complete dependency set of one task inside its own Feature. "
            "Use --dry-run for a read-only impact preview, then apply the change with "
            "--expect <preview-id> and --reason <reason>. This command never restores a "
            "cancelled task, never crosses Feature boundaries and never edits engineering context."
        ),
    )
    dependencies.add_argument("--feature-id", required=True)
    dependencies.add_argument("--task-id", required=True)
    dependencies.add_argument(
        "--depends-on", default=None,
        help="comma-separated task IDs; the complete replacement set; pass an empty value to clear dependencies",
    )
    dependencies.add_argument(
        "--dry-run", action="store_true",
        help="report the impact and the preview identifier without writing any state",
    )
    dependencies.add_argument("--expect", help="preview identifier returned by a previous dry run")
    dependencies.add_argument("--reason", help="non-empty reason for the applied change")
    dependencies.add_argument("--at")
    validation = commands.add_parser("record-validation", help="record the feature test result")
    validation.add_argument("--feature-id", required=True)
    validation.add_argument("--result", required=True, choices=("pass", "fail"))
    validation.add_argument("--test-command")
    validation.add_argument("--commit")
    validation.add_argument("--at")
    review = commands.add_parser("record-review", help="record the feature review result")
    review.add_argument("--feature-id", required=True)
    review.add_argument("--decision", required=True, choices=("approved", "changes_requested"))
    review.add_argument("--by")
    review.add_argument("--at")
    release = commands.add_parser("record-release", help="record a completed release")
    release.add_argument("--feature-id", required=True)
    release.add_argument("--commit")
    release.add_argument("--at")
    retract = commands.add_parser("retract-release", help="correct a release record without a completed deployment")
    retract.add_argument("--feature-id", required=True)
    retract.add_argument("--reason", required=True)
    retract.add_argument("--at")
    migrate_branch = commands.add_parser(
        "migrate-feature-branch",
        help="update an open Feature registration for its current checkout branch",
        description=(
            "Update only an open Feature's stored branch registration. This command does not "
            "checkout code, accept delivery work, or edit engineering context. "
            "Use --repo with the worktree root or a tracked component containing its own state and contexts."
        ),
    )
    migrate_branch.add_argument(
        "--feature-id",
        required=True,
        help="open Feature whose registration changes",
    )
    migrate_branch.add_argument(
        "--expected-branch",
        required=True,
        help="exact branch value currently stored for that Feature",
    )
    migrate_branch.add_argument(
        "--branch",
        required=True,
        help="explicit local branch already checked out in this worktree",
    )
    migrate_branch.add_argument(
        "--expected-head",
        required=True,
        help="full current commit ID expected in this worktree",
    )
    migrate_branch.add_argument(
        "--reason",
        required=True,
        help="pre-recorded migration decision in the Feature engineering context",
    )
    migrate_branch.add_argument("--at", help="optional operation timestamp")
    commands.add_parser("readyqueue", help="list requirements ready for delivery")
    commands.add_parser("next", help="show the next lifecycle stage")
    product = commands.add_parser("product-projection", help="show one requirement and its feature")
    product.add_argument("--requirement-id", required=True)
    feature = commands.add_parser("feature-projection", help="show one feature and its requirement")
    feature.add_argument("--feature-id", required=True)
    verify = commands.add_parser(
        "verify-acceptance",
        help="compare recorded acceptance fingerprints with current context content",
        description=(
            "Read-only check of the content fingerprints recorded at acceptance time. "
            "This command writes nothing and exits 1 when a checked point is stale."
        ),
    )
    verify_target = verify.add_mutually_exclusive_group(required=True)
    verify_target.add_argument(
        "--requirement-id", help="check this requirement's spec_ready acceptance point",
    )
    verify_target.add_argument(
        "--feature-id",
        help="check this feature's acceptance points; spec_ready uses the linked requirement",
    )
    verify.add_argument(
        "--point", choices=_ACCEPTANCE_POINT_ORDER,
        help="check a single acceptance point instead of the default set",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.repo is None:
        if args.command == "import-feature":
            parser.error("import-feature requires explicit --repo")
        args.repo = "."
    try:
        if args.command == "import-feature":
            result = _import_feature(args)
        elif args.command == "init":
            result = initialize(args.repo, at=args.at)
        elif args.command == "status":
            result = status(args.repo)
        elif args.command == "check-write":
            result = check_write(args.repo, path=args.path)
        elif args.command == "discover":
            result = discover(args.repo, requirement_id=args.requirement_id,
                              feature_id=args.feature_id, component=args.component)
        elif args.command == "capture-requirement":
            result = capture_requirement(
                repo=args.repo, requirement_id=args.id, title=args.title, description=args.description,
                domain=args.domain, priority=args.priority, product_context_ref=args.product_context_ref,
                depends_on=_split_ids(args.depends_on), at=args.at,
            )
        elif args.command == "revise-requirement":
            result = revise_requirement(
                repo=args.repo, requirement_id=args.requirement_id, title=args.title,
                description=args.description, domain=args.domain, priority=args.priority,
                product_context_ref=args.product_context_ref,
                depends_on=None if args.depends_on is None else _split_ids(args.depends_on),
                at=args.at,
            )
        elif args.command == "cancel-requirement":
            result = cancel_requirement(
                repo=args.repo, requirement_id=args.requirement_id, reason=args.reason, at=args.at,
            )
        elif args.command == "mark-requirement-ready":
            result = mark_requirement_ready(
                repo=args.repo, requirement_id=args.requirement_id,
                at=args.at, refresh_acceptance=args.refresh_acceptance,
            )
        elif args.command == "start-feature":
            result = start_feature(
                repo=args.repo, requirement_id=args.requirement_id, feature_id=args.feature_id,
                branch=args.branch, engineering_context_ref=args.engineering_context_ref,
                at=args.at, refresh_acceptance=args.refresh_acceptance,
            )
        elif args.command == "add-task":
            result = add_task(
                repo=args.repo, feature_id=args.feature_id, task_id=args.task_id, title=args.title,
                depends_on=_split_ids(args.depends_on), at=args.at,
            )
        elif args.command == "set-task-status":
            result = set_task_status(
                repo=args.repo, feature_id=args.feature_id, task_id=args.task_id, status=args.status, at=args.at,
            )
        elif args.command == "revise-task-dependencies":
            result = revise_task_dependencies(
                repo=args.repo, feature_id=args.feature_id, task_id=args.task_id,
                depends_on=None if args.depends_on is None else _split_task_dependency_ids(args.depends_on),
                dry_run=args.dry_run, expect=args.expect, reason=args.reason, at=args.at,
            )
        elif args.command == "record-validation":
            result = record_validation(
                repo=args.repo, feature_id=args.feature_id, result=args.result, command=args.test_command,
                commit=args.commit, at=args.at,
            )
        elif args.command == "record-review":
            result = record_review(
                repo=args.repo, feature_id=args.feature_id, decision=args.decision, by=args.by, at=args.at,
            )
        elif args.command == "record-release":
            result = record_release(repo=args.repo, feature_id=args.feature_id, commit=args.commit, at=args.at)
        elif args.command == "retract-release":
            result = retract_release(
                repo=args.repo, feature_id=args.feature_id, reason=args.reason, at=args.at,
            )
        elif args.command == "migrate-feature-branch":
            result = migrate_feature_branch(
                repo=args.repo,
                feature_id=args.feature_id,
                expected_branch=args.expected_branch,
                branch=args.branch,
                expected_head=args.expected_head,
                reason=args.reason,
                at=args.at,
            )
        elif args.command == "readyqueue":
            result = readyqueue(args.repo)
        elif args.command == "next":
            result = next_action(args.repo)
        elif args.command == "product-projection":
            result = product_projection(repo=args.repo, requirement_id=args.requirement_id)
        elif args.command == "verify-acceptance":
            result = verify_acceptance(
                repo=args.repo, requirement_id=args.requirement_id,
                feature_id=args.feature_id, point=args.point,
            )
        else:
            result = feature_projection(repo=args.repo, feature_id=args.feature_id)
    except LifecycleStateError as exc:
        print(f"lifecycle-state-error: {exc}", file=sys.stderr)
        if args.command == "set-task-status":
            details = exc.details or _unknown_task_status_details(
                feature_id=args.feature_id,
                task_id=args.task_id,
                requested_status=args.status,
            )
            _emit_error_details(details)
        elif exc.details:
            _emit_error_details(exc.details)
        return 2
    _emit(result)
    if args.command == "verify-acceptance":
        return 1 if result["result"] == "stale" else 0
    if args.command == "discover":
        return {"overview": 0, "resolved": 0, "needs_selection": 1, "not_found": 1,
                "full_id_required": 1, "blocked": 2}[str(result["result"])]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "LifecycleStateError", "STATE_DIRECTORY", "STATE_FILENAME", "STATE_FORMAT", "STATE_VERSION",
    "add_task", "cancel_requirement", "capture_requirement", "feature_projection", "initialize", "load", "main",
    "mark_requirement_ready", "migrate_feature_branch", "next_action", "product_projection", "readyqueue",
    "record_release", "retract_release",
    "record_review", "record_validation", "revise_requirement", "revise_task_dependencies",
    "set_task_status", "start_feature", "state_path", "status",
    "verify_acceptance",
]
