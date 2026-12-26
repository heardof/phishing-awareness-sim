"""Unit tests for scripts/validate_sim_email.py."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_sim_email import validate_html  # noqa: E402


def document(body: str) -> str:
    return (
        '<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body>'
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0">'
        '<tr><td align="left" style="text-align:left;">'
        + body
        + "</td></tr></table></body></html>"
    )


class ValidateSimulationEmailTests(unittest.TestCase):
    def test_accepts_internal_simulation_placeholder(self) -> None:
        html = document('<a href="{{SIMULATION_URL}}">查看内部通知</a>')
        errors, warnings, anchors = validate_html(html)
        self.assertEqual(errors, [])
        self.assertEqual(len(anchors), 1)

    def test_accepts_internal_hostname(self) -> None:
        html = document(
            '<a href="https://training.company.internal/track/123">查看详情</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertEqual(errors, [])

    def test_accepts_explicitly_allowed_company_hostname(self) -> None:
        html = document(
            '<a href="https://mail-sim.corp.example/track/123">查看详情</a>'
        )
        errors, _, _ = validate_html(
            html, allowed_hosts={"mail-sim.corp.example"}
        )
        self.assertEqual(errors, [])

    def test_rejects_public_anchor_url(self) -> None:
        html = document('<a href="https://example.com/login">查看</a>')
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Host is not an approved internal host" in item for item in errors))

    def test_rejects_unquoted_href(self) -> None:
        html = document("<a href={{SIMULATION_URL}}>查看</a>")
        errors, _, _ = validate_html(html)
        self.assertTrue(any("must be quoted" in item for item in errors))

    def test_rejects_placeholder_with_public_suffix(self) -> None:
        html = document(
            '<a href="{{SIMULATION_URL}}.attacker.example">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Unsafe <a> href" in item for item in errors))

    def test_rejects_invalid_internal_url_port(self) -> None:
        html = document(
            '<a href="https://training.company.internal:wrong/track">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Invalid URL port" in item for item in errors))

    def test_rejects_hash_only_href(self) -> None:
        html = document('<a href="#">查看</a>')
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Only HTTPS internal simulation URLs" in item for item in errors))

    def test_rejects_empty_href(self) -> None:
        html = document('<a href="">查看</a>')
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Empty href" in item for item in errors))

    def test_rejects_empty_anchor_text(self) -> None:
        html = document('<a href="{{SIMULATION_URL}}"></a>')
        errors, _, _ = validate_html(html)
        self.assertTrue(any("visible text" in item for item in errors))

    def test_rejects_centered_alignment(self) -> None:
        html = document(
            '<div style="text-align:center;">不应居中</div>'
            '<a href="{{SIMULATION_URL}}">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Non-left alignment" in item for item in errors))

    def test_rejects_centered_container(self) -> None:
        html = document(
            '<table role="presentation" style="margin:0 auto;">'
            '<tr><td><a href="{{SIMULATION_URL}}">查看</a></td></tr></table>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("centered container" in item for item in errors))

    def test_rejects_remote_css_resource(self) -> None:
        html = document(
            '<div style="background-image:url(https://cdn.example.org/a.png);">'
            "文字</div><a href=\"{{SIMULATION_URL}}\">查看</a>"
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("External or active CSS" in item for item in errors))

    def test_rejects_remote_image(self) -> None:
        html = document(
            '<img src="https://cdn.example.org/logo.png" alt="logo">'
            '<a href="{{SIMULATION_URL}}">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Image tags are not allowed" in item for item in errors))
        self.assertTrue(any("Resource/redirect attribute" in item for item in errors))

    def test_rejects_forms_and_scripts(self) -> None:
        html = document(
            '<form><input type="password"></form><script>alert(1)</script>'
            '<a href="{{SIMULATION_URL}}">查看</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Forbidden tag <form>" in item for item in errors))
        self.assertTrue(any("Forbidden tag <script>" in item for item in errors))

    def test_rejects_missing_link(self) -> None:
        errors, _, _ = validate_html(document("<p>普通内容</p>"))
        self.assertTrue(any("No <a> tag" in item for item in errors))

    def test_rejects_public_url_in_visible_text(self) -> None:
        html = document(
            '通知地址：https://example.com/open <a href="{{SIMULATION_URL}}">内部入口</a>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Unapproved URL found in HTML content" in item for item in errors))

    def test_rejects_meta_refresh(self) -> None:
        html = (
            '<!DOCTYPE html><html><head><meta charset="UTF-8">'
            '<meta http-equiv="refresh" content="0;url=https://example.com">'
            '</head><body><table role="presentation"><tr><td>'
            '<a href="{{SIMULATION_URL}}">查看</a></td></tr></table></body></html>'
        )
        errors, _, _ = validate_html(html)
        self.assertTrue(any("Meta refresh redirects" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
