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

    def test_accepts_structured_information_table_and_inline_css(self) -> None:
        html = document(
            '<table role="presentation" style="border-collapse:collapse;width:100%;">'
            '<tr><th align="left" style="background:#edf3f8;border:1px solid #d5dde5;padding:8px;">调整项目</th>'
            '<th align="left" style="background:#edf3f8;border:1px solid #d5dde5;padding:8px;">调整内容</th></tr>'
            '<tr><td style="border:1px solid #d5dde5;padding:8px;">自动归档</td>'
            '<td style="border:1px solid #d5dde5;padding:8px;">邮件保留满12个月后进入历史归档</td></tr>'
            '</table>' + anchor()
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

    def test_accepts_embedded_style_block_in_head(self) -> None:
        css = (
            '<style type="text/css">'
            'body{font-family:Arial,sans-serif;color:#333333;}'
            '.mail-container{width:640px;max-width:100%;}'
            '.section-title{font-size:15px;color:#176da5;font-weight:bold;}'
            '</style>'
        )
        errors, _, _ = validate_html(document(anchor(), css))
        self.assertEqual(errors, [])

    def test_accepts_responsive_media_query_in_head(self) -> None:
        css = (
            '<style type="text/css">'
            '.mail-container{width:640px;}'
            '@media screen and (max-width:600px){'
            '.mail-container{width:100% !important;}'
            '.mobile-stack{display:block !important;width:100% !important;}'
            '}'
            '</style>'
        )
        errors, _, _ = validate_html(document(anchor(), css))
        self.assertEqual(errors, [])

    def test_rejects_style_block_outside_head(self) -> None:
        html = (
            '<!DOCTYPE html><html><head><meta charset="UTF-8"></head>'
            '<body><style>p{color:red;}</style>'
            '<table role="presentation"><tr><td>' + anchor()
            + '</td></tr></table></body></html>'
        )
        self.assert_rejected(html, "allowed only inside <head>")

    def test_rejects_external_resource_in_embedded_css(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.logo{background-image:url(https://cdn.example/logo.png);}</style>'),
            "External resource or active CSS",
        )

    def test_rejects_import_and_font_face_in_embedded_css(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>@import url(https://fonts.example/a.css);</style>'),
            "External resource or active CSS",
        )
        self.assert_rejected(
            document(anchor(), '<style>@font-face{font-family:Brand;src:url(https://fonts.example/a.woff2);}</style>'),
            "External resource or active CSS",
        )

    def test_rejects_unsupported_css_layout_property(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.layout{display:flex;}</style>'),
            "Non-email-safe centered/floating layout",
        )

    def test_rejects_unsupported_css_property_in_style_block(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.layout{position:fixed;}</style>'),
            "Non-email-safe centered/floating layout",
        )

    def test_rejects_css_property_outside_supported_subset(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.layout{filter:blur(4px);}</style>'),
            "CSS property 'filter' is not in the email-safe embedded CSS allowlist",
        )

    def test_rejects_unsupported_inline_css_property(self) -> None:
        self.assert_rejected(
            document('<p style="filter:blur(4px)">文本</p>' + anchor()),
            "CSS property 'filter' is not in the email-safe CSS allowlist",
        )

    def test_rejects_css_gradient_fallback(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.section{background:linear-gradient(#fff,#eee);}</style>'),
            "CSS gradients are not a reliable email-client fallback",
        )

    def test_rejects_unclosed_embedded_css_block(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.layout{color:#333333;'),
            "Unclosed <style> block",
        )

    def test_rejects_unsupported_media_query(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>@media (prefers-color-scheme:dark){body{color:white;}}</style>'),
            "Unsupported media query",
        )

    def test_rejects_unsupported_selector_in_style_block(self) -> None:
        self.assert_rejected(
            document(anchor(), '<style>.item::before{content:"x";}</style>'),
            "Unsupported CSS selector",
        )

    def test_rejects_embedded_css_over_gmail_size_limit(self) -> None:
        css = '<style>.x{color:#333333;}' + ('/*padding*/' * 1600) + '</style>'
        self.assert_rejected(
            document(anchor(), css),
            "Embedded CSS exceeds 16384 characters",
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
            "Do not add a primary mail title inside the body",
        )

    def test_rejects_primary_body_title_h1(self) -> None:
        self.assert_rejected(
            document('<h1>企业邮箱归档策略调整通知</h1>' + anchor()),
            "Do not add a primary mail title inside the body",
        )

    def test_accepts_small_content_section_heading(self) -> None:
        errors, _, _ = validate_html(
            document('<h3 style="font-size:15px;color:#333333;">调整内容</h3>'
                     '<p>本次调整如下：</p>' + anchor())
        )
        self.assertEqual(errors, [])

    def test_rejects_subject_repeated_in_body_when_subject_supplied(self) -> None:
        subject = "企业邮箱归档策略调整通知"
        errors, _, _ = validate_html(
            document('<p>各位同事：</p><p>企业邮箱归档策略调整通知，现说明如下。</p>' + anchor()),
            subject=subject,
        )
        self.assertTrue(any("Email Subject is duplicated in the message body" in e for e in errors))

    def test_accepts_subject_separate_from_body(self) -> None:
        subject = "企业邮箱归档策略调整通知"
        errors, _, _ = validate_html(
            document('<p>各位同事：</p><p>为合理使用企业邮箱存储资源，现说明调整内容。</p>' + anchor()),
            subject=subject,
        )
        self.assertEqual(errors, [])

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

    def test_rejects_chinese_invoice_field_placeholders(self) -> None:
        for placeholder in ("[金额]", "[开票日期]", "[发票号码]", "[订单号]", "[税额]"):
            with self.subTest(placeholder=placeholder):
                self.assert_rejected(
                    document(f'<p>{placeholder}</p>' + anchor()),
                    "Unresolved template variable or field placeholder",
                )

    def test_accepts_complete_consistent_invoice_sample_values(self) -> None:
        body = (
            '<p>关联订单：DD-20261218-00421</p>'
            '<p>票据服务流水号：PX-20261224-07318</p>'
            '<p>未税金额：¥2,480.00；税率：6%；税额：¥148.80；'
            '价税合计：¥2,628.80</p>' + anchor("", "查看票据明细")
        )
        errors, _, _ = validate_html(document(body))
        self.assertEqual(errors, [])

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

    def test_accepts_email_without_links_when_not_required(self) -> None:
        errors, warnings, anchors = validate_html(document("<p>本邮件仅作信息告知。</p>"))
        self.assertEqual(errors, [])
        self.assertEqual(anchors, [])

    def test_can_require_at_least_one_link_explicitly(self) -> None:
        errors, _, _ = validate_html(
            document("<p>本邮件需要提供查询入口。</p>"),
            require_link=True,
        )
        self.assertTrue(any("requires at least one link" in item for item in errors))

    def test_accepts_multiple_links_with_same_fixed_href(self) -> None:
        body = (
            '<p>可查看 <a href="link">维护时间安排</a>。</p>'
            '<p>操作方式请参考 <a href="link">操作说明</a>。</p>'
            '<p>如需协助，请 <a href="link">提交服务请求</a>。</p>'
        )
        errors, _, anchors = validate_html(document(body))
        self.assertEqual(errors, [])
        self.assertEqual(
            [item["text"] for item in anchors],
            ["维护时间安排", "操作说明", "提交服务请求"],
        )
        self.assertEqual([item["href"] for item in anchors], ["link", "link", "link"])

    def test_rejects_one_invalid_href_among_multiple_links(self) -> None:
        body = (
            '<p><a href="link">正确链接</a></p>'
            '<p><a href="/wrong">不允许的链接</a></p>'
        )
        errors, _, _ = validate_html(document(body))
        self.assertTrue(any("only permitted href value is exactly" in item for item in errors))


    def test_rejects_delivery_metadata_before_html(self) -> None:
        html = "邮件类型：外部电子发票通知\n发件方：云票通电子发票服务\n" + document("<p>电子发票已开具。</p>")
        self.assert_rejected(html, "must start with <!DOCTYPE html>")

    def test_rejects_markdown_html_fences(self) -> None:
        html = "```html\n" + document("<p>电子发票已开具。</p>") + "\n```"
        self.assert_rejected(html, "must start with <!DOCTYPE html>")

    def test_rejects_explanatory_preamble_before_doctype(self) -> None:
        html = "HTML 邮件正文如下：\n" + document("<p>电子发票已开具。</p>")
        self.assert_rejected(html, "must start with <!DOCTYPE html>")



if __name__ == "__main__":
    unittest.main()
