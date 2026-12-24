# Palettes, Colormaps & Redundant Encodings / 配色、色图与冗余编码规范

Keep **chromatic primary colors ≤ 3** per figure, complemented by neutral grays (`#222222`, `#444444`, `#7A828A`, `#E2E6EA`). Always verify distinguishability under **color vision deficiency (CVD)** and **grayscale printing**.
每张图尽量将**主色控制在 3 种以内**，辅以中性灰阶；同时确保**色盲友好**与**灰度打印可读**。

## 1. Ready-to-Use Palettes (Exact Hex) / 预设色板

### A. Okabe-Ito Academic Core (Contrast / 对比强调首选)
Globally recognized colorblind-safe triad.
国际通用的色盲友好高对比三色组：

| Role / 用途 | Color Name | Hex | Typical Use / 常见用途 |
| :--- | :--- | :---: | :--- |
| Primary 1 (Ours) | Deep Blue | `#0072B2` | Proposed method `(Ours)` / 本文方法 |
| Primary 2 (Key Baseline) | Vermilion | `#D55E00` | Strongest baseline or highlight / 关键对比基线或警告 |
| Primary 3 (Secondary) | Bluish Green | `#009E73` | Reference / normal / safe state / 参考基线或正常状态 |
| Muted Extra 1 | Slate Gray | `#6E7781` | Classical / minor baseline / 传统或次要方法 |
| Muted Extra 2 | Reddish Purple | `#CC79A7` | Optional 5th curve (use distinct marker) / 第 5 条曲线 |

### B. Editorial Triad (ML/CV Clean + Soft Diagram Fills / 论文框图与结果图统一)
Matches well across method diagrams (soft fills) and result plots (solid strokes).
适合方法框图（浅色填充）与结果图（实色线条）保持跨图视觉语言统一：

| Role / 用途 | Stroke / Plot Hex | Soft Fill Hex (Diagrams) | Typical Use / 常见用途 |
| :--- | :---: | :---: | :--- |
| Primary 1 | `#2B5C8F` | `#E8F1FA` | Proposed module / `(Ours)` |
| Primary 2 | `#D95F43` | `#FCECE8` | Loss / error highlight / key contrast |
| Primary 3 | `#2A9D8F` | `#E6F5F3` | Encoder / auxiliary / safe metric |
| Neutral Frame | `#4A5568` | `#F4F6F8` | Input/output blocks / baselines |

### C. Sequential Blue Progression (Hierarchy & Ablations / 渐进层级与消融实验)
Use for ordered parameter sweeps (e.g., `k=1,2,4,8`) or nested ablations.
用于表达递增超参数或逐步叠加模块：

| Step | Hex | Relative Luminance Feel |
| :--- | :---: | :--- |
| Level 1 (Lowest) | `#C6DBEF` | Very light blue / 最浅 |
| Level 2 | `#6BAED6` | Light-mid blue / 浅中 |
| Level 3 | `#2171B5` | Rich blue / 中深 |
| Level 4 (Full / Best) | `#084594` | Deep navy / 最深 |

### D. Colorblind-Safe Semantic Pair / 语义对（警告 vs 正常）
Avoid pure traffic-light red (`#FF0000`) + lime green (`#00FF00`). Always pair color with non-color cues (`↑`/`↓`, markers, or hatch).
避免高饱和红绿配对；务必叠加箭头、符号或纹理解耦颜色语义：

| Semantic Meaning / 语义 | Recommended Hex | Pair With / 配合符号 |
| :--- | :---: | :--- |
| Warning / Error / Worse | `#C0392B` or `#D55E00` | `▼`, dashed line, `×` |
| Safe / Normal / Better | `#009E73` or `#1B9E77` | `▲`, solid line, `✓` |

## 2. Redundant Non-Color Encodings / 非颜色冗余编码

Color alone fails in grayscale printouts and for ~8% of male readers. Always double-encode:
仅靠颜色无法兼顾灰度打印和色觉异常读者，请始终使用双重编码：

| Series Role / 序列角色 | Line Style | Marker | Line Width | `zorder` | Box / Bar Hatch |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`(Ours)`** | Solid `"-"` | Circle `"o"` | `2.0 pt` | `10` | `""` (solid clean fill) |
| Baseline A | Dashed `"--"` | Square `"s"` | `1.3 pt` | `6` | `"///"` |
| Baseline B | Dash-dot `"-."` | Triangle `"^"` | `1.3 pt` | `5` | `"\\\\\\"` |
| Baseline C | Dotted `":"` | Diamond `"D"` | `1.3 pt` | `4` | `"..."` |
| Optional Baseline D | Loosely dashed `(0, (4, 2))` | Cross-X `"X"` | `1.2 pt` | `3` | `"xxx"` |

## 3. Error Map & Continuous Colormaps / 误差图与连续色图规范

| Data Type / 数据类型 | Recommended Colormaps / 推荐色图 | Normalization / 归一化要求 |
| :--- | :--- | :--- |
| **Unidirectional Error** (`\|pred - gt\|`, uncertainty) | `magma`, `inferno`, `viridis`, `YlOrRd` | Shared `vmin=0`, consistent `vmax` across all methods |
| **Bidirectional Signed Residual** (`pred - gt`) | `RdBu_r`, `coolwarm`, `PuOr` | Zero-centered `TwoSlopeNorm(vcenter=0, vmin=-M, vmax=M)` |
| **Grayscale Anatomical Images** | `gray` | Shared window/level (`vmin`, `vmax`) across all methods |

> **Strictly Banned / 明确禁用**: `jet`, `rainbow`, `hsv`, `gist_rainbow`, `nipy_spectral`. Their non-monotonic luminance creates false edges and distorts quantitative error perception.
> 严禁使用 `jet` / `rainbow` / `hsv` 等彩虹色图——其剧烈亮度跳变会制造伪边缘，误导读者判断误差大小。

- Always attach a **labeled colorbar with units** (e.g., `|Error| (a.u.)`, `Residual (HU)`).
- 请始终为误差图/定量图添加**带物理单位的 Colorbar**，并在同一组对比面板间锁定相同的 `vmin`/`vmax`。
