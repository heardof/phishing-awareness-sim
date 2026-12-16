#!/usr/bin/env python3
"""
Validator for authorized phishing awareness simulation HTML emails.

Checks that generated HTML emails:
1. Contain at least one <a> tag with a safe simulation placeholder href.
2. Contain no real external links, credential-harvesting forms, scripts,
   smuggling vectors, or zero-width character obfuscation.
3. Follow basic email-client HTML compatibility hygiene.
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

FORBIDDEN_TAGS = {
    "script",
    "form",
    "input",
    "textarea",
    "select",
    "iframe",
    "object",
    "embed",
    "applet",
    "foreignobject",
    "animate",
    "animatemotion",
    "animatetransform",
    "set",
    "use",
}

SAFE_SVG_TAGS = {
    "svg",
    "g",
    "path",
    "circle",
    "rect",
    "line",
    "polyline",
    "polygon",
    "title",
    "desc",
}

ZERO_WIDTH_CHARS = ("\u200b", "\u200c", "\u200d", "\ufeff", "\u2060")
PLACEHOLDER_RE = re.compile(r"(\{\{[^{}]+\}\}|\$\{[^{}]+\})")
SAFE_SYNTHETIC_HOSTS = ("example.com", "example.org", "example.net", "localhost")


def is_safe_href(href: str) -> tuple[bool, str]:
    """Return whether an <a> href value is a safe simulation placeholder."""
    value = href.strip()
    if not value:
        return False, "Empty href attribute"

    lower = value.lower()
    if lower.startswith(("javascript:", "vbscript:", "data:")):
        return False, f"Disallowed URI scheme in href: {value}"

    if value == "#" or PLACEHOLDER_RE.fullmatch(value) or value.startswith(("{{", "${")):
        return True, "Placeholder href"

    if lower.startswith("mailto:"):
        addr = value[7:].split("?")[0].strip()
        if PLACEHOLDER_RE.search(addr) or addr.endswith((".internal", "@example.com", "@example.org")):
            return True, "Safe mailto placeholder"
        return False, f"External mailto target must use a placeholder or .internal/example.com: {value}"

    parsed = urlparse(value)
    if parsed.scheme in ("http", "https"):
        host = (parsed.hostname or "").lower()
        if host in SAFE_SYNTHETIC_HOSTS or host.endswith((".internal", ".example", ".example.com")):
            return True, "Safe synthetic internal/example host"
        if PLACEHOLDER_RE.search(host):
            return True, "Parameterized host placeholder"
        return False, f"Real external URL is not allowed in simulation email href: {value}"

    return False, f"Unrecognized or unsafe href format: {value}"


class EmailSafetyParser(HTMLParser):
    """Parse HTML email to inspect tags, attributes, links, and SVG safety."""

    def __init__(self, pure_html: bool = True) -> None:
        super().__init__(convert_charrefs=True)
        self.pure_html = pure_html
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.anchors: list[dict[str, str]] = []
        self.has_table = False
        self.has_utf8_meta = False
        self.svg_count = 0
        self._svg_depth = 0
        self._in_anchor = False
        self._current_href = ""
        self._current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag_l in FORBIDDEN_TAGS:
            self.errors.append(f"Forbidden tag <{tag_l}> detected (disallowed for simulation safety/compatibility).")

        if tag_l == "svg":
            self.svg_count += 1
            self._svg_depth += 1
        elif self._svg_depth > 0 and tag_l not in SAFE_SVG_TAGS and tag_l not in FORBIDDEN_TAGS:
            self.errors.append(f"Disallowed tag <{tag_l}> inside <svg>; only static geometric SVG tags are permitted.")

        for attr_name, attr_val in attr_map.items():
            if attr_name.startswith("on"):
                self.errors.append(f"Inline event handler '{attr_name}' detected on <{tag_l}>.")
            val_l = attr_val.lower().strip()
            if attr_name in ("src", "href", "action", "xlink:href") and (
                "data:text/html" in val_l or val_l.startswith(("javascript:", "vbscript:"))
            ):
                self.errors.append(f"Disallowed URI in {attr_name} on <{tag_l}>.")

        if tag_l == "table":
            self.has_table = True

        if tag_l == "meta":
            charset = attr_map.get("charset", "").lower()
            content = attr_map.get("content", "").lower()
            if charset == "utf-8" or "charset=utf-8" in content:
                self.has_utf8_meta = True

        if tag_l == "link" and attr_map.get("rel", "").lower() == "stylesheet":
            self.warnings.append("External <link rel='stylesheet'> detected; email clients often strip external CSS.")

        if tag_l == "img":
            src = attr_map.get("src", "").strip()
            msg = f"<img> tag detected (src={src!r}); pure-HTML mode recommends code-drawn <table>/static-<svg> icons instead."
            if self.pure_html:
                self.errors.append(msg)
            else:
                self.warnings.append(msg)

        if tag_l == "a":
            href = attr_map.get("href", "")
            ok, reason = is_safe_href(href)
            if not ok:
                self.errors.append(f"Unsafe <a> link: {reason}")
            self._in_anchor = True
            self._current_href = href
            self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._in_anchor:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "svg" and self._svg_depth > 0:
            self._svg_depth -= 1
        if tag_l == "a" and self._in_anchor:
            text = " ".join("".join(self._current_text).split())
            self.anchors.append({"href": self._current_href, "text": text})
            self._in_anchor = False
            self._current_href = ""
            self._current_text = []


def validate_html(html_text: str, pure_html: bool = True) -> tuple[list[str], list[str], list[dict[str, str]]]:
    """Validate an HTML simulation email and return (errors, warnings, anchors)."""
    parser = EmailSafetyParser(pure_html=pure_html)
    parser.feed(html_text)
    parser.close()

    errors = list(parser.errors)
    warnings = list(parser.warnings)

    for ch in ZERO_WIDTH_CHARS:
        if ch in html_text:
            errors.append(f"Zero-width obfuscation character U+{ord(ch):04X} detected.")

    if not parser.anchors:
        errors.append("No <a> tag found; simulation email must contain at least one parameterized <a> link.")

    if "<!doctype html" not in html_text.lower():
        warnings.append("Missing <!DOCTYPE html> declaration.")
    if not parser.has_utf8_meta:
        warnings.append("Missing <meta charset=\"UTF-8\"> declaration.")
    if not parser.has_table:
        warnings.append("No <table> layout detected; table-based layout is recommended for Outlook/Webmail.")

    return errors, warnings, parser.anchors


def main(argv: list[str]) -> int:
    arg_parser = argparse.ArgumentParser(description="Validate simulation HTML email safety and structure.")
    arg_parser.add_argument("html_file", help="Path to generated HTML email file.")
    arg_parser.add_argument(
        "--allow-img",
        action="store_true",
        help="Allow <img> tags (by default pure-HTML no-<img> mode is enforced).",
    )
    args = arg_parser.parse_args(argv)

    target = Path(args.html_file)
    if not target.is_file():
        print(f"[ERROR] File not found: {target}", file=sys.stderr)
        return 2

    content = target.read_text(encoding="utf-8")
    errors, warnings, anchors = validate_html(content, pure_html=not args.allow_img)

    print(f"=== Simulation Email Validation: {target.name} ===")
    print(f"Found {len(anchors)} <a> link(s):")
    for idx, anchor in enumerate(anchors, start=1):
        label = anchor["text"] or "<non-text/icon>"
        print(f"  {idx}. text={label!r} -> href={anchor['href']!r}")

    if warnings:
        print("\nWarnings:")
        for w in warnings:
            print(f"  [WARN] {w}")

    if errors:
        print("\nErrors:")
        for e in errors:
            print(f"  [FAIL] {e}")
        return 1

    print("\n[PASS] All safety and structure checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
