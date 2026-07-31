"""Structural differ for JSON documents."""

from .core import Change, diff, load_json, render_path, summarize, type_label

__all__ = [
    "Change",
    "diff",
    "load_json",
    "render_path",
    "summarize",
    "type_label",
]

__version__ = "0.1.0"
