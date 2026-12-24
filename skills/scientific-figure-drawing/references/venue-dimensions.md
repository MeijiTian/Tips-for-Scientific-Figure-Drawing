# Venue Canvas Dimensions & Typography / 顶会与顶刊画布尺寸与字号速查表

Always design figures at the **exact final rendered width** of the target venue (or an exact integer multiple when working in PowerPoint/Inkscape) so font sizes match the paper body text without scaling distortion.
绘制图表时，请直接按目标会议/期刊的**最终排印宽度**设置画布（使用 PowerPoint/Inkscape 时可取整数倍），确保插图字号与正文视觉比例一致、避免缩放失真。

## 1. Quick Reference Table / 栏宽与字号速查表

| Venue Key (`--venue`) | Target Venue / 会议或期刊 | Single Col / 单栏 | 1.5 Col / 1.5栏 | Double Col / 双栏 | Max Height / 最大高度 | Body / Caption | Figure Text (min / target) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `cvpr` / `iccv` | CVPR / ICCV / WACV | `3.25 in` (`82.55 mm`) | — | `6.875 in` (`174.6 mm`) | `8.875 in` (`225.4 mm`) | `10 pt` / `9 pt` | `6.5 pt` / `7–9 pt` |
| `eccv` / `miccai` / `lncs` | ECCV / MICCAI (Springer LNCS) | `4.80 in` (`122 mm`) | — | `4.80 in` (`122 mm`) | `7.60 in` (`193 mm`) | `10 pt` / `9 pt` | `6.5 pt` / `7–9 pt` |
| `ieee` / `tpami` / `tmi` | IEEE TPAMI / TMI / TIP / TCI | `3.50 in` (`88.9 mm`) | — | `7.16 in` (`181.9 mm`) | `9.16 in` (`232.7 mm`) | `9–10 pt` / `8 pt` | `6 pt` / `7–8.5 pt` |
| `neurips` / `iclr` | NeurIPS / ICLR (1-column) | `5.50 in` (`139.7 mm`) | — | `5.50 in` (`139.7 mm`) | `9.00 in` (`228.6 mm`) | `10 pt` / `10 pt` | `7 pt` / `7.5–9.5 pt` |
| `icml` | ICML | `3.25 in` (`82.55 mm`) | — | `6.75 in` (`171.45 mm`) | `9.00 in` (`228.6 mm`) | `10 pt` / `9 pt` | `6.5 pt` / `7–9 pt` |
| `nature` | Nature Portfolio | `3.50 in` (`89 mm`) | `4.72 in` (`120 mm`) | `7.20 in` (`183 mm`) | `9.72 in` (`247 mm`) | `8–9 pt` / `7–8 pt` | `5 pt` / `5–7 pt` (panel `a,b`: **8 pt bold**) |
| `media` / `elsevier` | Medical Image Analysis (Elsevier) | `3.54 in` (`90 mm`) | `5.51 in` (`140 mm`) | `7.48 in` (`190 mm`) | `9.45 in` (`240 mm`) | `9–10 pt` / `8–9 pt` | `6.5 pt` / `7–9 pt` |
| `jci` | J. Clinical Investigation (JCI) | `3.35 in` (`85 mm`) | `4.72 in` (`120 mm`) | `7.09 in` (`180 mm`) | `9.06 in` (`230 mm`) | `9 pt` / `8 pt` | `6 pt` / `7–8 pt` (≥300 DPI color; ≥600 DPI combo) |

> **Note / 说明**: Always double-check the latest Call for Papers or author kit if a venue updates its LaTeX style file.
> 若目标期刊/会议更新了最新版 LaTeX 模板，请以当年官方 Author Guidelines 为准。

## 2. Font Size Hierarchy / 字号层级建议

In general, keep figure text **within one size level below the body text**:
通常图内文字**不超过正文降一级**：

| Element / 元素 | Recommended Size / 建议字号 (`1×` canvas) | Weight / 字重 |
| :--- | :---: | :--- |
| Panel labels (`a`, `b`, `(a)`, `(b)`) | `8.5–9.5 pt` (`8 pt` for Nature) | Bold / 加粗 |
| Axis labels & subplot titles | `8.0–8.5 pt` | Regular (Bold for `(Ours)`) |
| Tick labels & legend text | `6.5–7.5 pt` | Regular |
| Annotations / scale bars / p-values | `6.5–7.5 pt` | Regular / Medium |

## 3. Canvas & Export Rules / 画布与导出细则

1. **Integer-Multiplier Rule (PPT / Inkscape) / 整数倍规则**:
   - Working at `2×` canvas width (e.g., `6.50 in` for a `3.25 in` CVPR column) requires **`2×` font sizes** (e.g., `16 pt` in PowerPoint renders as `8 pt` in LaTeX) and **`2×` stroke widths**.
   - 在 PPT/Inkscape 中若以 `2×` 宽度作图（如 CVPR 单栏用 `6.50 in`），字号和线宽也必须同步放大 `2×`（`16 pt` → 排印后 `8 pt`）。
2. **Avoid `bbox_inches="tight"` Width Drift / 防止 `tight` 导致宽度漂移**:
   - In Matplotlib, `bbox_inches="tight"` crops or expands the PDF page box unpredictably, breaking exact column width alignment. Use `constrained_layout=True` and save with `bbox_inches=None` (`lock_width=True` in `templates/mpl_style.py`).
   - Matplotlib 的 `bbox_inches="tight"` 会改变输出 PDF 的物理宽度。建议启用 `constrained_layout=True` 并使用 `bbox_inches=None`（即 `mpl_style.py` 中的 `lock_width=True`）锁死栏宽。
3. **Panel Density / 单行面板密度**:
   - Single-column figures (`3.25–3.54 in`): prefer **≤ 7 image panels per row** (ideally 4–5 for comfortable reading and annotations).
   - Double-column figures (`6.75–7.48 in`): typically 5–8 panels per row with thin consistent gutters (`0.02–0.05 in`).
4. **Resolution & Vector Export / 分辨率与导出格式**:
   - Export line plots, bar/box plots, and method diagrams as **vector PDF** (with `pdf.fonttype = 42` so TrueType fonts embed cleanly—never Type 3).
   - Any embedded raster images (microscopy, MRI/CT slices) must achieve **≥ 300 effective DPI** at their printed panel size (≥ 600 DPI for JCI combination art).
