---
name: scientific-figure-drawing
description: >-
  Creates, refines, and audits publication-ready scientific figures, plots,
  method diagrams, and medical imaging comparisons for ML/CV/biomedical papers
  (CVPR, IEEE, MICCAI, NeurIPS, Nature, MedIA, JCI). Enforces exact venue
  column widths, embedded sans-serif fonts, colorblind-safe palettes (<=3 main
  colors), cross-figure style contracts, and automated PDF/PNG audits. Use when
  asked to plot, redesign, critique, or verify paper figures (论文作图/画对比图/方法框图/审图).
  Do not use for web UI dashboards or quick throwaway exploratory sketches.
---

# Scientific Figure Drawing / 学术论文作图规范

A cross-platform, open-source skill for creating and auditing publication-grade figures across ML/CV conferences and biomedical journals.
面向机器学习、计算机视觉与医学影像顶会/顶刊的跨平台开源作图与自动审图规范。

## Core Rules / 核心铁律

1. **Readability first / 可读性优先**: Clarity beats decoration; never sacrifice legibility for compactness.
2. **Exact venue canvas / 精确栏宽**: Match the target venue's column width (or an exact integer multiple in PPT/Inkscape). Export vector PDF with `bbox_inches=None` (`lock_width=True`) so fonts do not distort.
3. **Single sans-serif family / 单一嵌入无衬线字体**: Use one family (`Arial`, `Helvetica`, `Aptos`, `Arimo`, `Inter`, `Noto Sans`, `DejaVu Sans`), set `pdf.fonttype = 42` (never Type 3), and build hierarchy with bold/italic/size.
4. **≤ 3 primary colors + redundant encoding / 主色 ≤ 3 且冗余编码**: Pair colorblind-safe palettes with distinct markers, linestyles, or hatches so figures remain legible in grayscale. Mark your approach as `(Ours)`.
5. **No rainbow colormaps / 禁用彩虹色图**: Never use `jet`/`rainbow`/`hsv`. Use `magma`/`inferno`/`viridis`/`YlOrRd` for unidirectional error and zero-centered `RdBu_r`/`coolwarm` for signed residuals, with shared `vmin`/`vmax` and labeled colorbars.
6. **Cross-figure contract / 单篇论文视觉契约**: Reuse one [paper_style.yaml](./templates/paper_style.yaml) across every figure in the same paper so method colors, markers, hatches, and fonts never drift.

## Portability & Local Overrides / 跨平台与本机解耦

This skill contains **zero hardcoded paths, virtualenvs, or private packages**. It auto-detects installed sans-serif fonts across macOS/Windows/Linux and only enables `text.usetex=True` when explicitly requested **and** `pdflatex` is found on `PATH`.
- Keep machine-specific preferences (custom conda/venv paths, domain colormaps, local font overrides) inside your personal `GEMINI.md` / `AGENTS.md` / `CLAUDE.md` — never hardcode them inside this skill.
- Linux users missing `Arial`/`Aptos` can run [`scripts/install_oss_fonts.py`](./scripts/install_oss_fonts.py) to install Apache/OFL sans-serif fonts (`Arimo`, `Inter`, `Noto Sans`, `IBM Plex Sans`).

## Three Task Modes (SOP) / 三种任务模式工作流

### Mode A｜Data & Comparative Plots / 数据图与对比图 (Python / Matplotlib)
1. Confirm target venue & column (`single` / `1.5` / `double`); load or initialize [paper_style.yaml](./templates/paper_style.yaml).
2. Read [venue-dimensions.md](./references/venue-dimensions.md), [palettes-and-colormaps.md](./references/palettes-and-colormaps.md), and (for MRI/CT/PET/pathology) [medical-imaging.md](./references/medical-imaging.md).
3. Start from [mpl_style.py](./templates/mpl_style.py) and the closest runnable template in `templates/examples/`; export both vector **PDF** and 300 DPI **PNG** preview.
4. Run automated hard checks:
   ```bash
   python3 scripts/audit_figure.py <figure.pdf> --venue <venue> --column <single|1.5|double> --strict
   ```
   (Or pass `--style paper_style.yaml`.) Fix every `FAIL` and address relevant `WARN` items.
5. **Multimodal visual self-check / 多模态视觉自检**: Open the exported PNG and inspect for overlapping labels, clipped ticks, legend occluding curves, uneven panel alignment, or missing `(Ours)` / units / scale bars. Fix and re-audit before delivery.

### Mode B｜Method Diagrams & Teasers / 方法图与 Teaser (SVG / Inkscape / PPT)
1. Read [method-diagrams.md](./references/method-diagrams.md) and reuse the exact `soft_fills` and `primary` hex codes from [paper_style.yaml](./templates/paper_style.yaml).
2. Draft a left→right or top→bottom layout blueprint with 15–25% whitespace, rounded rectangles, rounded-tail arrows, and minimal 1–3 word labels.
3. Render math equations as vector SVG via [LaTeX Live](https://www.latexlive.com/) or `pdflatex` + `dvisvgm --no-fonts` (avoid raw PowerPoint equations).
4. Start quickly from [method_diagram_svg.py](./templates/examples/method_diagram_svg.py) if helpful, export the final diagram as high-DPI vector PDF, then run `scripts/audit_figure.py`.

### Mode C｜Figure Critique / 论文审图
When given an existing PNG/PDF, first run `scripts/audit_figure.py` (when measurable), then inspect the image and return a structured report ordered by:
1. **Readability / 可读性** (overlaps, font size at printed width, clutter, legend placement)
2. **Canvas & Layout / 版式与画布** (width match, aspect ratio, whitespace, alignment, ≤ 7 panels/row)
3. **Typography / 字体** (single sans-serif family, embedded, no Type 3)
4. **Color & Semantics / 配色与语义** (≤ 3 main colors, CVD/grayscale safety, no `jet`, shared error scale + colorbar)
5. **Encoding & Medical Imaging / 编码与医学影像** (markers/hatches, `(Ours)` clarity, R/L orientation, voxel aspect, window/level, scale bar)

End every critique with **concrete, copy-pasteable fixes** ranked by impact (`Must Fix` / `Recommended` / `Polish`).

## On-Demand Resource Index / 按需加载索引

| Category / 类别 | File | When to Read / 何时读取 |
| :--- | :--- | :--- |
| Reference | [references/venue-dimensions.md](./references/venue-dimensions.md) | Exact column widths, heights & font sizes (CVPR, IEEE, MICCAI, NeurIPS, ICML, Nature, MedIA, JCI) |
| Reference | [references/palettes-and-colormaps.md](./references/palettes-and-colormaps.md) | Colorblind-safe Hex palettes, markers/hatches, error map colormaps |
| Reference | [references/method-diagrams.md](./references/method-diagrams.md) | Flat rounded-box diagrams, subtle shadows, SVG LaTeX equations |
| Reference | [references/medical-imaging.md](./references/medical-imaging.md) | Radiological L/R orientation, anisotropic `aspect`, HU/MRI windows, scale bars, qMRI maps |
| Script | [scripts/audit_figure.py](./scripts/audit_figure.py) | Verify PDF/PNG width, embedded fonts (no Type 3), raster DPI & clipping (`--json`, `--strict`) |
| Script | [scripts/install_oss_fonts.py](./scripts/install_oss_fonts.py) | Check or install open-source sans-serif fonts (`Arimo`, `Inter`, `Noto Sans`, `IBM Plex Sans`) |
| Template | [templates/paper_style.yaml](./templates/paper_style.yaml) | Single-paper visual contract (venue, fonts, ≤ 3 colors, per-method registry) |
| Template | [templates/mpl_style.py](./templates/mpl_style.py) | Cross-platform `rcParams`, font auto-detect, width-locked export, inset/bracket/scale-bar helpers |
| Example | [templates/examples/line_chart.py](./templates/examples/line_chart.py) | CVPR single-column line chart with error bands & zoom inset |
| Example | [templates/examples/box_plot.py](./templates/examples/box_plot.py) | IEEE single-column grouped box plot with hatches & significance bracket |
| Example | [templates/examples/comparison_error_map.py](./templates/examples/comparison_error_map.py) | IEEE double-column 2×4 medical comparison + residual & `\|Error\|` maps (512×512) |
| Example | [templates/examples/method_diagram_svg.py](./templates/examples/method_diagram_svg.py) | Pure-stdlib flat rounded-rectangle SVG pipeline synced to `paper_style.yaml` |

## Pre-Delivery Checklist / 交付前核对清单

- [ ] Width matches target venue column (`audit_figure.py`: `PASS`)
- [ ] Single embedded sans-serif font, zero Type 3 fonts (`audit_figure.py`: `PASS`)
- [ ] Pure vector or embedded rasters ≥ 300 effective DPI (`audit_figure.py`: `PASS`)
- [ ] No edge clipping or excessive blank margins (`audit_figure.py`: `PASS`)
- [ ] Chromatic primary colors ≤ 3; grayscale/colorblind distinguishable (markers/hatches)
- [ ] `(Ours)` clearly highlighted; error/quantitative maps have shared scale + units + no `jet`
- [ ] Medical images obey radiological orientation, voxel `aspect`, consistent window/level, scale bar
- [ ] Multimodal visual inspection passed with zero text overlaps or occluded data
