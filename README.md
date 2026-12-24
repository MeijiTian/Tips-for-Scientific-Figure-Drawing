# Tips for Scientific Figure Drawing

 I would like to share some practical experience I have gained from preparing figures for ML/CV conference and journal papers.

## Use as an AI Agent Skill / 作为 AI Agent Skill 使用

This repository ships a cross-platform, bilingual (`EN / 中文`) [Agent Skill](https://agentskills.io) at [`skills/scientific-figure-drawing/`](./skills/scientific-figure-drawing/SKILL.md) compatible with **Antigravity**, **Claude Code**, **Codex**, and **Cursor**.

本仓库内置跨平台、中英双语的 AI Agent Skill（[`skills/scientific-figure-drawing/`](./skills/scientific-figure-drawing/SKILL.md)），可直接用于 **Antigravity / Claude Code / Codex / Cursor**：

### One-Command Install / 一键安装

```bash
npx skills add MeijiTian/Tips-for-Scientific-Figure-Drawing
```

### Manual / Symlink Install / 手动或软链安装

```bash
git clone https://github.com/MeijiTian/Tips-for-Scientific-Figure-Drawing.git

# Antigravity (global)
ln -s "$(pwd)/Tips-for-Scientific-Figure-Drawing/skills/scientific-figure-drawing" ~/.gemini/config/skills/scientific-figure-drawing

# Claude Code (global)
ln -s "$(pwd)/Tips-for-Scientific-Figure-Drawing/skills/scientific-figure-drawing" ~/.claude/skills/scientific-figure-drawing

# Codex (global)
ln -s "$(pwd)/Tips-for-Scientific-Figure-Drawing/skills/scientific-figure-drawing" ~/.codex/skills/scientific-figure-drawing

# Cursor (per-project)
ln -s "$(pwd)/Tips-for-Scientific-Figure-Drawing/skills/scientific-figure-drawing" <project>/.cursor/skills/scientific-figure-drawing
```

> **Local Overrides / 本机个性化覆盖**：The open-source skill stays 100% portable (no hardcoded paths, virtualenvs, or private packages). Keep machine-specific preferences (custom Python paths, domain colormaps) in your local `GEMINI.md` / `AGENTS.md` / `CLAUDE.md`.
> 开源 Skill 保持 100% 跨平台可移植（无任何本机绝对路径或私有包）；个人环境偏好请放在本机 `GEMINI.md` / `AGENTS.md` / `CLAUDE.md` 中覆盖。

### What's Inside / 仓库结构与核心能力

- **3 Task Modes SOP**：Mode A（Matplotlib 数据图/对比图 + 自动体检 + 视觉自检）、Mode B（扁平圆角方法图/SVG 公式）、Mode C（5 维结构化审图）。
- **Single-Paper Visual Contract**：[`paper_style.yaml`](./skills/scientific-figure-drawing/templates/paper_style.yaml) 锁死整篇论文的栏宽、字体、≤ 3 主色及每个方法的 `color + marker + hatch`。
- **Executable Auditor**：[`audit_figure.py`](./skills/scientific-figure-drawing/scripts/audit_figure.py) 自动检测 PDF/PNG 物理宽度、内嵌无衬线字体（拦截 Type 3）、光栅有效 DPI（≥ 300）与边缘裁切。
- **Optional OSS Font Installer**：[`install_oss_fonts.py`](./skills/scientific-figure-drawing/scripts/install_oss_fonts.py) 帮助 Linux 用户一键安装开源 Google 无衬线字体（`Arimo` / `Inter` / `Noto Sans` / `IBM Plex Sans`）。
- **Runnable Examples**：折线图、分组箱线图（hatch + 显著性标注）、医学影像对比+误差图（512×512）、圆角 SVG 方法框图。

```text
Tips-for-Scientific-Figure-Drawing/
├── README.md
├── LICENSE
└── skills/
    └── scientific-figure-drawing/
        ├── SKILL.md                           # Core rules, 3-mode SOP, progressive-disclosure index
        ├── references/
        │   ├── venue-dimensions.md            # CVPR/IEEE/MICCAI/NeurIPS/ICML/Nature/MedIA/JCI table
        │   ├── palettes-and-colormaps.md      # <=3 primary hex palettes, hatches, error colormaps
        │   ├── method-diagrams.md             # Flat rounded boxes, subtle shadows, SVG LaTeX math
        │   └── medical-imaging.md             # L/R orientation, voxel aspect, HU windows, scale bars
        ├── scripts/
        │   ├── audit_figure.py                # Automated PDF/PNG PASS/WARN/FAIL auditor
        │   └── install_oss_fonts.py           # Optional open-source sans-serif font installer
        └── templates/
            ├── paper_style.yaml               # Single-paper cross-figure visual contract
            ├── mpl_style.py                   # Cross-platform Matplotlib rcParams & plot helpers
            └── examples/
                ├── line_chart.py
                ├── box_plot.py
                ├── comparison_error_map.py
                └── method_diagram_svg.py
```

---

 # Overview
In my view, a well-designed scientific figure usually depends on the following three aspects:

1. **Format**: All figures should maintain a consistent visual style, including font size, color scheme, and layout. Before pursuing aesthetics, readability should always come first.
2. **Font**: **Sans-serif** fonts are generally recommended, such as `Arial`, `Aptos`, or `Myriad Pro`. The font size in figures should satisfy submission requirements and is usually not smaller than the body text by more than one size level.
3. **Color**: It is generally better to limit the main colors in a figure to no more than three, and choose colors according to the meaning you want to convey.
   + If you want to highlight contrast, use contrasting colors.
   + If you want to show hierarchy or continuity, use colors from the same palette with gradual variation.


  
## 1. Prepare Your Canvas
+ Many researchers use PowerPoint to create scientific figures. The first step is to set the **canvas size** based on the template of your target venue. For either single-column or double-column figures, it is helpful to set the canvas width equal to the template width, or to an integer multiple of it. This makes it easier to control font size and helps ensure that the text in the figure remains visually consistent with the main paper after insertion.
+ After finishing the figure, export it as a **high DPI PDF** and insert it into your LaTeX manuscript.

## 2. Method Diagrams and Teasers
+ Avoid placing too much text inside the figure. Try to replace long descriptions with symbols or concise visual cues, and move detailed explanations to the caption. That said, **readability should always come first**, and simplicity should never introduce ambiguity.
+ Mathematical symbols: equations created directly in PowerPoint are often not visually pleasing. I recommend using an online LaTeX equation editor, rendering the equation as an SVG, and then importing it into the figure. A useful website is [LaTeX Live Equation Editor](https://www.latexlive.com/).
+ Borders and arrows: a flat visual style is generally a good choice and aligns well with current design preferences. Rounded rectangles and rounded-tail arrows usually look cleaner. You can also add subtle shadows when appropriate to create a mild sense of depth.
+ Fonts: keep the text easy to read, and if possible, use only one font family throughout the figure. Differences can be introduced through bold or italic styles rather than switching fonts.

## 3. Comparative Result Figures
+ Keep each result panel at a reasonable and consistent size. For example, in a single-column figure, it is usually better not to place more than **seven images** in one row.
+ When showing error maps, use a consistent colormap from the same palette. I generally do not recommend using `jet`, because its abrupt color transitions can interfere with intuitive visual comparison.
+ Add a **color bar** when needed so that the meaning of the values is clear to the reader.
+ Method names should be clearly readable. It is often helpful to explicitly label your own method as `(Ours)`.
+ Preserve the original aspect ratio of the images. For medical images in particular, follow **standard radiological display conventions** when arranging them. 
   - For example, avoid flipping the brain upside down or reversing the orientation of the chest and back.

## 4. Line Charts and Statistical Plots
+ Line charts: use clearly distinguishable colors and markers to differentiate different curves.
+ Box plots: different textures or fill patterns can help separate groups more effectively.
+ Color choice: use colors from the same palette for progressive relationships, and use contrasting colors when you want to emphasize differences.

## 5. Choosing Colors
+ Keep the overall visual style consistent. 
  - For example, the colors used in result figures should match the visual language used in method diagrams.
+ Choose colors based on the meaning you want to convey. Color semantics matter: for instance, red often suggests warning or emphasis, while green is commonly associated with safety or normality.


## Acknowledgement

+ [JCI Figure Guidelines](https://www.jci.org/kiosks/publish/figures)
+ Bilibili: `学术论文作图规范`
   - [Mandatory Requirement](https://www.bilibili.com/video/BV1QoCAYCEwa/)
   - [Color Scheme (I)](https://www.bilibili.com/video/BV1fbwveoEWo/)
   - [Color Scheme (II)](https://www.bilibili.com/video/BV1C54nzmEdX/)
