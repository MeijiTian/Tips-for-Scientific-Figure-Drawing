#!/usr/bin/env python3
"""Minimal IEEE double-column medical image comparison & error map figure.

Synthesizes a crisp 512x512 MRI-like phantom so every embedded image panel
achieves > 300 effective DPI inside the final PDF.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter

TEMPLATES_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATES_DIR))

from mpl_style import (  # noqa: E402
    add_radiological_markers,
    add_scale_bar,
    apply_paper_style,
    get_figsize,
    save_figure,
)


def make_phantom(n: int = 512) -> np.ndarray:
    """Create a synthetic axial brain-like MRI phantom in [0, 1]."""
    yy, xx = np.mgrid[-1:1:complex(0, n), -1:1:complex(0, n)]
    img = np.zeros((n, n), dtype=np.float64)

    # Outer skull ring
    skull = (xx / 0.72) ** 2 + (yy / 0.86) ** 2 <= 1.0
    skull_inner = (xx / 0.67) ** 2 + (yy / 0.81) ** 2 <= 1.0
    img[skull & ~skull_inner] = 0.25

    # Brain parenchyma (white + gray matter contrast)
    brain = (xx / 0.63) ** 2 + (yy / 0.77) ** 2 <= 1.0
    wm = (xx / 0.50) ** 2 + (yy / 0.62) ** 2 <= 1.0
    img[brain] = 0.52
    img[wm] = 0.72

    # Mild cortical texture for realism
    rng = np.random.default_rng(7)
    texture = gaussian_filter(rng.normal(0.0, 0.08, (n, n)), sigma=5.0)
    img[brain] += texture[brain]

    # Symmetric ventricles
    vent_l = ((xx + 0.12) / 0.085) ** 2 + ((yy + 0.04) / 0.22) ** 2 <= 1.0
    vent_r = ((xx - 0.12) / 0.085) ** 2 + ((yy + 0.04) / 0.22) ** 2 <= 1.0
    img[vent_l | vent_r] = 0.12

    # Fine focal structures inside ROI region
    lesion_1 = ((xx - 0.22) / 0.048) ** 2 + ((yy - 0.18) / 0.040) ** 2 <= 1.0
    lesion_2 = ((xx - 0.30) / 0.022) ** 2 + ((yy - 0.14) / 0.022) ** 2 <= 1.0
    lesion_3 = ((xx - 0.24) / 0.016) ** 2 + ((yy - 0.26) / 0.028) ** 2 <= 1.0
    img[lesion_1] = 0.90
    img[lesion_2] = 0.22
    img[lesion_3] = 0.94

    # Smooth slightly and keep background clean
    img = gaussian_filter(img, sigma=0.7)
    img[~skull] = 0.0
    return np.clip(img, 0.0, 1.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate example comparison + error map figure (IEEE double-col).")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--style", type=Path, default=TEMPLATES_DIR / "paper_style.yaml")
    args = parser.parse_args()

    cfg = apply_paper_style(args.style)
    figsize = get_figsize(venue="ieee", column="double", height_in=3.45, style=cfg)
    fig = plt.figure(figsize=figsize, layout="none")
    # Explicitly disable constrained_layout even when global rcParams enables it
    fig.set_layout_engine("none")

    # 2x4 image panels + slim right-side colorbar column
    gs = GridSpec(
        2,
        5,
        figure=fig,
        width_ratios=[1.0, 1.0, 1.0, 1.0, 0.055],
        wspace=0.06,
        hspace=0.22,
        left=0.048,
        right=0.922,
        top=0.912,
        bottom=0.115,
    )

    gt = make_phantom(512)
    rng = np.random.default_rng(123)
    brain_mask = gt > 0.05

    # Simulate realistic reconstruction artifacts
    base_a = gaussian_filter(gt, sigma=2.6) + brain_mask * rng.normal(0.0, 0.024, gt.shape)
    base_b = gaussian_filter(gt, sigma=1.45) + brain_mask * rng.normal(0.0, 0.015, gt.shape)
    ours = gaussian_filter(gt, sigma=0.55) + brain_mask * rng.normal(0.0, 0.006, gt.shape)
    base_a = np.clip(base_a, 0.0, 1.0)
    base_b = np.clip(base_b, 0.0, 1.0)
    ours = np.clip(ours, 0.0, 1.0)

    # Add slight positive/negative structured ring bias in Base A & small residual in Ours
    yy, xx = np.mgrid[-1:1:512j, -1:1:512j]
    ring = np.sin(18.0 * np.sqrt(xx**2 + yy**2)) * brain_mask
    base_a = np.clip(base_a + 0.045 * ring, 0.0, 1.0)
    ours = np.clip(ours + 0.012 * ring * ((xx - 0.15) > 0), 0.0, 1.0)

    accent_hex = cfg["palette"]["primary"]["accent"]
    roi_x, roi_y, roi_w, roi_h = 286, 268, 86, 86  # pixels covering focal structures

    row1_items = [
        ("Ground Truth", gt, False),
        ("Baseline A", base_a, False),
        ("Baseline B", base_b, False),
        (cfg["methods"]["ours"]["label"], ours, True),
    ]

    row1_axes = []
    for col, (title, img, is_ours) in enumerate(row1_items):
        ax = fig.add_subplot(gs[0, col])
        row1_axes.append(ax)
        ax.imshow(img, cmap="gray", vmin=0.0, vmax=1.0, aspect="equal", interpolation="lanczos")
        ax.set_title(title, fontsize=8.0, fontweight="bold" if is_ours else "regular", pad=4)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_edgecolor(cfg["palette"]["primary"]["ours"] if is_ours else cfg["palette"]["neutral"]["spine"])
            spine.set_linewidth(1.1 if is_ours else 0.55)

        # ROI rectangle + quiet lower-left zoom inset
        ax.add_patch(Rectangle((roi_x, roi_y), roi_w, roi_h, fill=False, edgecolor=accent_hex, linewidth=0.85))
        axins = ax.inset_axes([0.02, 0.02, 0.31, 0.31])
        axins.imshow(
            img[roi_y : roi_y + roi_h, roi_x : roi_x + roi_w],
            cmap="gray",
            vmin=0.0,
            vmax=1.0,
            aspect="equal",
            interpolation="nearest",
        )
        axins.set_xticks([])
        axins.set_yticks([])
        for sp in axins.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor(accent_hex)
            sp.set_linewidth(0.75)

        if col == 0:
            add_radiological_markers(ax, left="R", right="L", top="A", color="white", fontsize=6.2, pad=0.035)
            add_scale_bar(
                ax,
                length_mm=30.0,
                pixel_spacing_mm=0.35,
                image_shape=gt.shape,
                label="30 mm",
                location="lower right",
                color="white",
                fontsize=5.8,
                linewidth=1.4,
            )

    # Row 2, Col 0: zero-centered signed residual map (Baseline A - GT) to showcase diverging scale
    signed_res = base_a - gt
    ax_res = fig.add_subplot(gs[1, 0])
    norm_div = TwoSlopeNorm(vcenter=0.0, vmin=-0.12, vmax=0.12)
    im_div = ax_res.imshow(
        signed_res,
        cmap=cfg["palette"]["error_maps"]["diverging"],
        norm=norm_div,
        aspect="equal",
        interpolation="lanczos",
    )
    ax_res.set_title("Residual: Base. A − GT", fontsize=7.5, pad=4)
    ax_res.set_xticks([])
    ax_res.set_yticks([])
    for sp in ax_res.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(cfg["palette"]["neutral"]["spine"])
        sp.set_linewidth(0.55)

    # Force layout draw so aspect="equal" axes return exact rendered boxes
    fig.canvas.draw()
    pos_gt = row1_axes[0].get_position()
    pos_res = ax_res.get_position()
    cax_div = fig.add_axes([pos_res.x0, pos_res.y0 - 0.042, pos_res.width, 0.022])
    cbar_div = fig.colorbar(im_div, cax=cax_div, orientation="horizontal")
    cbar_div.set_ticks([-0.12, 0.0, 0.12])
    cbar_div.ax.tick_params(labelsize=5.8, length=2.0, pad=1.5)
    cbar_div.outline.set_linewidth(0.45)

    # Row 2, Cols 1-3: unidirectional |Error| magnitude maps sharing magma scale
    err_vmax = 0.16
    err_items = [
        ("|Error|: Baseline A", np.abs(base_a - gt)),
        ("|Error|: Baseline B", np.abs(base_b - gt)),
        ("|Error|: Ours", np.abs(ours - gt)),
    ]
    im_err = None
    for idx, (title, emap) in enumerate(err_items, start=1):
        ax_e = fig.add_subplot(gs[1, idx])
        im_err = ax_e.imshow(
            emap,
            cmap=cfg["palette"]["error_maps"]["unidirectional"],
            vmin=0.0,
            vmax=err_vmax,
            aspect="equal",
            interpolation="lanczos",
        )
        psnr = -10.0 * np.log10(np.mean(emap**2) + 1e-12)
        ax_e.set_title(f"{title} ({psnr:.1f} dB)", fontsize=7.3, fontweight="bold" if idx == 3 else "regular", pad=4)
        ax_e.set_xticks([])
        ax_e.set_yticks([])
        for sp in ax_e.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor(cfg["palette"]["neutral"]["spine"])
            sp.set_linewidth(0.55)

    # Shared unidirectional colorbar in dedicated right column
    cax_err = fig.add_subplot(gs[1, 4])
    cbar_err = fig.colorbar(im_err, cax=cax_err)
    cbar_err.set_label("|Error| (a.u.)", fontsize=6.8)
    cbar_err.set_ticks([0.0, 0.04, 0.08, 0.12, 0.16])
    cbar_err.ax.tick_params(labelsize=6.0, length=2.0, pad=2.0)
    cbar_err.outline.set_linewidth(0.5)

    # Crisp panel labels anchored outside each row's leftmost panel border
    fig.text(pos_gt.x0 - 0.030, pos_gt.y1 + 0.008, "a", fontsize=9.0, fontweight="bold", va="bottom", ha="left")
    fig.text(pos_res.x0 - 0.030, pos_res.y1 + 0.008, "b", fontsize=9.0, fontweight="bold", va="bottom", ha="left")

    saved = save_figure(fig, args.out_dir / "comparison_error_map", dpi=300, lock_width=True)
    plt.close(fig)
    print("Saved:", ", ".join(str(p) for p in saved))


if __name__ == "__main__":
    main()
