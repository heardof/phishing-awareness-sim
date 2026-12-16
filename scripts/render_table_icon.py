#!/usr/bin/env python3
"""
Pure-HTML <table> pixel/geometric icon generator for email headers.

Generates zero-<img>, zero-<svg> inline-styled HTML <table> blocks that render
consistently across Outlook (Word engine), Gmail, Exchange, Feishu, and WeCom.
"""

from __future__ import annotations

import argparse
import sys

PRESETS: dict[str, list[str]] = {
    "quad-brand": [
        "###.###",
        "###.###",
        "###.###",
        ".......",
        "+++.***",
        "+++.***",
        "+++.***",
    ],
    "shield": [
        ".#######.",
        "#########",
        "##+++++##",
        "##+++++##",
        ".##+++##.",
        "..##+##..",
        "...###...",
        "....#....",
    ],
    "lock": [
        "..#####..",
        ".##...##.",
        ".##...##.",
        "#########",
        "####+####",
        "####+####",
        "#########",
        "#########",
    ],
    "mail": [
        "#########",
        "##.....##",
        "#.#...#.#",
        "#..#.#..#",
        "#...#...#",
        "#.......#",
        "#########",
    ],
    "doc": [
        "######...",
        "#++++##..",
        "#++++###.",
        "#++++++#.",
        "#++###+#.",
        "#++###+#.",
        "#++++++#.",
        "########.",
    ],
    "check": [
        "..#####..",
        ".#######.",
        "######+##",
        "#####+##.",
        "##+##+##.",
        ".##+###..",
        "..#####..",
    ],
    "bell": [
        "....#....",
        "...###...",
        "..#####..",
        "..#####..",
        ".#######.",
        "#########",
        "....+....",
    ],
}


def render_table_icon(
    rows: list[str],
    cell_size: int = 3,
    primary: str = "#1D4ED8",
    secondary: str = "#60A5FA",
    accent: str = "#0EA5E9",
    wrap_bg: str | None = None,
    wrap_padding: int = 6,
    wrap_radius: int = 8,
) -> str:
    """Render an ASCII matrix into a pure HTML <table> icon."""
    if not rows:
        raise ValueError("Grid rows cannot be empty.")

    width = max(len(r) for r in rows)
    color_map = {
        "#": primary,
        "+": secondary,
        "*": accent,
    }

    tr_blocks: list[str] = []
    for raw_row in rows:
        row = raw_row.ljust(width, ".")
        td_blocks: list[str] = []
        for ch in row:
            bg = color_map.get(ch)
            bg_attr = f' bgcolor="{bg}"' if bg else ""
            bg_css = f"background-color:{bg};" if bg else ""
            td_blocks.append(
                f'<td width="{cell_size}" height="{cell_size}"{bg_attr} '
                f'style="width:{cell_size}px;height:{cell_size}px;font-size:0;line-height:0;{bg_css}">&nbsp;</td>'
            )
        tr_blocks.append(f"  <tr>{''.join(td_blocks)}</tr>")

    inner_table = (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'style="border-collapse:collapse;mso-table-lspace:0pt;mso-table-rspace:0pt;">\n'
        + "\n".join(tr_blocks)
        + "\n</table>"
    )

    if not wrap_bg:
        return inner_table

    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'style="border-collapse:collapse;">\n'
        f'  <tr>\n    <td align="center" valign="middle" bgcolor="{wrap_bg}" '
        f'style="background-color:{wrap_bg};padding:{wrap_padding}px;border-radius:{wrap_radius}px;">\n'
        f"      {inner_table.replace(chr(10), chr(10) + '      ')}\n"
        "    </td>\n  </tr>\n</table>"
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Generate pure-HTML <table> icons with zero <img> tags.")
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default="quad-brand",
        help="Built-in geometric/pixel icon preset.",
    )
    parser.add_argument(
        "--grid",
        help="Custom ASCII grid using '/' as row separator (characters: . transparent, # primary, + secondary, * accent).",
    )
    parser.add_argument("--cell-size", type=int, default=3, help="Pixel size per grid cell (default: 3).")
    parser.add_argument("--primary", default="#1D4ED8", help="Hex color for '#' cells.")
    parser.add_argument("--secondary", default="#60A5FA", help="Hex color for '+' cells.")
    parser.add_argument("--accent", default="#0EA5E9", help="Hex color for '*' cells.")
    parser.add_argument("--wrap-bg", default="", help="Optional badge container background hex color (e.g. #EFF6FF).")
    parser.add_argument("--wrap-padding", type=int, default=7, help="Badge padding in px.")
    parser.add_argument("--wrap-radius", type=int, default=8, help="Badge border-radius in px.")
    args = parser.parse_args(argv)

    rows = [r for r in args.grid.split("/") if r] if args.grid else PRESETS[args.preset]
    html = render_table_icon(
        rows=rows,
        cell_size=args.cell_size,
        primary=args.primary,
        secondary=args.secondary,
        accent=args.accent,
        wrap_bg=args.wrap_bg or None,
        wrap_padding=args.wrap_padding,
        wrap_radius=args.wrap_radius,
    )
    print(html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
