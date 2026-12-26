"""Regression tests for the company-internal email HTML validator."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_sim_email import validate_html  # noqa: E402


ALLOWED_HOST = "mail-sim.corp.example"
INTERNAL_URL = f"https://{ALLOWED_HOST}/awareness/notice/123"


def document(body: str) -> str:
    return (
        '<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body>'
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0">'
        '<tr><td align="left" style="text-align:left;">'
        + body
        + "</td></tr></table></body></html>"
    )


def valid_anchor() -> str:
    return f'<a href="{INTERNAL_URL}">查看内部通知</a>'


class ValidateSimulationEmailTests(unittest.TestCase):
    def test_accepts_explicitly_allowlisted_company_url(self) -> None:
        errors, _, anchors = validate_html(
            document(valid_anchor()), allowed_hosts={ALLOWED_HOST}
        )
        self.assertEqual(errors, [])
        self.assertEqual(len(anchors), 1)

    def test_rejects_internal_looking_host_without_allowlist(self) -> None:
        html = document(
            '<a href="https://training.company.internal/awareness">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("not an explicitly approved company host" in item for item in errors))

    def test_rejects_public_anchor_url(self) -> None:
        html = document('<a href="https://example.com/login">查看</a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("not an explicitly approved company host" in item for item in errors))

    def test_rejects_unresolved_template_variable(self) -> None:
        html = document('<a href="{{SIMULATION_URL}}">查看</a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Template variables and link placeholders" in item for item in errors))
        self.assertTrue(any("Unresolved template variable" in item for item in errors))

    def test_rejects_template_marker_outside_href(self) -> None:
        html = document(
            '<p>{{EMPLOYEE_NAME}}</p>' + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Unresolved template variable" in item for item in errors))

    def test_rejects_generic_link_word_as_destination(self) -> None:
        html = document('<a href="link">查看</a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Only HTTPS internal simulation URLs" in item for item in errors))

    def test_rejects_unquoted_href(self) -> None:
        html = document("<a href=https://mail-sim.corp.example/path>查看</a>")
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("must be quoted" in item for item in errors))

    def test_rejects_invalid_port(self) -> None:
        html = document(
            '<a href="https://mail-sim.corp.example:wrong/path">查看</a>'
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Malformed URL or invalid port" in item for item in errors))

    def test_rejects_empty_href(self) -> None:
        html = document('<a href="">查看</a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Empty href" in item for item in errors))

    def test_rejects_hash_only_href(self) -> None:
        html = document('<a href="#">查看</a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Only HTTPS internal simulation URLs" in item for item in errors))

    def test_rejects_empty_anchor_text(self) -> None:
        html = document(f'<a href="{INTERNAL_URL}"></a>')
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("visible text" in item for item in errors))

    def test_rejects_centered_alignment(self) -> None:
        html = document(
            '<div style="text-align:center;">不应居中</div>' + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Non-left alignment" in item for item in errors))

    def test_rejects_flex_and_float_layout(self) -> None:
        html = document(
            '<div style="display:flex;float:right;">不应使用该布局</div>' + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Non-email-safe centered/floating layout" in item for item in errors))

    def test_rejects_centered_container(self) -> None:
        html = document(
            '<table role="presentation" style="margin:0 auto;">'
            '<tr><td>' + valid_anchor() + '</td></tr></table>'
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("centered container" in item for item in errors))

    def test_rejects_remote_css_resource(self) -> None:
        html = document(
            '<div style="background-image:url(https://cdn.example.org/a.png);">'
            "文字</div>" + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("External or active CSS" in item for item in errors))

    def test_rejects_remote_image(self) -> None:
        html = document(
            '<img src="https://cdn.example.org/logo.png" alt="logo">'
            + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Image tags are not allowed" in item for item in errors))
        self.assertTrue(any("Resource/redirect attribute" in item for item in errors))

    def test_rejects_forms_and_scripts(self) -> None:
        html = document(
            '<form><input type="password"></form><script>alert(1)</script>'
            + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Forbidden tag <form>" in item for item in errors))
        self.assertTrue(any("Forbidden tag <script>" in item for item in errors))

    def test_rejects_missing_link(self) -> None:
        errors, _, _ = validate_html(
            document("<p>普通内容</p>"), allowed_hosts={ALLOWED_HOST}
        )
        self.assertTrue(any("No <a> tag" in item for item in errors))

    def test_rejects_public_url_in_visible_text(self) -> None:
        html = document(
            "通知地址：https://example.com/open " + valid_anchor()
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Unapproved URL found in HTML content" in item for item in errors))

    def test_requires_https(self) -> None:
        html = document(
            '<a href="http://mail-sim.corp.example/path">查看</a>'
        )
        errors, _, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertTrue(any("Only HTTPS internal simulation URLs" in item for item in errors))

    def test_warns_about_target_blank_without_safe_rel(self) -> None:
        html = document(
            f'<a href="{INTERNAL_URL}" target="_blank">查看</a>'
        )
        errors, warnings, _ = validate_html(html, allowed_hosts={ALLOWED_HOST})
        self.assertEqual(errors, [])
        self.assertTrue(any("noopener noreferrer" in item for item in warnings))


if __name__ == "__main__":
    unittest.main()
