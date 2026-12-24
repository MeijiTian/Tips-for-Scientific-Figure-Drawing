#!/usr/bin/env python3
"""Minimal pure-stdlib SVG method diagram generator aligned with paper_style.yaml.

Produces a clean flat rounded-rectangle pipeline suitable for direct inclusion
or further polishing in Inkscape / PowerPoint (Mode B).
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent.parent


def load_colors(style_path: Path) -> dict[str, str]:
    defaults = {
        "ours": "#0072B2",
        "accent": "#D55E00",
        "secondary": "#009E73",
        "ours_fill": "#E6F1F8",
        "accent_fill": "#FBECE5",
        "secondary_fill": "#E5F5F0",
        "neutral_fill": "#F4F6F8",
        "spine": "#4A5568",
        "ink": "#1F2933",
        "muted": "#6E7781",
        "font": "Arial, Helvetica, Arimo, Inter, Noto Sans, sans-serif",
    }
    if not style_path.exists():
        return defaults
    try:
        import yaml  # type: ignore

        with style_path.open("r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
        pal = cfg.get("palette", {}) or {}
        prim = pal.get("primary", {}) or {}
        soft = pal.get("soft_fills", {}) or {}
        neut = pal.get("neutral", {}) or {}
        fonts = (cfg.get("typography", {}) or {}).get("preferred_fonts", [])
        if fonts:
            defaults["font"] = ", ".join(fonts) + ", sans-serif"
        defaults["ours"] = prim.get("ours", defaults["ours"])
        defaults["accent"] = prim.get("accent", defaults["accent"])
        defaults["secondary"] = prim.get("secondary", defaults["secondary"])
        defaults["ours_fill"] = soft.get("ours", defaults["ours_fill"])
        defaults["accent_fill"] = soft.get("accent", defaults["accent_fill"])
        defaults["secondary_fill"] = soft.get("secondary", defaults["secondary_fill"])
        defaults["neutral_fill"] = soft.get("neutral", defaults["neutral_fill"])
        defaults["spine"] = neut.get("spine", defaults["spine"])
        defaults["ink"] = neut.get("ink", defaults["ink"])
        defaults["muted"] = neut.get("muted", defaults["muted"])
    except Exception:
        pass
    return defaults


def build_svg(c: dict[str, str]) -> str:
    font = escape(c["font"])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 220" width="860" height="220">
  <defs>
    <filter id="soft-shadow" x="-10%" y="-10%" width="125%" height="130%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#1F2933" flood-opacity="0.10"/>
    </filter>
    <marker id="arrow-main" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{c['spine']}"/>
    </marker>
    <marker id="arrow-loss" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{c['accent']}"/>
    </marker>
  </defs>

  <rect width="860" height="220" fill="#FFFFFF"/>

  <!-- Highlight enclosure for proposed core module -->
  <rect x="208" y="22" width="444" height="148" rx="14" ry="14"
        fill="{c['ours_fill']}" fill-opacity="0.45"
        stroke="{c['ours']}" stroke-width="1.4" stroke-dasharray="6,4"/>
  <text x="430" y="42" text-anchor="middle" font-family="{font}" font-size="11.5" font-weight="700" fill="{c['ours']}">
    Proposed Framework (Ours)
  </text>

  <!-- Stage 1: Input -->
  <g filter="url(#soft-shadow)">
    <rect x="26" y="64" width="142" height="84" rx="10" ry="10" fill="{c['neutral_fill']}" stroke="{c['spine']}" stroke-width="1.2"/>
  </g>
  <text x="97" y="99" text-anchor="middle" font-family="{font}" font-size="13" font-weight="700" fill="{c['ink']}">Raw Input</text>
  <text x="97" y="121" text-anchor="middle" font-family="{font}" font-size="11.5" font-style="italic" fill="{c['muted']}">y = A x + ε</text>

  <!-- Stage 2: Feature Encoder -->
  <g filter="url(#soft-shadow)">
    <rect x="230" y="64" width="166" height="84" rx="10" ry="10" fill="{c['secondary_fill']}" stroke="{c['secondary']}" stroke-width="1.3"/>
  </g>
  <text x="313" y="99" text-anchor="middle" font-family="{font}" font-size="13" font-weight="700" fill="{c['ink']}">Encoder E<tspan baseline-shift="sub" font-size="9">θ</tspan></text>
  <text x="313" y="121" text-anchor="middle" font-family="{font}" font-size="11" fill="{c['muted']}">Multi-scale tokens</text>

  <!-- Stage 3: Core Refinement Module -->
  <g filter="url(#soft-shadow)">
    <rect x="462" y="64" width="168" height="84" rx="10" ry="10" fill="#FFFFFF" stroke="{c['ours']}" stroke-width="1.8"/>
  </g>
  <text x="546" y="99" text-anchor="middle" font-family="{font}" font-size="13" font-weight="700" fill="{c['ours']}">Prior Module P<tspan baseline-shift="sub" font-size="9">φ</tspan></text>
  <text x="546" y="121" text-anchor="middle" font-family="{font}" font-size="11" fill="{c['muted']}">Physics-guided update</text>

  <!-- Stage 4: Output -->
  <g filter="url(#soft-shadow)">
    <rect x="692" y="64" width="142" height="84" rx="10" ry="10" fill="{c['neutral_fill']}" stroke="{c['spine']}" stroke-width="1.2"/>
  </g>
  <text x="763" y="99" text-anchor="middle" font-family="{font}" font-size="13" font-weight="700" fill="{c['ink']}">Reconstruction</text>
  <text x="763" y="121" text-anchor="middle" font-family="{font}" font-size="11.5" font-style="italic" fill="{c['muted']}">x̂ (high-fidelity)</text>

  <!-- Forward flow arrows -->
  <line x1="168" y1="106" x2="226" y2="106" stroke="{c['spine']}" stroke-width="1.6" stroke-linecap="round" marker-end="url(#arrow-main)"/>
  <line x1="396" y1="106" x2="458" y2="106" stroke="{c['spine']}" stroke-width="1.6" stroke-linecap="round" marker-end="url(#arrow-main)"/>
  <line x1="630" y1="106" x2="688" y2="106" stroke="{c['spine']}" stroke-width="1.6" stroke-linecap="round" marker-end="url(#arrow-main)"/>

  <!-- Skip / data consistency arc (dashed accent) -->
  <path d="M 97 148 Q 97 194 430 194 Q 763 194 763 152"
        fill="none" stroke="{c['accent']}" stroke-width="1.3" stroke-dasharray="5,4"
        stroke-linecap="round" marker-end="url(#arrow-loss)"/>
  <rect x="348" y="182" width="164" height="22" rx="6" ry="6" fill="{c['accent_fill']}" stroke="{c['accent']}" stroke-width="0.9"/>
  <text x="430" y="197" text-anchor="middle" font-family="{font}" font-size="10.5" font-weight="600" fill="{c['accent']}">
    Loss: ‖A x̂ − y‖² + λ R(x̂)
  </text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate example SVG method diagram.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--style", type=Path, default=TEMPLATES_DIR / "paper_style.yaml")
    args = parser.parse_args()

    colors = load_colors(args.style)
    svg = build_svg(colors)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.out_dir / "method_diagram.svg"
    out_path.write_text(svg, encoding="utf-8")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
