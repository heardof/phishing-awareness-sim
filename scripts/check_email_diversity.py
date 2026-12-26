#!/usr/bin/env python3
"""Detect overly similar HTML layouts across a batch of simulation emails.

The check compares document structure, table geometry, component counts, and
inline-style property patterns. It deliberately ignores body copy so changing
the wording alone cannot make a reused template appear different.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from html.parser import HTMLParser
from itertools import combinations
from pathlib import Path
import sys


STRUCTURAL_TAGS = {
    "table", "thead", "tbody", "tfoot", "tr", "th", "td",
    "p", "div", "section", "article", "header", "footer",
    "h2", "h3", "h4", "h5", "h6",
    "ul", "ol", "li", "dl", "dt", "dd",
    "blockquote", "hr", "br", "pre",
    "strong", "b", "em", "i", "a",
}
CELL_TAGS = {"td", "th"}


class LayoutParser(HTMLParser):
    """Extract layout-only structure while intentionally ignoring text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.sequence: list[str] = []
        self.table_shapes: list[tuple[int, ...]] = []
        self.component_counts: Counter[str] = Counter()
        self.style_patterns: Counter[str] = Counter()
        self._table_stack: list[dict[str, list[int]]] = []

    @staticmethod
    def _style_property_pattern(style: str) -> str:
        properties = []
        for declaration in style.split(";"):
            if ":" not in declaration:
                continue
            name = declaration.split(":", 1)[0].strip().lower()
            if name:
                properties.append(name)
        return ",".join(sorted(set(properties)))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {name.lower(): (value or "") for name, value in attrs if name}
        if tag == "body":
            self.in_body = True
        if not self.in_body:
            return

        if tag in STRUCTURAL_TAGS:
            self.sequence.append(tag)
            self.component_counts[tag] += 1

        if tag == "table":
            self._table_stack.append({"rows": []})
        elif tag == "tr" and self._table_stack:
            self._table_stack[-1]["rows"].append(0)
        elif tag in CELL_TAGS and self._table_stack:
            rows = self._table_stack[-1]["rows"]
            if not rows:
                rows.append(0)
            rows[-1] += 1

        style_pattern = self._style_property_pattern(attr_map.get("style", ""))
        if style_pattern:
            self.style_patterns[f"{tag}:{style_pattern}"] += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self.in_body and tag in STRUCTURAL_TAGS:
            self.sequence.append(f"/{tag}")
        if tag == "table" and self._table_stack:
            table = self._table_stack.pop()
            self.table_shapes.append(tuple(table["rows"]))
        if tag == "body":
            self.in_body = False


@dataclass(frozen=True)
class LayoutSignature:
    sequence: tuple[str, ...]
    table_shapes: tuple[tuple[int, ...], ...]
    component_counts: tuple[tuple[str, int], ...]
    style_patterns: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class SimilarPair:
    left: str
    right: str
    score: float


def extract_signature(html_text: str) -> LayoutSignature:
    """Create a normalized structural fingerprint from an HTML document."""
    parser = LayoutParser()
    parser.feed(html_text)
    parser.close()
    return LayoutSignature(
        sequence=tuple(parser.sequence),
        table_shapes=tuple(sorted(parser.table_shapes)),
        component_counts=tuple(sorted(parser.component_counts.items())),
        style_patterns=tuple(sorted(parser.style_patterns.items())),
    )


def _sequence_similarity(left: tuple, right: tuple) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, left, right, autojunk=False).ratio()


def _multiset_similarity(left_items: tuple[tuple[str, int], ...],
                         right_items: tuple[tuple[str, int], ...]) -> float:
    left = Counter(dict(left_items))
    right = Counter(dict(right_items))
    keys = set(left) | set(right)
    denominator = sum(max(left[key], right[key]) for key in keys)
    if denominator == 0:
        return 1.0
    numerator = sum(min(left[key], right[key]) for key in keys)
    return numerator / denominator


def similarity_score(left: LayoutSignature, right: LayoutSignature) -> float:
    """Weighted score; wording and literal color values do not affect the score."""
    sequence = _sequence_similarity(left.sequence, right.sequence)
    tables = _sequence_similarity(left.table_shapes, right.table_shapes)
    components = _multiset_similarity(left.component_counts, right.component_counts)
    styles = _multiset_similarity(left.style_patterns, right.style_patterns)
    score = 0.45 * sequence + 0.25 * tables + 0.20 * components + 0.10 * styles
    return round(score, 4)


def find_similar_pairs(
    signatures: dict[str, LayoutSignature], threshold: float = 0.88
) -> list[SimilarPair]:
    """Return pairs whose layout similarity reaches the configured threshold."""
    matches: list[SimilarPair] = []
    for (left_name, left), (right_name, right) in combinations(signatures.items(), 2):
        score = similarity_score(left, right)
        if score >= threshold:
            matches.append(SimilarPair(left_name, right_name, score))
    return sorted(matches, key=lambda item: item.score, reverse=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare HTML email layouts and flag likely reused templates."
    )
    parser.add_argument("html_files", nargs="+", help="Two or more HTML email files.")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.88,
        help="Similarity threshold from 0 to 1 (default: 0.88).",
    )
    args = parser.parse_args(argv)

    if not 0.0 <= args.threshold <= 1.0:
        parser.error("--threshold must be between 0 and 1")

    if len(args.html_files) < 2:
        print("[INFO] Provide at least two HTML files to compare batch diversity.")
        return 0

    signatures: dict[str, LayoutSignature] = {}
    for raw_path in args.html_files:
        path = Path(raw_path)
        if not path.is_file():
            print(f"[ERROR] File not found: {path}", file=sys.stderr)
            return 2
        try:
            signatures[str(path)] = extract_signature(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            print(f"[ERROR] Could not read {path}: {exc}", file=sys.stderr)
            return 2

    similar_pairs = find_similar_pairs(signatures, threshold=args.threshold)
    print(f"Compared {len(signatures)} email layouts; duplicate threshold: {args.threshold:.2f}")

    if similar_pairs:
        print("\n[FAIL] Potential template reuse detected:")
        for pair in similar_pairs:
            print(f"  {pair.left}  <->  {pair.right}: {pair.score:.2f}")
        print("\nRedesign the flagged email(s): change the content-block order and primary component,")
        print("not just wording, colors, or table labels.")
        return 1

    print("[PASS] No email-layout pair exceeded the similarity threshold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
