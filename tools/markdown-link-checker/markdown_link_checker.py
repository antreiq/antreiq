#!/usr/bin/env python3
"""Check local links in Markdown files without third-party dependencies."""

from __future__ import annotations

import argparse
import html
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlsplit

FENCE_RE = re.compile(r"^\s*([~]{3,}|[\x60]{3,})")
INLINE_CODE_RE = re.compile(r"[\x60]+.*?[\x60]+")
LINK_RE = re.compile(r"!?([^\]]*\[[^\]]*\])\(\s*(<[^>]+>|[^\s)]+)")
EXCLUDED_DIRS = {".git", ".venv", "node_modules", "__pycache__"}


@dataclass(frozen=True)
class BrokenLink:
    source: Path
    line: int
    target: str


def markdown_targets(lines: Iterable[str]) -> Iterable[tuple[int, str]]:
    """Yield (line number, target) pairs for inline Markdown links and images."""
    fence_character: str | None = None
    fence_length = 0

    for line_number, line in enumerate(lines, start=1):
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence_character is None:
                fence_character = marker[0]
                fence_length = len(marker)
            elif marker[0] == fence_character and len(marker) >= fence_length:
                fence_character = None
                fence_length = 0
            continue

        if fence_character is not None:
            continue

        visible_line = INLINE_CODE_RE.sub("", line)
        for match in LINK_RE.finditer(visible_line):
            raw_target = match.group(2)
            target = raw_target[1:-1] if raw_target.startswith("<") else raw_target
            target = html.unescape(target).replace(r"\(", "(").replace(r"\)", ")")
            yield line_number, target


def resolve_local_target(source: Path, target: str, root: Path) -> Path | None:
    """Resolve a Markdown target; return None for external URLs."""
    parsed = urlsplit(target)

    if parsed.scheme or parsed.netloc:
        return None

    relative_path = unquote(parsed.path)
    if not relative_path:
        candidate = source
    elif relative_path.startswith("/"):
        candidate = root / relative_path.lstrip("/")
    else:
        candidate = source.parent / relative_path

    candidate = candidate.resolve()
    if candidate.is_dir():
        for index_name in ("README.md", "index.md"):
            index_file = candidate / index_name
            if index_file.is_file():
                return index_file
    return candidate


def check_file(source: Path, root: Path) -> list[BrokenLink]:
    """Return all missing local targets found in a Markdown file."""
    try:
        lines = source.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        return [BrokenLink(source, 1, f"<could not read file: {error}>")]

    broken: list[BrokenLink] = []
    for line_number, target in markdown_targets(lines):
        resolved = resolve_local_target(source, target, root)
        if resolved is not None and not resolved.exists():
            broken.append(BrokenLink(source, line_number, target))
    return broken


def discover_markdown(root: Path) -> list[Path]:
    """Find Markdown files while skipping generated and dependency directories."""
    files: list[Path] = []
    for path in root.rglob("*.md"):
        if any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue
        files.append(path)
    return sorted(files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check local links in Markdown files."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Markdown files to check (default: all *.md files below the root).",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root used to resolve site-root links (default: current directory).",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"root directory does not exist: {root}")

    if args.paths:
        files = [(root / path).resolve() for path in args.paths]
    else:
        files = discover_markdown(root)

    if not files:
        print("No Markdown files found.")
        return 0

    issues = [issue for source in files for issue in check_file(source, root)]
    if issues:
        for issue in issues:
            try:
                display_path = issue.source.relative_to(root)
            except ValueError:
                display_path = issue.source
            print(f"{display_path}:{issue.line}: broken link: {issue.target}")
        print(f"\nFound {len(issues)} broken local link(s).")
        return 1

    print(f"Checked {len(files)} Markdown file(s); no broken local links found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
