# Method Diagrams & Teasers (Mode B) / 方法图与 Teaser 设计规范

Use this guide whenever building conceptual pipelines, architecture diagrams, graphical abstracts, or paper teasers (SVG, HTML→SVG, Inkscape, or PowerPoint).
绘制方法流程图、网络架构图、图文摘要或首页 Teaser（SVG / Inkscape / PowerPoint）时，请遵循本规范。

## 1. Workflow / 设计流程

1. **Blueprint First / 先出布局草图**：Define reading direction (left→right or top→bottom), major stage boxes, input/output slots, and the **15–25% whitespace budget** before placing detailed arrows.
2. **Lock Palette to `paper_style.yaml` / 锁定论文配色**：Reuse the exact soft fills (`soft_fills`) and accent strokes (`primary`) from `paper_style.yaml` so method diagrams and quantitative plots share one visual identity across the entire paper.
3. **Minimal Text / 精简文字**：Keep node labels to **1–3 words** plus concise symbols or small tensor/image thumbnails. Move explanatory sentences to the caption—*without introducing ambiguity*.
4. **Vector Assembly & Export / 矢量导出**：Assemble cleanly in SVG / Inkscape / PowerPoint at exact venue width (or `2×`), then export as **high-DPI vector PDF** with embedded sans-serif fonts.

## 2. Visual Styling Rules / 视觉样式细则

- **Flat Vector Style / 扁平矢量风**：
  - Rounded rectangles (`rx = 6–10 px` in SVG viewBox ~1000 px wide; corner radius ~0.08–0.12 in in PPT).
  - Thin crisp strokes (`1.0–1.5 pt` at `1×` canvas) tinted darker than the box fill (avoid heavy `#000000` outlines).
  - Soft drop shadow is optional and must stay subtle (`opacity <= 0.12`, small blur radius).
- **Arrows & Flow / 箭头与连线**：
  - Prefer orthogonal or gently curved rounded-tail arrows with consistent arrowhead size (`markerWidth=6–8`).
  - Solid arrows for main forward dataflow; dashed arrows for loss supervision, skip connections, or optional inference-time feedback.
  - Never route arrows behind text labels or through unrelated blocks.
- **Highlighting `(Ours)` / 突出核心模块**：
  - Use the primary brand color (`#2B5C8F` or `#0072B2`), slightly thicker border (`1.6–2.0 pt`), or a subtle enclosing dashed group box to draw the eye to your novel contribution.
- **Single Font Family / 单一字体族**：
  - Stick to **one** sans-serif font family (`Arial`, `Helvetica`, `Aptos`, `Arimo`, `Inter`, or `Noto Sans`) across the entire diagram. Build hierarchy using **bold**, *italic*, and slight size steps (`7–9 pt` at `1×`).

## 3. Mathematical Equations / 公式渲染建议

Do **not** rely on raw PowerPoint equation boxes—they often mismatch font metrics and look jagged in PDF exports.
避免直接使用 PowerPoint 内置公式（字体易与图内无衬线字脱节）：

- **Quick Online Option / 在线工具**：Render equations to **SVG** using [LaTeX Live Equation Editor](https://www.latexlive.com/) and import directly into Inkscape/PowerPoint.
- **Local CLI Option / 本地命令行** (if `pdflatex` + `dvisvgm` are installed):
  ```bash
  pdflatex -interaction=nonstopmode eq.tex
  dvisvgm --no-fonts eq.dvi -o eq.svg
  ```
  (`--no-fonts` converts glyphs to pure vector outlines so equations never shift across machines or LaTeX compilers.)
- Match equation visual height (`x-height`) to adjacent text labels (`~7–8.5 pt` at `1×`).

## 4. Recommended Hybrid Pipeline / 推荐协同管线

| Step / 步骤 | Tool / 工具 | Purpose / 职责 |
| :--- | :--- | :--- |
| 1. Draft SVG / 原型草图 | `examples/method_diagram_svg.py` / Mermaid / HTML | Fast parametric boxes, exact `paper_style.yaml` hex colors |
| 2. Polish / 精细排版 | Inkscape / PowerPoint / Figma | Align thumbnails, drop SVG equations, tweak bezier arrows |
| 3. Export & Audit / 导出体检 | Vector PDF → `scripts/audit_figure.py` | Confirm column width, embedded fonts, ≥ 300 DPI thumbnails |
