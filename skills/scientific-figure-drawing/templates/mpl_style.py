#!/usr/bin/env python3
"""Cross-platform Matplotlib style & helper utilities for scientific figures.

Reads a single-paper visual contract (`paper_style.yaml`), automatically picks
the best installed sans-serif font across macOS/Windows/Linux, disables LaTeX
unless explicitly requested and `pdflatex` is installed, and locks exact venue
column widths during vector PDF export.
"""

from __future__ import annotations

import contextlib
import copy
import shutil
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib as mpl
import matplotlib.font_manager as fm
from matplotlib.patches import ConnectionPatch, Rectangle

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None  # Optional dependency; defaults remain usable without PyYAML.


# Exact column widths in inches (synchronized with references/venue-dimensions.md)
VENUE_WIDTHS_IN: dict[str, dict[str, float]] = {
    "cvpr": {"single": 3.25, "double": 6.875},
    "iccv": {"single": 3.25, "double": 6.875},
    "wacv": {"single": 3.25, "double": 6.875},
    "eccv": {"single": 4.80, "double": 4.80},
    "miccai": {"single": 4.80, "double": 4.80},
    "lncs": {"single": 4.80, "double": 4.80},
    "ieee": {"single": 3.50, "double": 7.16},
    "tpami": {"single": 3.50, "double": 7.16},
    "tmi": {"single": 3.50, "double": 7.16},
    "tip": {"single": 3.50, "double": 7.16},
    "tci": {"single": 3.50, "double": 7.16},
    "neurips": {"single": 5.50, "double": 5.50},
    "iclr": {"single": 5.50, "double": 5.50},
    "icml": {"single": 3.25, "double": 6.75},
    "nature": {"single": 3.50, "1.5": 4.72, "double": 7.20},
    "media": {"single": 3.54, "1.5": 5.51, "double": 7.48},
    "elsevier": {"single": 3.54, "1.5": 5.51, "double": 7.48},
    "jci": {"single": 3.35, "1.5": 4.72, "double": 7.09},
}

DEFAULT_STYLE: dict[str, Any] = {
    "paper": {
        "title": "Untitled Paper",
        "venue": "cvpr",
        "default_column": "single",
        "dpi": 300,
        "use_tex": False,
    },
    "canvas": {
        "single_in": None,
        "one_and_half_in": None,
        "double_in": None,
    },
    "typography": {
        "preferred_fonts": [
            "Arial",
            "Helvetica",
            "Aptos",
            "Arimo",
            "Liberation Sans",
            "Inter",
            "Noto Sans",
            "DejaVu Sans",
        ],
        "base_size_pt": 8.0,
        "title_size_pt": 8.5,
        "label_size_pt": 8.0,
        "tick_size_pt": 7.0,
        "legend_size_pt": 7.0,
        "annotation_size_pt": 7.0,
    },
    "palette": {
        "primary": {
            "ours": "#0072B2",
            "accent": "#D55E00",
            "secondary": "#009E73",
        },
        "neutral": {
            "ink": "#1F2933",
            "spine": "#4A5568",
            "muted": "#6E7781",
            "grid": "#E2E6EA",
            "surface": "#F4F6F8",
        },
        "semantic": {
            "warning": "#C0392B",
            "positive": "#009E73",
        },
        "soft_fills": {
            "ours": "#E6F1F8",
            "accent": "#FBECE5",
            "secondary": "#E5F5F0",
            "neutral": "#F4F6F8",
        },
        "error_maps": {
            "unidirectional": "magma",
            "diverging": "RdBu_r",
        },
    },
    "methods": {
        "ours": {
            "label": "MethodName (Ours)",
            "color": "#0072B2",
            "marker": "o",
            "linestyle": "-",
            "linewidth": 2.0,
            "hatch": "",
            "zorder": 10,
            "is_ours": True,
        },
        "baseline_a": {
            "label": "Baseline A",
            "color": "#D55E00",
            "marker": "s",
            "linestyle": "--",
            "linewidth": 1.3,
            "hatch": "///",
            "zorder": 6,
            "is_ours": False,
        },
        "baseline_b": {
            "label": "Baseline B",
            "color": "#009E73",
            "marker": "^",
            "linestyle": "-.",
            "linewidth": 1.3,
            "hatch": "\\\\\\",
            "zorder": 5,
            "is_ours": False,
        },
        "baseline_c": {
            "label": "Baseline C",
            "color": "#6E7781",
            "marker": "D",
            "linestyle": ":",
            "linewidth": 1.2,
            "hatch": "...",
            "zorder": 4,
            "is_ours": False,
        },
    },
}


def _deep_merge(base: dict[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        elif value is not None:
            merged[key] = copy.deepcopy(value)
    return merged


def load_paper_style(path: str | Path | None = None) -> dict[str, Any]:
    """Load `paper_style.yaml` and deep-merge it over `DEFAULT_STYLE`."""
    if path is None:
        return copy.deepcopy(DEFAULT_STYLE)

    style_path = Path(path)
    if not style_path.exists():
        raise FileNotFoundError(f"paper_style.yaml not found: {style_path}")

    if yaml is None:
        raise ImportError(
            "PyYAML is required to parse custom YAML files. "
            "Install it with `pip install pyyaml` or pass path=None."
        )

    with style_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    if not isinstance(raw, Mapping):
        raise ValueError(f"Expected a YAML mapping in {style_path}")
    return _deep_merge(DEFAULT_STYLE, raw)


def has_pdflatex() -> bool:
    """Return True if `pdflatex` is available on PATH."""
    return shutil.which("pdflatex") is not None


def detect_available_sans_font(preferred: Sequence[str] | None = None) -> list[str]:
    """Return installed sans-serif fonts ordered by preference, ending with DejaVu Sans."""
    candidates = list(preferred or DEFAULT_STYLE["typography"]["preferred_fonts"])
    installed_lower = {f.name.lower(): f.name for f in fm.fontManager.ttflist}

    ordered: list[str] = []
    seen: set[str] = set()
    for name in candidates:
        matched = installed_lower.get(name.lower())
        if matched and matched.lower() not in seen:
            ordered.append(matched)
            seen.add(matched.lower())

    if "dejavu sans" not in seen:
        ordered.append("DejaVu Sans")
    return ordered


def apply_paper_style(
    style: dict[str, Any] | str | Path | None = None,
    use_tex: bool | None = None,
) -> dict[str, Any]:
    """Apply publication-grade Matplotlib rcParams from a paper style contract."""
    if not isinstance(style, dict):
        cfg = load_paper_style(style)
    else:
        cfg = _deep_merge(DEFAULT_STYLE, style)

    typo = cfg["typography"]
    neutral = cfg["palette"]["neutral"]
    paper = cfg["paper"]

    font_order = detect_available_sans_font(typo.get("preferred_fonts"))
    primary_font = font_order[0]

    req_tex = bool(paper.get("use_tex", False)) if use_tex is None else bool(use_tex)
    enable_tex = req_tex and has_pdflatex()

    mpl.rcParams.update(
        {
            # TrueType embedding (never Type 3) / 嵌入 TrueType 字体，严禁 Type 3
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            # Single cross-platform sans-serif family
            "font.family": "sans-serif",
            "font.sans-serif": font_order,
            "mathtext.fontset": "dejavusans",
            "text.usetex": enable_tex,
            "axes.unicode_minus": False,
            # Typography sizes (1x final column width)
            "font.size": float(typo["base_size_pt"]),
            "axes.titlesize": float(typo["title_size_pt"]),
            "axes.titleweight": "regular",
            "axes.labelsize": float(typo["label_size_pt"]),
            "xtick.labelsize": float(typo["tick_size_pt"]),
            "ytick.labelsize": float(typo["tick_size_pt"]),
            "legend.fontsize": float(typo["legend_size_pt"]),
            # Clean spines, ticks, and grids
            "text.color": neutral["ink"],
            "axes.labelcolor": neutral["ink"],
            "axes.edgecolor": neutral["spine"],
            "axes.linewidth": 0.7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
            "grid.color": neutral["grid"],
            "grid.linewidth": 0.5,
            "grid.linestyle": "-",
            "xtick.color": neutral["spine"],
            "ytick.color": neutral["spine"],
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": 2.8,
            "ytick.major.size": 2.8,
            "xtick.major.width": 0.65,
            "ytick.major.width": 0.65,
            # Legend & lines
            "legend.frameon": False,
            "legend.handlelength": 1.8,
            "legend.handletextpad": 0.45,
            "legend.columnspacing": 1.0,
            "lines.linewidth": 1.4,
            "lines.markersize": 4.0,
            # Layout & export (lock exact figure width)
            "figure.constrained_layout.use": True,
            "figure.dpi": 150,
            "savefig.dpi": int(paper.get("dpi", 300)),
            "savefig.facecolor": "white",
            "savefig.edgecolor": "none",
            "savefig.bbox": "standard",
        }
    )

    cfg["_resolved"] = {
        "primary_font": primary_font,
        "font_order": font_order,
        "text_usetex": enable_tex,
    }
    return cfg


def get_venue_width_in(
    venue: str | None = None,
    column: str | None = None,
    style: Mapping[str, Any] | None = None,
) -> float:
    """Resolve exact target column width in inches."""
    cfg = style or DEFAULT_STYLE
    v = (venue or cfg.get("paper", {}).get("venue", "cvpr")).lower()
    col = str(column or cfg.get("paper", {}).get("default_column", "single")).lower()

    canvas = cfg.get("canvas", {}) or {}
    if col == "single" and canvas.get("single_in"):
        return float(canvas["single_in"])
    if col in ("1.5", "one_and_half") and canvas.get("one_and_half_in"):
        return float(canvas["one_and_half_in"])
    if col == "double" and canvas.get("double_in"):
        return float(canvas["double_in"])

    if v not in VENUE_WIDTHS_IN:
        valid = ", ".join(sorted(VENUE_WIDTHS_IN))
        raise ValueError(f"Unknown venue '{v}'. Choose one of: {valid}")

    widths = VENUE_WIDTHS_IN[v]
    if col in widths:
        return widths[col]
    if col in ("1.5", "one_and_half"):
        return widths.get("double", widths["single"])
    raise ValueError(f"Unknown column '{col}' for venue '{v}'. Available: {list(widths)}")


def get_figsize(
    venue: str | None = None,
    column: str | None = None,
    aspect: float = 0.68,
    height_in: float | None = None,
    style: Mapping[str, Any] | None = None,
) -> tuple[float, float]:
    """Return `(width_in, height_in)` locked to a venue column width."""
    width = get_venue_width_in(venue=venue, column=column, style=style)
    height = float(height_in) if height_in is not None else round(width * aspect, 3)
    return (width, height)


def get_method_style(method_key: str, style: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Return fixed color/marker/linestyle/hatch dictionary for a method."""
    cfg = style or DEFAULT_STYLE
    methods = cfg.get("methods", {})
    if method_key not in methods:
        raise KeyError(
            f"Method '{method_key}' not registered in paper_style.yaml. "
            f"Known methods: {list(methods)}"
        )
    return copy.deepcopy(methods[method_key])


def save_figure(
    fig: mpl.figure.Figure,
    output_stem: str | Path,
    dpi: int = 300,
    formats: Sequence[str] = ("pdf", "png"),
    lock_width: bool = True,
    pad_inches: float = 0.03,
) -> list[Path]:
    """Export figure to vector PDF and/or high-DPI PNG while preserving column width."""
    stem = Path(output_stem)
    stem.parent.mkdir(parents=True, exist_ok=True)

    save_kwargs: dict[str, Any] = {"dpi": dpi, "facecolor": "white", "edgecolor": "none"}
    if lock_width:
        save_kwargs["bbox_inches"] = None
    else:
        save_kwargs["bbox_inches"] = "tight"
        save_kwargs["pad_inches"] = pad_inches

    saved: list[Path] = []
    # Matplotlib 3.9+ resets layout_engine=None to rcParams during PDF savefig;
    # guard manual-layout figures so PDF and PNG exports stay identical.
    had_no_engine = fig.get_layout_engine() is None
    ctx = (
        mpl.rc_context({"figure.constrained_layout.use": False})
        if had_no_engine
        else contextlib.nullcontext()
    )
    with ctx:
        for fmt in formats:
            ext = fmt.lstrip(".").lower()
            out_path = stem.with_suffix(f".{ext}")
            fig.savefig(out_path, format=ext, **save_kwargs)
            if had_no_engine:
                fig.set_layout_engine("none")
            saved.append(out_path)
    return saved


def add_zoom_inset(
    ax: mpl.axes.Axes,
    bounds: tuple[float, float, float, float],
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    edgecolor: str = "#4A5568",
    linewidth: float = 0.7,
    connect: bool = True,
    show_ticks: bool = False,
) -> mpl.axes.Axes:
    """Add a clean zoomed inset axis connected to a rectangle in the parent axis."""
    axins = ax.inset_axes(list(bounds))
    axins.set_xlim(xlim)
    axins.set_ylim(ylim)
    for spine in axins.spines.values():
        spine.set_visible(True)
        spine.set_edgecolor(edgecolor)
        spine.set_linewidth(linewidth)
    if not show_ticks:
        axins.set_xticks([])
        axins.set_yticks([])

    rect = Rectangle(
        (xlim[0], ylim[0]),
        xlim[1] - xlim[0],
        ylim[1] - ylim[0],
        fill=False,
        edgecolor=edgecolor,
        linewidth=linewidth,
        linestyle="--",
        zorder=8,
    )
    ax.add_patch(rect)

    if connect:
        corners = [
            ((xlim[0], ylim[1]), (0.0, 1.0)),
            ((xlim[1], ylim[0]), (1.0, 0.0)),
        ]
        for xy_data, xy_axes in corners:
            con = ConnectionPatch(
                xyA=xy_data,
                coordsA=ax.transData,
                xyB=xy_axes,
                coordsB=axins.transAxes,
                color=edgecolor,
                linewidth=linewidth * 0.8,
                linestyle=":",
                alpha=0.85,
            )
            ax.add_artist(con)
    return axins


def add_significance_bracket(
    ax: mpl.axes.Axes,
    x1: float,
    x2: float,
    y: float,
    height: float,
    text: str,
    color: str = "#1F2933",
    linewidth: float = 0.7,
    fontsize: float = 7.0,
) -> None:
    """Draw a minimal statistical significance bracket (e.g., `***`, `p < 0.01`)."""
    ax.plot(
        [x1, x1, x2, x2],
        [y, y + height, y + height, y],
        color=color,
        linewidth=linewidth,
        clip_on=False,
    )
    ax.text(
        (x1 + x2) / 2.0,
        y + height * 1.15,
        text,
        ha="center",
        va="bottom",
        color=color,
        fontsize=fontsize,
        clip_on=False,
    )


def add_scale_bar(
    ax: mpl.axes.Axes,
    length_mm: float,
    pixel_spacing_mm: float,
    image_shape: tuple[int, int],
    label: str | None = None,
    location: str = "lower right",
    color: str = "white",
    margin_frac: float = 0.06,
    linewidth: float = 1.6,
    fontsize: float = 6.5,
) -> None:
    """Draw a physical scale bar (e.g., `10 mm`) onto a medical/microscopy image panel."""
    h, w = image_shape[:2]
    bar_px = length_mm / pixel_spacing_mm
    pad_x = w * margin_frac
    pad_y = h * margin_frac

    if "right" in location:
        x2 = w - pad_x
        x1 = x2 - bar_px
    else:
        x1 = pad_x
        x2 = x1 + bar_px

    if "lower" in location:
        y = h - pad_y
        text_y = y - h * 0.03
        va = "bottom"
    else:
        y = pad_y
        text_y = y + h * 0.03
        va = "top"

    ax.plot([x1, x2], [y, y], color=color, linewidth=linewidth, solid_capstyle="butt")
    bar_label = label if label is not None else f"{length_mm:g} mm"
    ax.text(
        (x1 + x2) / 2.0,
        text_y,
        bar_label,
        color=color,
        ha="center",
        va=va,
        fontsize=fontsize,
        fontweight="bold",
    )


def add_radiological_markers(
    ax: mpl.axes.Axes,
    left: str = "R",
    right: str = "L",
    top: str | None = None,
    bottom: str | None = None,
    color: str = "white",
    fontsize: float = 6.5,
    pad: float = 0.035,
) -> None:
    """Add explicit radiological orientation labels (`R`/`L`, optionally `A`/`P`/`S`/`I`)."""
    text_kw = dict(
        transform=ax.transAxes,
        color=color,
        fontsize=fontsize,
        fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.08", facecolor="none", edgecolor="none"),
    )
    ax.text(pad, 0.5, left, ha="left", va="center", **text_kw)
    ax.text(1.0 - pad, 0.5, right, ha="right", va="center", **text_kw)
    if top:
        ax.text(0.5, 1.0 - pad, top, ha="center", va="top", **text_kw)
    if bottom:
        ax.text(0.5, pad, bottom, ha="center", va="bottom", **text_kw)


def add_panel_label(
    ax: mpl.axes.Axes,
    label: str,
    x: float = -0.02,
    y: float = 1.04,
    fontsize: float = 8.5,
    color: str = "#1F2933",
) -> None:
    """Add a clean bold panel label (`a`, `b`, `(a)`, etc.) in axes coordinates."""
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        fontsize=fontsize,
        fontweight="bold",
        color=color,
        ha="left",
        va="bottom",
    )
