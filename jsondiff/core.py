"""Structural comparison for JSON documents.

Both trees are walked in parallel. Every location where the two documents
disagree is emitted as a :class:`Change` carrying a JSONPath-like path, a
kind label, and the two values involved.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

KIND_ADDED = "added"
KIND_REMOVED = "removed"
KIND_CHANGED = "changed"
KIND_TYPE_CHANGED = "type_changed"

_TYPE_LABELS = {
    bool: "boolean",
    int: "number",
    float: "number",
    str: "string",
    list: "array",
    dict: "object",
    type(None): "null",
}


def type_label(value: Any) -> str:
    """Return the JSON type name for a decoded value."""
    return _TYPE_LABELS.get(type(value), type(value).__name__)


@dataclass(frozen=True)
class Change:
    """A single structural difference between two documents."""

    path: str
    kind: str
    old: Any = None
    new: Any = None

    def as_dict(self) -> dict:
        """Return a JSON-serialisable view of the change."""
        return {"path": self.path, "kind": self.kind, "old": self.old, "new": self.new}


def render_path(parts: Sequence[Any]) -> str:
    """Render a sequence of keys and indices as a JSONPath-like string."""
    rendered = "$"
    for part in parts:
        if isinstance(part, int) and not isinstance(part, bool):
            rendered += f"[{part}]"
        elif isinstance(part, str) and part.isidentifier():
            rendered += f".{part}"
        else:
            rendered += "[" + json.dumps(part, sort_keys=True) + "]"
    return rendered


def diff(left: Any, right: Any, ignore_keys: Iterable[str] = ()) -> list[Change]:
    """Return the ordered list of differences between two decoded documents."""
    ignored = frozenset(ignore_keys)
    return list(_walk(left, right, (), ignored))


def _walk(left: Any, right: Any, parts: tuple, ignored: frozenset) -> Iterator[Change]:
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right), key=str):
            if key in ignored:
                continue
            child = parts + (key,)
            if key not in right:
                yield Change(render_path(child), KIND_REMOVED, left[key], None)
            elif key not in left:
                yield Change(render_path(child), KIND_ADDED, None, right[key])
            else:
                yield from _walk(left[key], right[key], child, ignored)
        return
    if isinstance(left, list) and isinstance(right, list):
        for index in range(max(len(left), len(right))):
            child = parts + (index,)
            if index >= len(right):
                yield Change(render_path(child), KIND_REMOVED, left[index], None)
            elif index >= len(left):
                yield Change(render_path(child), KIND_ADDED, None, right[index])
            else:
                yield from _walk(left[index], right[index], child, ignored)
        return
    if type_label(left) != type_label(right):
        yield Change(render_path(parts), KIND_TYPE_CHANGED, left, right)
    elif left != right:
        yield Change(render_path(parts), KIND_CHANGED, left, right)


def summarize(changes: Iterable[Change]) -> dict:
    """Count changes by kind and include a total."""
    counts = {KIND_ADDED: 0, KIND_REMOVED: 0, KIND_CHANGED: 0, KIND_TYPE_CHANGED: 0}
    total = 0
    for change in changes:
        counts[change.kind] = counts.get(change.kind, 0) + 1
        total += 1
    counts["total"] = total
    return counts


def load_json(source: str) -> Any:
    """Load a JSON document from a path, or from stdin when source is '-'."""
    if source == "-":
        return json.loads(sys.stdin.read())
    return json.loads(Path(source).read_text(encoding="utf-8"))
