# Medical Imaging Figure Conventions / 医学影像作图规范

Follow these conventions when visualizing MRI, CT, PET, ultrasound, X-ray, pathology, or quantitative parametric maps (e.g., T1/T2/ADC/SUV).
展示 MRI、CT、PET、超声、X 光、病理切片或定量参数图（T1/T2/ADC/SUV）时，请严格遵循以下医学影像规范。

## 1. Standard Radiological Orientation / 标准放射学朝向

Never display anatomy upside down or mirror left/right without explicit justification.
严禁将脑部倒置、胸背颠倒或未经说明随意镜像左右：

| Plane / 切面 | Top / 上 | Bottom / 下 | Viewer's Left / 画面左 | Viewer's Right / 画面右 |
| :--- | :---: | :---: | :---: | :---: |
| **Axial (横断面)** | Anterior (`A`) | Posterior (`P`) | Patient **Right (`R`)** | Patient **Left (`L`)** |
| **Coronal (冠状面)** | Superior (`S`) | Inferior (`I`) | Patient **Right (`R`)** | Patient **Left (`L`)** |
| **Sagittal (矢状面)** | Superior (`S`) | Inferior (`I`) | Anterior (`A`) | Posterior (`P`) |

> **Neurological convention note**: Some neuroimaging papers put patient Left on viewer's left. Whichever convention your journal requires, **label `R`/`L` (and `A`/`P` if relevant) explicitly** inside at least the reference panel and state it in the caption.
> **神经影像提示**：部分神经科学期刊采用“左在左”惯例；无论采用哪种约定，请至少在参考图中**显式标注 `R`/`L`**，并在 Caption 中写明。

## 2. Anisotropic Voxel Aspect Ratio / 各向异性体素长宽比校正

Medical volumes frequently have unequal in-plane or through-plane spacing (e.g., `0.5 × 0.5 × 3.0 mm³`). Never distort anatomy by plotting with `aspect="auto"` or assuming square pixels on reformatted slices.
医学体数据常存在各向异性体素间距，切忌使用 `aspect="auto"` 拉伸或压扁器官：

```python
# spacing_row, spacing_col in millimeters (from NIfTI/DICOM header)
ax.imshow(slice_2d, cmap="gray", vmin=vmin, vmax=vmax, aspect=spacing_row / spacing_col)
```

## 3. Window / Level Consistency / 统一窗宽窗位

- **Shared scale across methods / 跨方法锁定**：Compute `vmin` and `vmax` once from Ground Truth (or a fixed clinical window) and apply the **exact same values** to every baseline and `(Ours)`. Never let `imshow` auto-scale per panel!
- **CT Hounsfield Units (HU)** reference windows (level `L`, width `W` → `vmin = L - W/2`, `vmax = L + W/2`):
  - Brain: `L = 40, W = 80` (`0` to `80 HU`)
  - Soft tissue / Abdomen: `L = 40, W = 400` (`-160` to `240 HU`)
  - Lung: `L = -600, W = 1500` (`-1350` to `150 HU`)
  - Bone: `L = 400, W = 1800` (`-500` to `1300 HU`)
- **MRI Magnitude**: Typically clip to `[0, np.percentile(gt[mask], 99.5)]` (or `[p1, p99.5]`) and report units/normalization if relevant.

## 4. Quantitative Maps / 定量参数图规范

| Map Type / 参数图 | Recommended Colormap / 推荐色图 | Notes / 注意事项 |
| :--- | :--- | :--- |
| T1 / T2 / T2* / ADC / T1ρ | `viridis`, `magma`, `plasma`, `cividis` | Mask background to black or neutral white; colorbar with `ms` or `mm²/s` |
| PET / SUV | `inferno`, `magma`, `gray_r` | Report SUV range and window clearly |
| Optional scientific maps | `cmcrameri` (`lipari`, `navia`, `batlow`) | Perceptually uniform if installed; keep built-in fallbacks |
| **Forbidden / 禁用** | `jet`, `rainbow`, `hsv` | Creates misleading perceptual boundaries |

## 5. Scale Bars, ROIs & Embedded Resolution / 标尺、ROI 放大与分辨率

- **Physical scale bar**: Draw an accurate scale bar (`10 mm`, `2 cm`, `100 μm`) using `pixel_spacing_mm` (see `add_scale_bar` in `templates/mpl_style.py`) inside a quiet corner of the reference panel.
- **ROI zoom boxes**: Use thin crisp rectangles (`lw=0.8–1.0 pt`) in a single accent color (`#D95F43` or `#FFD166`) with non-occluding zoomed insets placed consistently across all compared methods.
- **Raster DPI**: Check embedded resolution with `scripts/audit_figure.py`. As a rule of thumb, a `1.5 in` wide panel needs **≥ 450 px** width (at least `512×512` for crisp zoom insets) so effective DPI stays **≥ 300 PPI**. Use `interpolation="nearest"` only if showing discrete segmentation masks; otherwise `"bilinear"`/`"lanczos"` avoids aliasing without oversmoothing.
- **Method labels**: Keep method headers legible above columns (or aligned at left for rows), explicitly marking your approach as `(Ours)` in bold.
