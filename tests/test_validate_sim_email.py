"""Regression tests for strict pure-HTML awareness email validation."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_sim_email import validate_html  # noqa: E402


def document(body: str, extra_head: str = "") -> str:
    return (
        '<!DOCTYPE html><html><head><meta charset="UTF-8">'
        + extra_head
        + '</head><body><table role="presentation" cellpadding="0" cellspacing="0" border="0">'
        '<tr><td align="left" style="text-align:left;">'
        + body
        + "</td></tr></table></body></html>"
    )


def anchor(attrs: str = '', text: str = "查看通知") -> str:
    return f'<a href="link"{attrs}>{text}</a>'


class ValidateSimulationEmailTests(unittest.TestCase):
    def assert_rejected(self, html: str, expected: str) -> None:
        errors, _, _ = validate_html(html)
        self.assertTrue(any(expected in error for error in errors), errors)

    def test_accepts_exact_fixed_href_link(self) -> None:
        errors, _, anchors = validate_html(document(anchor()))
        self.assertEqual(errors, [])
        self.assertEqual(anchors, [{"href": "link", "text": "查看通知"}])

    def test_accepts_inline_css_and_table_drawn_logo(self) -> None:
        html = document(
            '<table role="presentation"><tr><td style="background:#244A80;color:#fff;'
            'font-weight:bold;padding:8px;">AC</td><td>Service Desk</td></tr></table>'
            + anchor()
        )
        errors, _, _ = validate_html(html)
        self.assertEqual(errors, [])

    def test_rejects_absolute_http_href(self) -> None:
        self.assert_rejected(
            document('<a href="https://example.com/x">查看</a>'),
            "exact, double-quoted attribute href",
        )

    def test_rejects_absolute_https_href(self) -> None:
        self.assert_rejected(
            document('<a href="https://company.example/x">查看</a>'),
            'only permitted href value is exactly "link"',
        )

    def test_rejects_relative_path_href(self) -> None:
        self.assert_rejected(
            document('<a href="/notice">查看</a>'),
            'only permitted href value is exactly "link"',
        )

    def test_rejects_hash_href(self) -> None:
        self.assert_rejected(document('<a href="#">查看</a>'), "exact, double-quoted")

    def test_rejects_single_quoted_href(self) -> None:
        self.assert_rejected(document("<a href='link'>查看</a>"), "exact, double-quoted")

    def test_rejects_unquoted_href(self) -> None:
        self.assert_rejected(document("<a href=link>查看</a>"), "exact, double-quoted")

    def test_rejects_whitespace_around_fixed_href_value(self) -> None:
        self.assert_rejected(
            document('<a href=" link">查看</a>'),
            'only permitted href value is exactly "link"',
        )

    def test_rejects_href_attribute_with_spacing_variation(self) -> None:
        self.assert_rejected(
            document('<a href = "link">查看</a>'),
            "exact, double-quoted",
        )

    def test_rejects_duplicate_href(self) -> None:
        self.assert_rejected(
            document('<a href="link" href="link">查看</a>'),
            "exactly one href attribute",
        )

    def test_rejects_empty_anchor_text(self) -> None:
        self.assert_rejected(document(anchor(text="")), "visible text or an aria-label")

    def test_accepts_aria_label(self) -> None:
        errors, _, anchors = validate_html(
            document('<a href="link" aria-label="查看通知"></a>')
        )
        self.assertEqual(errors, [])
        self.assertEqual(anchors[0]["text"], "查看通知")

    def test_warns_about_target_blank_without_safe_rel(self) -> None:
        errors, warnings, _ = validate_html(
            document(anchor(' target="_blank"'))
        )
        self.assertEqual(errors, [])
        self.assertTrue(any("noopener noreferrer" in item for item in warnings))

    def test_rejects_script_and_event_handler(self) -> None:
        self.assert_rejected(
            document('<script>alert(1)</script><div onclick="run()">文字</div>' + anchor()),
            "Forbidden tag <script>",
        )
        self.assert_rejected(
            document('<div onmouseover="run()">文字</div>' + anchor()),
            "Inline event handler",
        )

    def test_rejects_form_controls(self) -> None:
        self.assert_rejected(
            document('<form><input type="password"></form>' + anchor()),
            "Forbidden tag <form>",
        )

    def test_rejects_iframe(self) -> None:
        self.assert_rejected(document('<iframe src="x"></iframe>' + anchor()), "Forbidden tag <iframe>")

    def test_rejects_img_even_with_local_name(self) -> None:
        self.assert_rejected(document('<img alt="logo">' + anchor()), "Forbidden tag <img>")

    def test_rejects_svg(self) -> None:
        self.assert_rejected(
            document('<svg><rect width="10" height="10"></rect></svg>' + anchor()),
            "Forbidden tag <svg>",
        )

    def test_rejects_base64_data_uri(self) -> None:
        self.assert_rejected(
            document('<img src="data:image/png;base64,AAAA">' + anchor()),
            "Forbidden tag <img>",
        )

    def test_rejects_external_stylesheet(self) -> None:
        self.assert_rejected(
            document(anchor(), '<link rel="stylesheet" href="https://cdn.example/a.css">'),
            "Forbidden tag <link>",
        )

    def test_rejects_style_block(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>body{color:red}</style>'),
            "Forbidden tag <style>",
        )

    def test_rejects_css_url(self) -> None:
        self.assert_rejected(
            document('<div style="background-image:url(https://cdn.example/logo.png)">x</div>' + anchor()),
            "External resource or active CSS",
        )

    def test_rejects_css_import_and_font_face(self) -> None:
        self.assert_rejected(
            document('<div style="@import url(//fonts.example/x.css)">x</div>' + anchor()),
            "External resource or active CSS",
        )
        self.assert_rejected(
            document('<div style="@font-face{font-family:x}">x</div>' + anchor()),
            "External resource or active CSS",
        )

    def test_rejects_external_font_resource(self) -> None:
        self.assert_rejected(
            document('<div style="font-family:url(https://fonts.example/a.woff2)">x</div>' + anchor()),
            "External resource or active CSS",
        )

    def test_rejects_raw_http_url_in_text(self) -> None:
        self.assert_rejected(
            document("访问 https://example.com/help " + anchor()),
            "External or network URL",
        )

    def test_rejects_protocol_relative_url(self) -> None:
        self.assert_rejected(
            document("资源地址 //cdn.example.com/a.png " + anchor()),
            "External or network URL",
        )

    def test_rejects_www_url(self) -> None:
        self.assert_rejected(
            document("打开 www.example.com " + anchor()),
            "External or network URL",
        )

    def test_rejects_resource_attributes(self) -> None:
        self.assert_rejected(
            document('<div src="logo.png">x</div>' + anchor()),
            "Resource/redirect attribute 'src'",
        )

    def test_rejects_href_on_non_anchor(self) -> None:
        self.assert_rejected(
            document('<div href="link">x</div>' + anchor()),
            "href attributes are only allowed on <a>",
        )

    def test_rejects_centered_alignment(self) -> None:
        self.assert_rejected(
            document('<div style="text-align:center">x</div>' + anchor()),
            "Non-left alignment",
        )

    def test_rejects_centered_container(self) -> None:
        self.assert_rejected(
            document('<table role="presentation" style="margin:0 auto"><tr><td>' + anchor() + '</td></tr></table>'),
            "centered container",
        )

    def test_rejects_flex_grid_and_float(self) -> None:
        self.assert_rejected(
            document('<div style="display:flex;float:right">x</div>' + anchor()),
            "Non-email-safe centered/floating layout",
        )
        self.assert_rejected(
            document('<div style="display:grid">x</div>' + anchor()),
            "Non-email-safe centered/floating layout",
        )

    def test_rejects_rtl_direction(self) -> None:
        self.assert_rejected(
            document('<div dir="rtl">x</div>' + anchor()),
            "Right-to-left direction",
        )

    def test_rejects_meta_refresh(self) -> None:
        self.assert_rejected(
            document(anchor(), '<meta http-equiv="refresh" content="0;url=link">'),
            "Meta refresh redirects",
        )

    def test_rejects_subject_duplicated_as_body_h1(self) -> None:
        self.assert_rejected(
            document(
                '<h1>您的 2026 年度换新补贴资格待确认</h1>'
                '<p>您好：</p>' + anchor()
            ),
            "Email Subject must remain in Subject metadata",
        )

    def test_rejects_all_body_heading_levels(self) -> None:
        for level in range(1, 7):
            with self.subTest(level=level):
                self.assert_rejected(
                    document(f'<h{level}>邮件标题</h{level}>' + anchor()),
                    "body headings (h1-h6) are not allowed",
                )

    def test_accepts_body_starting_with_greeting(self) -> None:
        errors, _, _ = validate_html(
            document('<p>您好：</p><p>现将相关事项说明如下。</p>' + anchor())
        )
        self.assertEqual(errors, [])

    def test_rejects_manually_added_external_warning_banner(self) -> None:
        self.assert_rejected(
            document('<p>外部邮件提醒：本邮件来自企业外部</p>' + anchor()),
            "Do not hardcode an external-sender warning banner",
        )

    def test_rejects_unwanted_brand_platform_masthead(self) -> None:
        masthead = (
            '<table role="presentation"><tr><td><strong>青柚焕新</strong><br>'
            '换新补贴服务平台 · 服务提醒</td></tr></table>'
            '<table role="presentation"><tr><td><strong>待确认</strong></td></tr></table>'
        )
        self.assert_rejected(
            document(masthead + anchor()),
            "Do not generate a decorative brand/platform masthead",
        )

    def test_rejects_standalone_pending_status_badge(self) -> None:
        self.assert_rejected(
            document('<span style="background:#fff2cc;padding:4px">待确认</span>' + anchor()),
            "Do not add a standalone decorative status label",
        )

    def test_rejects_generic_anti_phishing_footer_in_body(self) -> None:
        self.assert_rejected(
            document('<p>温馨提醒：切勿提供账号、密码或验证码</p>' + anchor()),
            "Do not append generic anti-phishing training advice",
        )

    def test_rejects_unresolved_template_marker(self) -> None:
        self.assert_rejected(
            document('<p>{{TRACKING_URL}}</p>' + anchor()),
            "Unresolved template variable",
        )

    def test_rejects_zero_width_character(self) -> None:
        self.assert_rejected(
            document("<p>te\u200bxt</p>" + anchor()),
            "Zero-width obfuscation",
        )

    def test_requires_doctype(self) -> None:
        errors, _, _ = validate_html(document(anchor()).replace("<!DOCTYPE html>", ""))
        self.assertTrue(any("Missing <!DOCTYPE html>" in item for item in errors))

    def test_requires_utf8_metadata(self) -> None:
        errors, _, _ = validate_html(
            document(anchor()).replace('<meta charset="UTF-8">', "")
        )
        self.assertTrue(any("Missing <meta charset" in item for item in errors))

    def test_requires_table_layout(self) -> None:
        html = '<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body>' + anchor() + '</body></html>'
        errors, _, _ = validate_html(html)
        self.assertTrue(any("No <table> layout" in item for item in errors))

    def test_rejects_missing_anchor(self) -> None:
        errors, _, _ = validate_html(document("<p>没有链接</p>"))
        self.assertTrue(any("No <a> tag" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
