#!/usr/bin/env python3
"""Minimal CVPR single-column line chart with shaded error bands & zoom inset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TEMPLATES_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATES_DIR))

from mpl_style import (  # noqa: E402
    add_zoom_inset,
    apply_paper_style,
    get_figsize,
    get_method_style,
    save_figure,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate example line chart (CVPR single-col).")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--style", type=Path, default=TEMPLATES_DIR / "paper_style.yaml")
    args = parser.parse_args()

    cfg = apply_paper_style(args.style)
    figsize = get_figsize(venue="cvpr", column="single", height_in=2.30, style=cfg)
    fig, ax = plt.subplots(figsize=figsize)

    acc = np.array([2, 4, 6, 8, 10, 12])
    curves = {
        "baseline_c": (np.array([33.1, 29.5, 27.2, 25.4, 24.0, 22.9]), 0.48),
        "baseline_b": (np.array([34.5, 31.0, 28.8, 27.1, 25.8, 24.8]), 0.42),
        "baseline_a": (np.array([35.3, 32.1, 30.0, 28.4, 27.2, 26.2]), 0.36),
        "ours": (np.array([36.4, 33.7, 32.0, 30.6, 29.5, 28.6]), 0.28),
    }

    for key, (mean, std) in curves.items():
        ms = get_method_style(key, cfg)
        ax.plot(
            acc,
            mean,
            label=ms["label"],
            color=ms["color"],
            marker=ms["marker"],
            linestyle=ms["linestyle"],
            linewidth=ms["linewidth"],
            markersize=4.4 if ms["is_ours"] else 3.6,
            zorder=ms["zorder"],
        )
        ax.fill_between(
            acc,
            mean - std,
            mean + std,
            color=ms["color"],
            alpha=0.14 if ms["is_ours"] else 0.08,
            linewidth=0,
            zorder=ms["zorder"] - 2,
        )

    # Zoomed inset in the lower-left quiet zone highlighting high-acceleration regime (8–12x)
    axins = add_zoom_inset(
        ax,
        bounds=(0.04, 0.06, 0.35, 0.34),
        xlim=(7.6, 12.25),
        ylim=(25.5, 31.3),
        edgecolor=cfg["palette"]["neutral"]["spine"],
        linewidth=0.65,
        connect=True,
    )
    axins.set_zorder(9)
    for key in ("baseline_a", "ours"):
        mean, std = curves[key]
        ms = get_method_style(key, cfg)
        axins.plot(
            acc,
            mean,
            color=ms["color"],
            marker=ms["marker"],
            linestyle=ms["linestyle"],
            linewidth=ms["linewidth"] * 0.9,
            markersize=3.4 if ms["is_ours"] else 3.0,
        )
        axins.fill_between(acc, mean - std, mean + std, color=ms["color"], alpha=0.14, linewidth=0)
    axins.text(10.0, 30.05, "+2.2 dB", fontsize=5.8, color=cfg["palette"]["primary"]["ours"], fontweight="bold", ha="center")

    ax.set_xlabel("Acceleration Factor (×)")
    ax.set_ylabel("PSNR (dB)")
    ax.set_xticks(acc)
    ax.set_xlim(1.6, 12.4)
    ax.set_ylim(21.8, 37.8)
    ax.grid(axis="y", color=cfg["palette"]["neutral"]["grid"], linewidth=0.5, zorder=0)

    ax.legend(
        loc="upper right",
        bbox_to_anchor=(1.0, 1.01),
        fontsize=6.4,
        handlelength=1.8,
        labelspacing=0.3,
    )

    saved = save_figure(fig, args.out_dir / "line_chart", dpi=300, lock_width=True)
    plt.close(fig)
    print("Saved:", ", ".join(str(p) for p in saved))


if __name__ == "__main__":
    main()
