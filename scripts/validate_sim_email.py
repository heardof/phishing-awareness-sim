#!/usr/bin/env python3
"""Safety and layout validator for authorized internal awareness-simulation emails."""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


FORBIDDEN_TAGS = {
    "script", "form", "input", "textarea", "select", "button",
    "iframe", "object", "embed", "applet", "foreignobject",
    "animate", "animatemotion", "animatetransform", "set", "use",
    "video", "audio", "source", "track", "base", "link", "center",
}
SAFE_SVG_TAGS = {
    "svg", "g", "path", "circle", "rect", "line", "polyline",
    "polygon", "title", "desc",
}
ZERO_WIDTH_CHARS = ("\u200b", "\u200c", "\u200d", "\ufeff", "\u2060")
RESOURCE_ATTRIBUTES = {
    "src", "srcset", "poster", "background", "data", "action",
    "formaction", "manifest", "xlink:href",
}
RAW_HTTP_URL_RE = re.compile(r"""https?://[^\s"'<>]+""", re.IGNORECASE)
UNRESOLVED_TEMPLATE_RE = re.compile(r"(\{\{[^{}]+\}\}|\$\{[^{}]+\}|\[\[[^\]]+\]\])")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x20\x7f]")
CSS_EXTERNAL_OR_ACTIVE_RE = re.compile(
    r"url\s*\(|@import\b|@font-face\b|expression\s*\(|"
    r"behavior\s*:|-moz-binding",
    re.IGNORECASE,
)
CSS_NON_LEFT_ALIGNMENT_RE = re.compile(
    r"text-align\s*:\s*(?:center|right|end)\b|"
    r"margin(?:-left|-right)?\s*:\s*(?:0\s+)?auto\b",
    re.IGNORECASE,
)
CSS_UNSAFE_LAYOUT_RE = re.compile(
    r"display\s*:\s*(?:flex|grid)\b|"
    r"position\s*:\s*(?:absolute|fixed)\b|"
    r"float\s*:\s*(?:left|right)\b|"
    r"justify-content\s*:\s*center\b|"
    r"align-items\s*:\s*center\b",
    re.IGNORECASE,
)


def _is_internal_host(host: str, allowed_hosts: set[str]) -> bool:
    """Only accept hostnames explicitly configured as company-owned destinations."""
    return host.rstrip(".").lower() in allowed_hosts


def is_safe_href(href: str, allowed_hosts: set[str] | None = None) -> tuple[bool, str]:
    """Accept only absolute HTTPS URLs on an explicitly allowlisted company host."""
    allowed_hosts = {host.rstrip(".").lower() for host in (allowed_hosts or set())}
    value = (href or "").strip()
    if not value:
        return False, "Empty href attribute"
    if value == "link":
        return True, "Approved fixed href=link value"
    if CONTROL_CHARS_RE.search(value):
        return False, "Control characters or whitespace are not allowed in href"
    if "{{" in value or "}}" in value or "${" in value or "[[" in value or "]]" in value:
        return False, "Template variables and link placeholders are not allowed"

    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").rstrip(".").lower()
        port = parsed.port
    except ValueError:
        return False, "Malformed URL or invalid port"

    if parsed.scheme.lower() != "https":
        return False, "Only HTTPS internal simulation URLs are allowed"
    if not host:
        return False, "URL must include an internal hostname"
    if parsed.username is not None or parsed.password is not None:
        return False, "User information in URLs is not allowed"
    if not _is_internal_host(host, allowed_hosts):
        return False, f"Host is not an explicitly approved company host: {host}"
    if port is not None and not (1 <= port <= 65535):
        return False, "Invalid URL port"
    return True, "Approved company-owned internal URL"


class EmailSafetyParser(HTMLParser):
    """Inspect HTML tags, anchor syntax, embedded resources, CSS and alignment."""

    def __init__(self, allowed_hosts: set[str] | None = None) -> None:
        super().__init__(convert_charrefs=True)
        self.allowed_hosts = allowed_hosts or set()
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.anchors: list[dict[str, str]] = []
        self.has_table = False
        self.has_utf8_meta = False
        self._svg_depth = 0
        self._in_style = False
        self._current_anchor: dict[str, str] | None = None

    def _inspect_css(self, css: str, location: str) -> None:
        if CSS_EXTERNAL_OR_ACTIVE_RE.search(css):
            self.errors.append(
                f"External or active CSS construct detected in {location}; "
                "remote resources and active CSS are not permitted."
            )
        if CSS_NON_LEFT_ALIGNMENT_RE.search(css):
            self.errors.append(
                f"Non-left alignment or centered container detected in {location}."
            )
        if CSS_UNSAFE_LAYOUT_RE.search(css):
            self.errors.append(
                f"Non-email-safe centered/floating layout detected in {location}."
            )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        raw_tag = self.get_starttag_text() or ""

        if tag_l in FORBIDDEN_TAGS:
            self.errors.append(f"Forbidden tag <{tag_l}> detected.")

        if tag_l == "img":
            self.errors.append(
                "Image tags are not allowed; use text or optional inline table-based icons."
            )

        if tag_l == "svg":
            self._svg_depth += 1
        elif self._svg_depth > 0 and tag_l not in SAFE_SVG_TAGS:
            self.errors.append(
                f"Disallowed tag <{tag_l}> inside SVG; only static geometric tags are allowed."
            )

        if tag_l == "table":
            self.has_table = True
            if attr_map.get("role", "").lower() != "presentation":
                self.warnings.append(
                    "A layout table is missing role=\"presentation\"."
                )

        if tag_l == "meta":
            charset = attr_map.get("charset", "").lower()
            content = attr_map.get("content", "").lower()
            if charset == "utf-8" or "charset=utf-8" in content:
                self.has_utf8_meta = True
            if attr_map.get("http-equiv", "").lower() == "refresh":
                self.errors.append("Meta refresh redirects are not allowed.")

        if tag_l == "style":
            self._in_style = True

        if "align" in attr_map and attr_map["align"].strip().lower() in {"center", "right"}:
            self.errors.append(
                f"Non-left alignment detected: {tag_l} align={attr_map['align']!r}."
            )
        if attr_map.get("dir", "").strip().lower() == "rtl":
            self.errors.append(f"Right-to-left direction is not allowed on <{tag_l}>.")

        for attr_name, attr_value in attrs:
            name = (attr_name or "").lower()
            value = attr_value or ""
            lower_value = value.strip().lower()

            if name.startswith("on"):
                self.errors.append(
                    f"Inline event handler '{name}' detected on <{tag_l}>."
                )
            if name in RESOURCE_ATTRIBUTES and value.strip():
                self.errors.append(
                    f"Resource/redirect attribute '{name}' is not allowed on <{tag_l}>."
                )
            if name == "style":
                self._inspect_css(value, f"style attribute on <{tag_l}>")
            if name in {"href", "xlink:href"} and lower_value.startswith(
                ("javascript:", "vbscript:", "data:")
            ):
                self.errors.append(
                    f"Disallowed URI scheme in {name} on <{tag_l}>."
                )

        if tag_l == "a":
            href_items = [
                value or "" for key, value in attrs if (key or "").lower() == "href"
            ]
            if len(href_items) != 1:
                self.errors.append(
                    "Each <a> tag must contain exactly one href attribute."
                )
                href = href_items[0] if href_items else ""
            else:
                href = href_items[0]

            quoted_href = re.search(
                r"""(?:^|\s)href\s*=\s*(?:"[^"]*"|'[^']*')""",
                raw_tag,
                re.IGNORECASE | re.DOTALL,
            )
            if not quoted_href:
                self.errors.append(
                    "The href attribute on every <a> tag must be quoted."
                )

            ok, reason = is_safe_href(href, self.allowed_hosts)
            if not ok:
                self.errors.append(f"Unsafe <a> href: {reason}.")

            if self._current_anchor is not None:
                self.errors.append("Nested <a> tags are not allowed.")
            self._current_anchor = {
                "href": href,
                "text": "",
                "aria_label": attr_map.get("aria-label", "").strip(),
                "target": attr_map.get("target", "").strip().lower(),
                "rel": attr_map.get("rel", "").lower(),
            }

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._inspect_css(data, "<style> block")
        if self._current_anchor is not None:
            self._current_anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "svg" and self._svg_depth > 0:
            self._svg_depth -= 1
        if tag_l == "style":
            self._in_style = False
        if tag_l == "a" and self._current_anchor is not None:
            anchor = self._current_anchor
            text = " ".join(anchor["text"].split())
            label = anchor["aria_label"]
            if not text and not label:
                self.errors.append(
                    "Every <a> tag must contain visible text or an aria-label."
                )
            if anchor["target"] == "_blank":
                rel_tokens = set(anchor["rel"].split())
                if not {"noopener", "noreferrer"}.issubset(rel_tokens):
                    self.warnings.append(
                        "An anchor with target=\"_blank\" should use "
                        "rel=\"noopener noreferrer\"."
                    )
            self.anchors.append({"href": anchor["href"], "text": text or label})
            self._current_anchor = None


def validate_html(
    html_text: str,
    allowed_hosts: set[str] | None = None,
) -> tuple[list[str], list[str], list[dict[str, str]]]:
    """Return (errors, warnings, anchors) for an email HTML document."""
    parser = EmailSafetyParser(allowed_hosts=allowed_hosts)
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:  # Defensive: malformed input must fail closed.
        parser.errors.append(f"HTML parsing failed: {exc}")

    errors = list(parser.errors)
    warnings = list(parser.warnings)

    for char in ZERO_WIDTH_CHARS:
        if char in html_text:
            errors.append(
                f"Zero-width obfuscation character U+{ord(char):04X} detected."
            )

    if UNRESOLVED_TEMPLATE_RE.search(html_text):
        errors.append("Unresolved template variable or placeholder detected in HTML.")

    for match in RAW_HTTP_URL_RE.finditer(html_text):
        candidate = match.group(0).rstrip(".,;:)]}")
        ok, reason = is_safe_href(candidate, allowed_hosts or set())
        if not ok:
            errors.append(f"Unapproved URL found in HTML content: {reason}.")

    if not parser.anchors:
        errors.append("No <a> tag found; at least one internal simulation link is required.")
    if "<!doctype html" not in html_text.lower():
        errors.append("Missing <!DOCTYPE html> declaration.")
    if not parser.has_utf8_meta:
        errors.append("Missing <meta charset=\"UTF-8\"> declaration.")
    if not parser.has_table:
        errors.append("No <table> layout detected; table layout is required for email clients.")

    return errors, warnings, parser.anchors


def main(argv: list[str]) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Validate safety, internal links and left-aligned email HTML."
    )
    arg_parser.add_argument("html_file", help="Path to generated HTML email.")
    arg_parser.add_argument(
        "--allowed-host",
        action="append",
        default=[],
        help="Explicitly allow a company-owned internal hostname (repeatable).",
    )
    args = arg_parser.parse_args(argv)

    target = Path(args.html_file)
    if not target.is_file():
        print(f"[ERROR] File not found: {target}", file=sys.stderr)
        return 2

    try:
        content = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"[ERROR] Could not read UTF-8 HTML: {exc}", file=sys.stderr)
        return 2

    allowed_hosts = {host.strip().lower().rstrip(".") for host in args.allowed_host if host.strip()}
    errors, warnings, anchors = validate_html(
        content,
        allowed_hosts=allowed_hosts,
    )

    print(f"=== Simulation Email Validation: {target.name} ===")
    print(f"Found {len(anchors)} <a> link(s):")
    for index, anchor in enumerate(anchors, start=1):
        print(f"  {index}. text={anchor['text']!r} -> href={anchor['href']!r}")

    if warnings:
        print("\nWarnings:")
        for warning in warnings:
            print(f"  [WARN] {warning}")
    if errors:
        print("\nErrors:")
        for error in errors:
            print(f"  [FAIL] {error}")
        return 1

    print("\n[PASS] Safety and left-aligned layout checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
