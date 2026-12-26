#!/usr/bin/env python3
"""Strict validator for authorized awareness-simulation email HTML.

Enforces the fixed href="link" anchor, left alignment, and a self-contained
HTML + inline-CSS document with no remote resources or image/vector assets.
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


FORBIDDEN_TAGS = {
    "script", "form", "input", "textarea", "select", "button",
    "iframe", "object", "embed", "applet", "foreignobject",
    "animate", "animatemotion", "animatetransform", "set", "use",
    "video", "audio", "source", "track", "base", "link",
    "svg", "img", "picture", "canvas", "portal",
    "fencedframe", "map", "area",
}
RESOURCE_ATTRIBUTES = {
    "src", "srcset", "poster", "background", "data", "action",
    "formaction", "manifest", "xlink:href",
}
RAW_URL_RE = re.compile(
    r"(?:https?:)?//[^\s\"'<>]+|\bwww\.[^\s\"'<>]+",
    re.IGNORECASE,
)
UNRESOLVED_TEMPLATE_RE = re.compile(
    r"(\{\{[^{}]+\}\}|\x24\{[^{}]+\}|\[\[[^\]]+\]\])"
)
UNRESOLVED_FIELD_PLACEHOLDER_RE = re.compile(
    r"\[(?:金额|税额|价税合计|发票号(?:码)?|开票日期|购买方|销售方|订单号|"
    r"业务编号|项目名称|数量|单价|税率|收件人|公司名称|联系人|部门|日期|时间|"
    r"请填写[^\]]*|待填写[^\]]*|待补充[^\]]*|placeholder|amount|invoice\s*number|date)\]",
    re.IGNORECASE,
)
ZERO_WIDTH_CHARS = tuple(chr(code) for code in (0x200B, 0x200C, 0x200D, 0xFEFF, 0x2060))
MANUAL_EXTERNAL_WARNING_RE = re.compile(r"(?:外部邮件提醒|本邮件来自企业外部|此邮件来自企业外部)", re.IGNORECASE)
MANUAL_ANTI_PHISHING_BANNER_RE = re.compile(r"(?:切勿|不要|请勿)提供.{0,12}(?:账号|账户|密码|验证码)", re.IGNORECASE)
UNWANTED_BRAND_MASTHEAD_RE = re.compile(r"(?:青柚焕新|换新补贴服务平台)", re.IGNORECASE)
BODY_PRIMARY_HEADING_TAGS = {"h1"}
UNWANTED_STANDALONE_STATUS_LABEL_RE = re.compile(
    r"<(?:strong|b|span)\b[^>]*>\s*待确认(?:&nbsp;|\s)*\s*</(?:strong|b|span)>",
    re.IGNORECASE,
)
CSS_EXTERNAL_OR_ACTIVE_RE = re.compile(
    r"url\s*\(|@import\b|@font-face\b|expression\s*\(|"
    r"behavior\s*:|-moz-binding|image-set\s*\(",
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

CSS_STYLE_BLOCK_MAX_CHARS = 16384
CSS_ALLOWED_PROPERTIES = {
    "background", "background-color", "border", "border-bottom",
    "border-bottom-color", "border-bottom-style", "border-bottom-width",
    "border-collapse", "border-color", "border-left", "border-left-color",
    "border-left-style", "border-left-width", "border-radius", "border-right",
    "border-right-color", "border-right-style", "border-right-width",
    "border-spacing", "border-style", "border-top", "border-top-color",
    "border-top-style", "border-top-width", "border-width", "box-sizing",
    "color", "display", "font", "font-family", "font-size", "font-style",
    "font-weight", "height", "letter-spacing", "line-height", "list-style-type",
    "margin", "margin-bottom", "margin-left", "margin-right", "margin-top",
    "max-height", "max-width", "min-height", "min-width",
    "mso-table-lspace", "mso-table-rspace", "padding", "padding-bottom",
    "padding-left", "padding-right", "padding-top", "text-align",
    "text-decoration", "text-transform", "vertical-align", "white-space",
    "width", "word-break", "word-wrap", "overflow-wrap",
}
CSS_SELECTOR_TOKEN_RE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9_-]*|\.[a-zA-Z_][a-zA-Z0-9_-]*|#[a-zA-Z_][a-zA-Z0-9_-]*)$")
CSS_MEDIA_CONDITION_RE = re.compile(
    r"^(?:(?:only\s+)?(?:screen|all))"
    r"(?:\s+and\s+\((?:min|max)-(?:device-)?width\s*:\s*\d{2,4}px\))*$",
    re.IGNORECASE,
)
CSS_DISPLAY_VALUES = {"block", "inline", "inline-block", "table", "table-row", "table-cell", "none"}



def is_safe_href(href: str) -> tuple[bool, str]:
    """Accept only the user's exact fixed anchor value."""
    if href != "link":
        return False, 'The only permitted href value is exactly "link"'
    return True, 'Approved fixed href="link" value'


class EmailSafetyParser(HTMLParser):
    """Inspect HTML tags, attributes, inline CSS, anchors, and alignment."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.anchors: list[dict[str, str]] = []
        self.has_table = False
        self.has_utf8_meta = False
        self.body_text: list[str] = []
        self.in_body = False
        self.in_head = False
        self._style_depth = 0
        self._style_buffer: list[str] = []
        self._style_total_chars = 0
        self._current_anchor: dict[str, str] | None = None

    def _inspect_css(self, css: str, location: str, check_properties: bool = True) -> None:
        if CSS_EXTERNAL_OR_ACTIVE_RE.search(css):
            self.errors.append(
                f"External resource or active CSS detected in {location}; "
                "only self-contained inline CSS is permitted."
            )
        if check_properties:
            for declaration in css.split(";"):
                if ":" not in declaration:
                    continue
                property_name = declaration.split(":", 1)[0].strip().lower()
                if property_name and property_name not in CSS_ALLOWED_PROPERTIES:
                    self.errors.append(
                        f"CSS property {property_name!r} is not in the email-safe CSS allowlist ({location})."
                    )
        if re.search(r"(?:linear|radial|conic)-gradient\s*\(", css, re.IGNORECASE):
            self.errors.append(f"CSS gradients are not a reliable email-client fallback ({location}).")
        if CSS_NON_LEFT_ALIGNMENT_RE.search(css):
            self.errors.append(
                f"Non-left alignment or centered container detected in {location}."
            )
        if CSS_UNSAFE_LAYOUT_RE.search(css):
            self.errors.append(
                f"Non-email-safe centered/floating layout detected in {location}."
            )

    @staticmethod
    def _matching_brace(source: str, opening: int) -> int:
        depth = 0
        for index in range(opening, len(source)):
            if source[index] == "{":
                depth += 1
            elif source[index] == "}":
                depth -= 1
                if depth == 0:
                    return index
        return -1

    def _inspect_stylesheet(self, css: str) -> None:
        """Allow a deliberately small, email-safe CSS subset in <head>."""
        if len(css) > CSS_STYLE_BLOCK_MAX_CHARS:
            self.errors.append(
                f"Embedded CSS exceeds {CSS_STYLE_BLOCK_MAX_CHARS} characters; "
                "keep the Gmail style block within its documented limit."
            )
        cleaned = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
        self._inspect_css(cleaned, "<style> block", check_properties=False)

        def parse_rules(source: str, location: str) -> None:
            index = 0
            while index < len(source):
                while index < len(source) and (source[index].isspace() or source[index] == ";"):
                    index += 1
                if index >= len(source):
                    break

                opening = source.find("{", index)
                if opening < 0:
                    if source[index:].strip():
                        self.errors.append(f"Malformed CSS rule in {location}.")
                    return
                prelude = source[index:opening].strip()
                closing = self._matching_brace(source, opening)
                if closing < 0:
                    self.errors.append(f"Unclosed CSS block in {location}.")
                    return
                block = source[opening + 1:closing]

                if prelude.lower().startswith("@media"):
                    condition = prelude[6:].strip()
                    if not CSS_MEDIA_CONDITION_RE.fullmatch(condition):
                        self.errors.append(
                            f"Unsupported media query in {location}: {condition!r}. "
                            "Use only screen/all with min-width or max-width in px."
                        )
                    parse_rules(block, f"{location} @media")
                elif prelude.startswith("@"):
                    self.errors.append(
                        f"Unsupported CSS at-rule in {location}: {prelude!r}."
                    )
                else:
                    selectors = [part.strip() for part in prelude.split(",")]
                    for selector in selectors:
                        tokens = selector.split()
                        if not tokens or not all(CSS_SELECTOR_TOKEN_RE.fullmatch(token) for token in tokens):
                            self.errors.append(
                                f"Unsupported CSS selector in {location}: {selector!r}. "
                                "Use simple element, class, or id selectors only."
                            )
                            break

                    for declaration in block.split(";"):
                        declaration = declaration.strip()
                        if not declaration:
                            continue
                        if ":" not in declaration:
                            self.errors.append(f"Malformed CSS declaration in {location}: {declaration!r}.")
                            continue
                        prop, value = declaration.split(":", 1)
                        prop = prop.strip().lower()
                        value = value.strip()
                        if prop not in CSS_ALLOWED_PROPERTIES:
                            self.errors.append(
                                f"CSS property {prop!r} is not in the email-safe embedded CSS allowlist."
                            )
                        if prop == "display" and value.lower().replace("!important", "").strip() not in CSS_DISPLAY_VALUES:
                            self.errors.append(f"Unsupported display value in embedded CSS: {value!r}.")
                        if not value:
                            self.errors.append(f"Empty CSS value for {prop!r} in {location}.")

                index = closing + 1

        parse_rules(cleaned, "<style> block")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l == "head":
            self.in_head = True
        if tag_l == "body":
            self.in_body = True
        raw_tag = self.get_starttag_text() or ""
        attr_names = [(key or "").lower() for key, _ in attrs]
        attr_map = {key.lower(): (value or "") for key, value in attrs}

        if tag_l in FORBIDDEN_TAGS:
            self.errors.append(
                f"Forbidden tag <{tag_l}> detected; pure HTML + inline CSS mode is required."
            )

        if tag_l == "style":
            if not self.in_head:
                self.errors.append("Embedded <style> blocks are allowed only inside <head>.")
            style_type = attr_map.get("type", "").strip().lower()
            if style_type not in {"", "text/css"}:
                self.errors.append("Embedded <style> must use type=text/css when a type is specified.")
            self._style_depth += 1
            self._style_buffer = []

        if tag_l in BODY_PRIMARY_HEADING_TAGS:
            self.errors.append(
                "Do not add a primary mail title inside the body; keep the Subject in email metadata."
            )

        if tag_l == "table":
            self.has_table = True
            if attr_map.get("role", "").lower() != "presentation":
                self.warnings.append('A layout table is missing role="presentation".')

        if tag_l == "meta":
            charset = attr_map.get("charset", "").lower()
            content = attr_map.get("content", "").lower()
            if charset == "utf-8" or "charset=utf-8" in content:
                self.has_utf8_meta = True
            if attr_map.get("http-equiv", "").lower() == "refresh":
                self.errors.append("Meta refresh redirects are not allowed.")

        if tag_l != "a" and "href" in attr_names:
            self.errors.append(f"href attributes are only allowed on <a>, not on <{tag_l}>.")

        if "align" in attr_map and attr_map["align"].strip().lower() in {"center", "right"}:
            self.errors.append(
                f"Non-left alignment detected: <{tag_l}> align={attr_map['align']!r}."
            )
        if attr_map.get("dir", "").strip().lower() == "rtl":
            self.errors.append(f"Right-to-left direction is not allowed on <{tag_l}>.")

        for attr_name, attr_value in attrs:
            name = (attr_name or "").lower()
            value = attr_value or ""
            if name.startswith("on"):
                self.errors.append(
                    f"Inline event handler '{name}' detected on <{tag_l}>."
                )
            if name in RESOURCE_ATTRIBUTES:
                self.errors.append(
                    f"Resource/redirect attribute '{name}' is not allowed on <{tag_l}>."
                )
            if name == "style":
                self._inspect_css(value, f"style attribute on <{tag_l}>")
            if name == "href" and tag_l == "a" and value.lower().startswith(
                ("javascript:", "vbscript:", "data:")
            ):
                self.errors.append(f"Executable or data URI is not permitted in href on <{tag_l}>.")

        if tag_l == "a":
            href_items = [
                value or "" for key, value in attrs if (key or "").lower() == "href"
            ]
            if len(href_items) != 1:
                self.errors.append("Each <a> tag must contain exactly one href attribute.")
                href = href_items[0] if href_items else ""
            else:
                href = href_items[0]

            exact_syntax = re.search(r'(?:^|\s)href="link"(?=\s|>)', raw_tag)
            if not exact_syntax:
                self.errors.append(
                    'Every anchor must contain the exact, double-quoted attribute href="link".'
                )

            ok, reason = is_safe_href(href)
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
        if self._style_depth:
            self._style_buffer.append(data)
            return
        if self.in_body:
            self.body_text.append(data)
        if self._current_anchor is not None:
            self._current_anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "style" and self._style_depth:
            css = "".join(self._style_buffer)
            self._style_total_chars += len(css)
            self._inspect_stylesheet(css)
            self._style_buffer = []
            self._style_depth = 0
        if tag_l == "head":
            self.in_head = False
        if tag_l == "body":
            self.in_body = False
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
                        'An anchor with target="_blank" should use rel="noopener noreferrer".'
                    )
            self.anchors.append({"href": anchor["href"], "text": text or label})
            self._current_anchor = None


def validate_html(
    html_text: str,
    subject: str | None = None,
    require_link: bool = False,
) -> tuple[list[str], list[str], list[dict[str, str]]]:
    """Return (errors, warnings, anchors) for a self-contained email document.

    Zero, one, or multiple anchors are allowed by default. When an anchor exists,
    its fixed href and accessible visible label are validated individually.
    Set require_link=True only when the email specification requires a link.
    When Subject is supplied, reject an exact duplicate in the rendered body.
    """
    # The validator accepts an HTML file, not a chat transcript or Markdown wrapper.
    stripped = html_text.strip()
    if not stripped.lower().startswith("<!doctype html"):
        output_errors = [
            "HTML file must start with <!DOCTYPE html>; do not include metadata labels or Markdown fences."
        ]
    else:
        output_errors = []
    if re.search(r"^\s*```", html_text, re.MULTILINE):
        output_errors.append("Markdown code fences are presentation syntax and must not be stored in the HTML file.")
    doctype_index = html_text.lower().find("<!doctype html")
    if doctype_index > 0 and html_text[:doctype_index].strip():
        output_errors.append("Remove all delivery metadata and explanatory text before the HTML document.")
    parser = EmailSafetyParser()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:  # Fail closed on malformed HTML.
        parser.errors.append(f"HTML parsing failed: {exc}")

    if parser._style_depth:
        parser.errors.append("Unclosed <style> block; embedded CSS must be properly closed inside <head>.")

    errors = list(output_errors) + list(parser.errors)
    warnings = list(parser.warnings)

    if parser._style_total_chars > CSS_STYLE_BLOCK_MAX_CHARS:
        errors.append(
            f"Total embedded CSS exceeds {CSS_STYLE_BLOCK_MAX_CHARS} characters."
        )

    if subject:
        normalized_subject = " ".join(subject.split()).casefold()
        normalized_body = " ".join(" ".join(parser.body_text).split()).casefold()
        if normalized_subject and normalized_subject in normalized_body:
            errors.append("Email Subject is duplicated in the message body; keep it only in Subject metadata.")

    for char in ZERO_WIDTH_CHARS:
        if char in html_text:
            errors.append(
                f"Zero-width obfuscation character U+{ord(char):04X} detected."
            )

    if UNRESOLVED_TEMPLATE_RE.search(html_text) or UNRESOLVED_FIELD_PLACEHOLDER_RE.search(html_text):
        errors.append(
            "Unresolved template variable or field placeholder detected in HTML; "
            "complete the field with supported facts or synthetic simulation data, or remove the row."
        )

    if MANUAL_EXTERNAL_WARNING_RE.search(html_text):
        errors.append("Do not hardcode an external-sender warning banner in the email body; retain gateway/client-injected warnings separately.")
    if MANUAL_ANTI_PHISHING_BANNER_RE.search(html_text):
        errors.append("Do not append generic anti-phishing training advice to the simulation email body; place education content in the post-exercise debrief.")
    if UNWANTED_BRAND_MASTHEAD_RE.search(html_text):
        errors.append("Do not generate a decorative brand/platform masthead; omit the entire brand-and-service header block.")
    if UNWANTED_STANDALONE_STATUS_LABEL_RE.search(html_text):
        errors.append("Do not add a standalone decorative status label such as '待确认'; omit the complete status strip.")

    for match in RAW_URL_RE.finditer(html_text):
        errors.append(
            f"External or network URL is not permitted in email HTML: {match.group(0)!r}."
        )

    if require_link and not parser.anchors:
        errors.append('This email requires at least one link using the exact fixed <a href="link"> form.')
    if "<!doctype html" not in html_text.lower():
        errors.append("Missing <!DOCTYPE html> declaration.")
    if not parser.has_utf8_meta:
        errors.append('Missing <meta charset="UTF-8"> declaration.')
    if not parser.has_table:
        errors.append("No <table> layout detected; table layout is required for email clients.")

    return errors, warnings, parser.anchors


def main(argv: list[str]) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Validate pure-HTML email safety, exact href, and left alignment."
    )
    arg_parser.add_argument("html_file", help="Path to generated HTML email file.")
    arg_parser.add_argument(
        "--subject",
        help="Optional Subject value; when supplied, reject an exact duplicate in the HTML body.",
    )
    arg_parser.add_argument(
        "--require-link",
        action="store_true",
        help="Require at least one anchor; by default, zero or more links are allowed.",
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

    errors, warnings, anchors = validate_html(
        content, subject=args.subject, require_link=args.require_link
    )

    print(f"=== Pure HTML Simulation Email Validation: {target.name} ===")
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

    print("\n[PASS] Pure HTML and left-aligned layout checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
