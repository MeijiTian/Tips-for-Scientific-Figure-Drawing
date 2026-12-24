#!/usr/bin/env python3
"""Minimal IEEE single-column grouped box plot with hatch patterns & p-value bracket."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

TEMPLATES_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATES_DIR))

from mpl_style import (  # noqa: E402
    add_significance_bracket,
    apply_paper_style,
    get_figsize,
    get_method_style,
    save_figure,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate example grouped box plot (IEEE single-col).")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--style", type=Path, default=TEMPLATES_DIR / "paper_style.yaml")
    args = parser.parse_args()

    cfg = apply_paper_style(args.style)
    figsize = get_figsize(venue="ieee", column="single", height_in=2.35, style=cfg)
    fig, ax = plt.subplots(figsize=figsize)

    rng = np.random.default_rng(42)
    method_keys = ["baseline_c", "baseline_b", "baseline_a", "ours"]
    cohorts = ["Cohort A (In-Domain)", "Cohort B (Shift)"]

    specs = {
        "Cohort A (In-Domain)": [(0.84, 0.032), (0.875, 0.026), (0.905, 0.022), (0.942, 0.014)],
        "Cohort B (Shift)": [(0.78, 0.038), (0.818, 0.032), (0.858, 0.025), (0.916, 0.017)],
    }

    group_centers = np.array([0.0, 1.35])
    offsets = np.linspace(-0.36, 0.36, len(method_keys))
    width = 0.20
    ink = cfg["palette"]["neutral"]["ink"]

    for c_idx, cohort in enumerate(cohorts):
        for m_idx, key in enumerate(method_keys):
            mean, std = specs[cohort][m_idx]
            samples = np.clip(rng.normal(mean, std, size=40), 0.65, 0.99)
            ms = get_method_style(key, cfg)
            pos = group_centers[c_idx] + offsets[m_idx]

            bp = ax.boxplot(
                [samples],
                positions=[pos],
                widths=width,
                patch_artist=True,
                showfliers=True,
                flierprops=dict(marker="o", markersize=2.2, markerfacecolor=ms["color"], markeredgecolor="none", alpha=0.55),
                medianprops=dict(color="white" if ms["is_ours"] else ink, linewidth=1.1),
                whiskerprops=dict(color=ink, linewidth=0.7),
                capprops=dict(color=ink, linewidth=0.7),
            )
            box = bp["boxes"][0]
            box.set(
                facecolor=ms["color"],
                alpha=0.92 if ms["is_ours"] else 0.68,
                edgecolor=ink,
                linewidth=0.75,
                hatch=ms["hatch"],
            )

        # Statistical significance bracket between best baseline and (Ours)
        x_base = group_centers[c_idx] + offsets[2]
        x_ours = group_centers[c_idx] + offsets[3]
        y_bracket = 0.988 if c_idx == 0 else 0.956
        add_significance_bracket(ax, x_base, x_ours, y=y_bracket, height=0.011, text="***", color=ink, fontsize=7.0)

    handles = [
        Patch(
            facecolor=get_method_style(k, cfg)["color"],
            alpha=0.92 if get_method_style(k, cfg)["is_ours"] else 0.68,
            edgecolor=ink,
            linewidth=0.7,
            hatch=get_method_style(k, cfg)["hatch"],
            label=get_method_style(k, cfg)["label"],
        )
        for k in method_keys
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.18),
        ncol=2,
        fontsize=6.4,
        columnspacing=1.0,
        handlelength=1.6,
    )

    ax.set_xticks(group_centers)
    ax.set_xticklabels(cohorts)
    ax.set_ylabel("SSIM (↑)")
    ax.set_xlim(-0.62, 1.97)
    ax.set_ylim(0.70, 1.032)
    ax.grid(axis="y", color=cfg["palette"]["neutral"]["grid"], linewidth=0.5, zorder=0)

    saved = save_figure(fig, args.out_dir / "box_plot", dpi=300, lock_width=True)
    plt.close(fig)
    print("Saved:", ", ".join(str(p) for p in saved))


if __name__ == "__main__":
    main()
