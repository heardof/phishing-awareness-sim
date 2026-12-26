"""Tests for the self-contained HTML table icon generator."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_table_icon import PRESETS, render_table_icon  # noqa: E402


class RenderTableIconTests(unittest.TestCase):
    def test_builtin_presets_render_without_external_assets(self) -> None:
        for name, rows in PRESETS.items():
            with self.subTest(name=name):
                html = render_table_icon(rows)
                self.assertIn('<table role="presentation" aria-hidden="true"', html)
                self.assertIn("<tr>", html)
                self.assertNotIn("<img", html.lower())
                self.assertNotIn("<svg", html.lower())
                self.assertNotIn("data:image", html.lower())

    def test_extended_icon_presets_exist(self) -> None:
        expected = {
            "doc", "mail", "calendar", "folder", "user", "shield",
            "lock", "clock", "info", "warning", "download", "check", "bell",
        }
        self.assertTrue(expected.issubset(PRESETS))

    def test_custom_pixel_grid_renders(self) -> None:
        html = render_table_icon(["###", "#.#", "###"], cell_size=4)
        self.assertIn('width="4"', html)
        self.assertIn("background-color:#1D4ED8;", html)

    def test_rejects_invalid_grid_characters(self) -> None:
        with self.assertRaisesRegex(ValueError, "Grid may only contain"):
            render_table_icon(["###", "#x#"])

    def test_rejects_css_injection_through_color(self) -> None:
        with self.assertRaisesRegex(ValueError, "six-digit hex"):
            render_table_icon(["###"], primary="#fff;position:fixed")

    def test_rejects_unreasonable_cell_size(self) -> None:
        with self.assertRaisesRegex(ValueError, "cell_size must be between"):
            render_table_icon(["###"], cell_size=100)


if __name__ == "__main__":
    unittest.main()
