#!/usr/bin/env python3
"""Automated scientific figure auditor (PDF / PNG / JPEG / TIFF).

Checks publication readiness against target venue dimensions, font embedding
and sans-serif consistency, effective embedded raster DPI, and border margins /
clipping. Outputs a human-readable PASS/WARN/FAIL table or structured JSON.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Synchronized with references/venue-dimensions.md and templates/mpl_style.py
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

SERIF_HINTS = (
    "times",
    "cmr",
    "cmmi",
    "cmsy",
    "cmex",
    "georgia",
    "palatino",
    "garamond",
    "cambria",
    "nimbusrom",
    "bookman",
    "century",
    "charter",
    "minion",
    "libertine",
    "serif",
)

MATH_HINTS = ("symbol", "stix", "cmmi", "cmsy", "cmex", "latinmodernmath", "cambriamath", "dejavusans-oblique")

# Tokens that should not be counted as distinct families when they represent sans-serif variants
FAMILY_SUFFIX_RE = re.compile(
    r"[-,_](bolditalic|boldoblique|bold|italic|oblique|regular|medium|semibold|demibold|"
    r"light|extralight|black|heavy|thin|narrow|condensed|mt|psmt|std|pro|display|text|"
    r"book|roman|upright|bi|bd|it|rg|w[0-9]|vf)+$",
    re.IGNORECASE,
)


@dataclass
class CheckResult:
    name: str
    status: str  # PASS | WARN | FAIL | SKIP
    detail: str
    remediation: str = ""


def _run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=False)
    except OSError:
        return None


def _normalize_font_family(raw_name: str) -> str:
    name = raw_name.strip()
    # Strip PDF 6-letter subset tag (e.g., ABCDEF+Arial-BoldMT)
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    # Iteratively strip trailing style suffixes
    prev = None
    while prev != name:
        prev = name
        name = FAMILY_SUFFIX_RE.sub("", name)
    name = re.sub(r"(PSMT|MT|PS)$", "", name)
    name = re.sub(r"[\s_-]+", "", name).lower()
    return name


def _is_serif_family(raw_name: str) -> bool:
    low = raw_name.lower()
    if "sans" in low:
        return False
    return any(tok in low for tok in SERIF_HINTS)


def _is_math_font(raw_name: str) -> bool:
    low = raw_name.lower()
    return any(tok in low for tok in MATH_HINTS)


def _resolve_target_width(args: argparse.Namespace) -> tuple[float | None, str]:
    if args.width_in is not None:
        return float(args.width_in), f"custom {args.width_in:.3f} in"

    venue = args.venue
    column = args.column
    style_width: float | None = None

    if args.style:
        style_path = Path(args.style)
        if not style_path.exists():
            raise FileNotFoundError(f"Style file not found: {style_path}")
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise ImportError("PyYAML is required to read --style files.") from exc
        with style_path.open("r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
        paper = cfg.get("paper", {}) or {}
        canvas = cfg.get("canvas", {}) or {}
        venue = venue or paper.get("venue")
        column = column or paper.get("default_column", "single")
        if column == "single" and canvas.get("single_in"):
            style_width = float(canvas["single_in"])
        elif column in ("1.5", "one_and_half") and canvas.get("one_and_half_in"):
            style_width = float(canvas["one_and_half_in"])
        elif column == "double" and canvas.get("double_in"):
            style_width = float(canvas["double_in"])

    if style_width is not None:
        return style_width, f"{args.style} ({column}: {style_width:.3f} in)"

    if not venue:
        return None, "unspecified"

    v = venue.lower()
    col = (column or "single").lower()
    if v not in VENUE_WIDTHS_IN:
        raise ValueError(f"Unknown venue '{v}'. Valid: {', '.join(sorted(VENUE_WIDTHS_IN))}")
    widths = VENUE_WIDTHS_IN[v]
    if col in widths:
        w = widths[col]
        return w, f"{v} {col}-col ({w:.3f} in / {w * 25.4:.1f} mm)"
    if col in ("1.5", "one_and_half"):
        w = widths.get("double", widths["single"])
        return w, f"{v} fallback ({w:.3f} in / {w * 25.4:.1f} mm)"
    raise ValueError(f"Unknown column '{col}' for venue '{v}'.")


def _pdf_page_size_in(pdf_path: Path) -> tuple[float, float, str] | None:
    # 1. pypdf / PyPDF2
    for mod_name in ("pypdf", "PyPDF2"):
        try:
            mod = __import__(mod_name)
            reader = mod.PdfReader(str(pdf_path))
            page = reader.pages[0]
            box = page.cropbox if page.cropbox is not None else page.mediabox
            return float(box.width) / 72.0, float(box.height) / 72.0, mod_name
        except Exception:
            continue

    # 2. PyMuPDF (fitz)
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        rect = doc[0].rect
        doc.close()
        return float(rect.width) / 72.0, float(rect.height) / 72.0, "fitz"
    except Exception:
        pass

    # 3. Poppler pdfinfo
    if shutil.which("pdfinfo"):
        res = _run_cmd(["pdfinfo", str(pdf_path)])
        if res and res.returncode == 0:
            m = re.search(r"Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", res.stdout)
            if m:
                return float(m.group(1)) / 72.0, float(m.group(2)) / 72.0, "pdfinfo"

    # 4. Pure-Python fallback regex on CropBox / MediaBox
    try:
        raw = pdf_path.read_bytes()
        for box_name in (b"/CropBox", b"/MediaBox"):
            m = re.search(
                box_name + rb"\s*\[\s*(-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s*\]",
                raw,
            )
            if m:
                x0, y0, x1, y1 = (float(v) for v in m.groups())
                return abs(x1 - x0) / 72.0, abs(y1 - y0) / 72.0, "raw-pdf"
    except Exception:
        pass

    return None


def _check_width(
    width_in: float,
    height_in: float,
    target_in: float | None,
    target_desc: str,
    backend: str,
) -> CheckResult:
    w_mm = width_in * 25.4
    h_mm = height_in * 25.4
    measured = f"{width_in:.3f} × {height_in:.3f} in ({w_mm:.1f} × {h_mm:.1f} mm) [{backend}]"
    if target_in is None:
        return CheckResult(
            name="Canvas Width",
            status="PASS",
            detail=f"{measured}; no target venue specified",
            remediation="Pass --venue (e.g., --venue cvpr --column single) to enforce exact column width.",
        )

    rel_err = abs(width_in - target_in) / target_in
    mult = width_in / target_in
    nearest_mult = round(mult)

    if rel_err <= 0.05:
        return CheckResult(
            name="Canvas Width",
            status="PASS",
            detail=f"{measured} matches {target_desc} (Δ={rel_err * 100:.1f}%)",
        )
    if nearest_mult in (2, 3) and abs(mult - nearest_mult) / nearest_mult <= 0.05:
        return CheckResult(
            name="Canvas Width",
            status="WARN",
            detail=f"{measured} is ~{nearest_mult}× of {target_desc}",
            remediation=f"Acceptable for PPT/Inkscape master canvas if font sizes are scaled {nearest_mult}×; prefer 1× for direct LaTeX plots.",
        )
    if rel_err <= 0.15:
        return CheckResult(
            name="Canvas Width",
            status="WARN",
            detail=f"{measured} differs from {target_desc} by {rel_err * 100:.1f}%",
            remediation="Use constrained_layout=True and save with bbox_inches=None (lock_width=True) to match exact column width.",
        )
    return CheckResult(
        name="Canvas Width",
        status="FAIL",
        detail=f"{measured} differs from {target_desc} by {rel_err * 100:.1f}%",
        remediation=f"Set figsize width to {target_in:.3f} in ({target_in * 25.4:.1f} mm) so LaTeX font sizes do not distort.",
    )


def _parse_pdffonts(output: str) -> list[dict[str, str]]:
    """Parse `pdffonts` using the dashed rule line so spaces inside font types stay intact."""
    lines = output.splitlines()
    sep_idx = None
    for idx, line in enumerate(lines):
        if re.match(r"^-+\s+-+", line):
            sep_idx = idx
            break
    if sep_idx is None or sep_idx == 0:
        return []

    header_line = lines[sep_idx - 1]
    sep_line = lines[sep_idx]

    spans = [(m.start(), m.end()) for m in re.finditer(r"-+", sep_line)]
    col_names = [header_line[s:e].strip().lower() for s, e in spans]
    # Ensure the last column extends to the end of each line (e.g., object ID)
    fonts: list[dict[str, str]] = []
    for line in lines[sep_idx + 1 :]:
        if not line.strip():
            continue
        row: dict[str, str] = {}
        for i, (name, (s, e)) in enumerate(zip(col_names, spans)):
            end = len(line) if i == len(spans) - 1 else e
            row[name] = line[s:end].strip() if s < len(line) else ""
        fonts.append(row)
    return fonts


def _inspect_pdf_fonts(pdf_path: Path) -> CheckResult:
    entries: list[dict[str, str]] = []
    backend = ""

    # 1. Poppler pdffonts (most accurate for type & embedding flags)
    if shutil.which("pdffonts"):
        res = _run_cmd(["pdffonts", str(pdf_path)])
        if res and res.returncode == 0:
            entries = _parse_pdffonts(res.stdout)
            backend = "pdffonts"

    # 2. PyMuPDF fallback
    if not backend:
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(pdf_path))
            seen: set[tuple[str, str]] = set()
            for page in doc:
                for f in page.get_fonts(full=True):
                    # (xref, ext, type, basefont, name, encoding, ...)
                    ftype, basefont = str(f[2]), str(f[3])
                    key = (basefont, ftype)
                    if key not in seen:
                        seen.add(key)
                        entries.append({"name": basefont, "type": ftype, "emb": "yes"})
            doc.close()
            backend = "fitz"
        except Exception:
            pass

    if not backend:
        return CheckResult(
            name="PDF Fonts",
            status="SKIP",
            detail="Neither `pdffonts` nor `PyMuPDF (fitz)` is available",
            remediation="Install poppler-utils (`pdffonts`) or PyMuPDF (`pip install pymupdf`).",
        )

    if not entries:
        return CheckResult(
            name="PDF Fonts",
            status="PASS",
            detail=f"No text fonts found (pure vector outlines or raster only) [{backend}]",
        )

    type3_fonts: list[str] = []
    unembedded: list[str] = []
    serif_fonts: list[str] = []
    text_families: set[str] = set()

    for row in entries:
        name = row.get("name", "")
        ftype = row.get("type", "")
        emb = row.get("emb", "yes").lower()

        if "type 3" in ftype.lower() or ftype.lower() == "type3":
            type3_fonts.append(name or ftype)
        if emb == "no":
            unembedded.append(name)
        if _is_serif_family(name):
            serif_fonts.append(name)
        if not _is_math_font(name):
            fam = _normalize_font_family(name)
            if fam:
                text_families.add(fam)

    issues: list[str] = []
    remediations: list[str] = []
    status = "PASS"

    if type3_fonts:
        status = "FAIL"
        issues.append(f"Type 3 font(s): {', '.join(sorted(set(type3_fonts)))}")
        remediations.append("Set `pdf.fonttype = 42` and `ps.fonttype = 42` in Matplotlib rcParams.")
    if unembedded:
        status = "FAIL"
        issues.append(f"unembedded font(s): {', '.join(sorted(set(unembedded)))}")
        remediations.append("Export PDF with all fonts embedded (or convert outlines in Inkscape/Ghostscript).")
    if serif_fonts:
        if status == "PASS":
            status = "WARN"
        issues.append(f"serif font(s): {', '.join(sorted(set(serif_fonts)))}")
        remediations.append("Prefer a single sans-serif family (Arial, Helvetica, Aptos, Arimo, Inter, Noto Sans).")
    if len(text_families) > 1:
        if status == "PASS":
            status = "WARN"
        issues.append(f"multiple text families ({len(text_families)}): {', '.join(sorted(text_families))}")
        remediations.append("Use one sans-serif family across the figure; create hierarchy via bold/italic/size.")

    if not issues:
        fam_str = ", ".join(sorted(text_families)) or "embedded"
        return CheckResult(
            name="PDF Fonts",
            status="PASS",
            detail=f"{len(entries)} embedded font object(s), single sans-serif family ({fam_str}), no Type 3 [{backend}]",
        )

    return CheckResult(
        name="PDF Fonts",
        status=status,
        detail="; ".join(issues) + f" [{backend}]",
        remediation=" ".join(remediations),
    )


def _inspect_pdf_rasters(pdf_path: Path, min_dpi: int) -> CheckResult:
    ppis: list[float] = []
    backend = ""

    # 1. Poppler pdfimages -list
    if shutil.which("pdfimages"):
        res = _run_cmd(["pdfimages", "-list", str(pdf_path)])
        if res and res.returncode == 0:
            backend = "pdfimages"
            for line in res.stdout.splitlines()[2:]:
                parts = line.split()
                if len(parts) < 14:
                    continue
                img_type = parts[2].lower()
                if img_type in ("smask", "stencil"):
                    continue
                try:
                    width_px = int(parts[3])
                    height_px = int(parts[4])
                    x_ppi = float(parts[12])
                    y_ppi = float(parts[13])
                except ValueError:
                    continue
                if width_px <= 4 and height_px <= 4:
                    continue
                ppis.append(min(x_ppi, y_ppi))

    # 2. PyMuPDF fallback
    if not backend:
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(pdf_path))
            backend = "fitz"
            for page in doc:
                for info in page.get_image_info():
                    bbox = info.get("bbox")
                    w_px, h_px = info.get("width", 0), info.get("height", 0)
                    if not bbox or w_px <= 4 or h_px <= 4:
                        continue
                    w_in = max((bbox[2] - bbox[0]) / 72.0, 1e-6)
                    h_in = max((bbox[3] - bbox[1]) / 72.0, 1e-6)
                    ppis.append(min(w_px / w_in, h_px / h_in))
            doc.close()
        except Exception:
            pass

    if not backend:
        return CheckResult(
            name="Raster DPI",
            status="SKIP",
            detail="Neither `pdfimages` nor `PyMuPDF (fitz)` is available",
            remediation="Install poppler-utils (`pdfimages`) or PyMuPDF (`pip install pymupdf`).",
        )

    if not ppis:
        return CheckResult(
            name="Raster DPI",
            status="PASS",
            detail=f"Pure vector PDF (0 embedded raster images) [{backend}]",
        )

    low = min(ppis)
    high = max(ppis)
    detail = f"{len(ppis)} raster image(s); effective DPI range {low:.0f}–{high:.0f} (min required: {min_dpi}) [{backend}]"
    if low >= min_dpi:
        return CheckResult(name="Raster DPI", status="PASS", detail=detail)
    if low >= 200:
        return CheckResult(
            name="Raster DPI",
            status="WARN",
            detail=detail,
            remediation=f"Increase source image resolution so every panel embeds at >= {min_dpi} effective DPI.",
        )
    return CheckResult(
        name="Raster DPI",
        status="FAIL",
        detail=detail,
        remediation=f"Embedded raster is too low-resolution ({low:.0f} DPI < 200). Use higher-res source arrays (>= {min_dpi} PPI at printed width).",
    )


def _check_margins_from_image(
    img_path: Path,
    max_whitespace_ratio: float,
    backend: str,
) -> CheckResult:
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return CheckResult(
            name="Margins & Clipping",
            status="SKIP",
            detail="Pillow and numpy are required for whitespace/clipping analysis",
            remediation="Install with `pip install pillow numpy`.",
        )

    with Image.open(img_path) as im:
        rgb = np.asarray(im.convert("RGB"))

    h, w, _ = rgb.shape
    non_white = np.any(rgb < 250, axis=2)
    if not np.any(non_white):
        return CheckResult(
            name="Margins & Clipping",
            status="FAIL",
            detail=f"Page appears completely blank [{backend}]",
            remediation="Check figure rendering code and saved output.",
        )

    ys, xs = np.where(non_white)
    top = int(ys.min())
    bottom = int(h - 1 - ys.max())
    left = int(xs.min())
    right = int(w - 1 - xs.max())

    ratios = {
        "top": top / h,
        "bottom": bottom / h,
        "left": left / w,
        "right": right / w,
    }
    border_touch = [k for k, v in {"top": top, "bottom": bottom, "left": left, "right": right}.items() if v == 0]
    excess_ws = [f"{k}={v * 100:.1f}%" for k, v in ratios.items() if v > max_whitespace_ratio]

    ratio_str = ", ".join(f"{k}={v * 100:.1f}%" for k, v in ratios.items())
    if border_touch:
        return CheckResult(
            name="Margins & Clipping",
            status="WARN",
            detail=f"Non-white ink touches edge(s) ({', '.join(border_touch)}); margins: {ratio_str} [{backend}]",
            remediation="Possible clipped text/ticks. Add modest layout padding (constrained_layout or pad_inches).",
        )
    if excess_ws:
        return CheckResult(
            name="Margins & Clipping",
            status="WARN",
            detail=f"Excessive whitespace ({', '.join(excess_ws)} > {max_whitespace_ratio * 100:.0f}%); margins: {ratio_str} [{backend}]",
            remediation="Tighten figsize aspect ratio or subplot padding to remove wasted borders.",
        )
    return CheckResult(
        name="Margins & Clipping",
        status="PASS",
        detail=f"Clean borders, no edge clipping ({ratio_str}) [{backend}]",
    )


def _audit_pdf(pdf_path: Path, args: argparse.Namespace, target_in: float | None, target_desc: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    size_info = _pdf_page_size_in(pdf_path)
    if size_info is None:
        results.append(
            CheckResult(
                name="Canvas Width",
                status="SKIP",
                detail="Could not determine PDF page dimensions",
                remediation="Install poppler-utils (`pdfinfo`), pypdf, or PyMuPDF.",
            )
        )
    else:
        results.append(_check_width(size_info[0], size_info[1], target_in, target_desc, size_info[2]))

    results.append(_inspect_pdf_fonts(pdf_path))
    results.append(_inspect_pdf_rasters(pdf_path, args.min_dpi))

    # Render page 1 to PNG for margin/clipping inspection
    rendered = False
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = Path(tmpdir) / "page1.png"
        if shutil.which("pdftoppm"):
            res = _run_cmd(["pdftoppm", "-png", "-r", "150", "-singlefile", str(pdf_path), str(tmp_png.with_suffix(""))])
            if res and res.returncode == 0 and tmp_png.exists():
                results.append(_check_margins_from_image(tmp_png, args.max_whitespace_ratio, "pdftoppm"))
                rendered = True
        if not rendered:
            try:
                import fitz  # type: ignore

                doc = fitz.open(str(pdf_path))
                pix = doc[0].get_pixmap(dpi=150)
                pix.save(str(tmp_png))
                doc.close()
                results.append(_check_margins_from_image(tmp_png, args.max_whitespace_ratio, "fitz"))
                rendered = True
            except Exception:
                pass
    if not rendered:
        results.append(
            CheckResult(
                name="Margins & Clipping",
                status="SKIP",
                detail="Neither `pdftoppm` nor `PyMuPDF (fitz)` is available to render PDF preview",
                remediation="Install poppler-utils (`pdftoppm`) or PyMuPDF.",
            )
        )
    return results


def _audit_raster(img_path: Path, args: argparse.Namespace, target_in: float | None, target_desc: str) -> list[CheckResult]:
    try:
        from PIL import Image
    except ImportError:
        return [
            CheckResult(
                name="Raster Audit",
                status="SKIP",
                detail="Pillow is required to audit PNG/JPEG/TIFF images",
                remediation="Install with `pip install pillow`.",
            )
        ]

    results: list[CheckResult] = []
    with Image.open(img_path) as im:
        w_px, h_px = im.size
        dpi_info = im.info.get("dpi")
        mode = im.mode

    if dpi_info and dpi_info[0] > 0 and dpi_info[1] > 0:
        x_dpi, y_dpi = float(dpi_info[0]), float(dpi_info[1])
        w_in = w_px / x_dpi
        h_in = h_px / y_dpi
        eff_dpi = min(x_dpi, y_dpi)
        results.append(_check_width(w_in, h_in, target_in, target_desc, f"PNG {w_px}×{h_px}px"))
        if eff_dpi >= args.min_dpi - 1.0:
            results.append(
                CheckResult(
                    name="Image DPI",
                    status="PASS",
                    detail=f"{x_dpi:.0f} × {y_dpi:.0f} DPI (min required: {args.min_dpi}, mode={mode})",
                )
            )
        elif eff_dpi >= 200:
            results.append(
                CheckResult(
                    name="Image DPI",
                    status="WARN",
                    detail=f"{x_dpi:.0f} × {y_dpi:.0f} DPI < {args.min_dpi} (mode={mode})",
                    remediation=f"Export at >= {args.min_dpi} DPI for print quality.",
                )
            )
        else:
            results.append(
                CheckResult(
                    name="Image DPI",
                    status="FAIL",
                    detail=f"{x_dpi:.0f} × {y_dpi:.0f} DPI < 200 (mode={mode})",
                    remediation=f"Re-export at >= {args.min_dpi} DPI (or use vector PDF).",
                )
            )
    elif target_in is not None:
        eff_dpi = w_px / target_in
        status = "PASS" if eff_dpi >= args.min_dpi else ("WARN" if eff_dpi >= 200 else "FAIL")
        results.append(
            CheckResult(
                name="Image DPI",
                status=status,
                detail=f"No DPI metadata; {w_px}px at {target_desc} yields {eff_dpi:.0f} effective DPI",
                remediation="" if status == "PASS" else f"Export with explicit dpi={args.min_dpi} or >= {int(target_in * args.min_dpi)} px width.",
            )
        )
    else:
        results.append(
            CheckResult(
                name="Image DPI",
                status="WARN",
                detail=f"No DPI metadata in {w_px} × {h_px}px image (mode={mode})",
                remediation="Save raster previews with explicit DPI metadata or pass --venue to compute effective DPI.",
            )
        )

    results.append(_check_margins_from_image(img_path, args.max_whitespace_ratio, "PIL"))
    return results


def _overall_status(results: list[CheckResult]) -> str:
    statuses = {r.status for r in results}
    if "FAIL" in statuses:
        return "FAIL"
    if "WARN" in statuses:
        return "WARN"
    return "PASS"


def _format_table(path: Path, results: list[CheckResult], overall: str) -> str:
    lines = [f"Figure Audit: {path}", "-" * 72]
    for r in results:
        lines.append(f"[{r.status:<4}] {r.name:<18} {r.detail}")
        if r.remediation and r.status in ("WARN", "FAIL", "SKIP"):
            lines.append(f"       -> Fix: {r.remediation}")
    lines.append("-" * 72)
    lines.append(f"OVERALL: {overall}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit scientific PDF/PNG figures for venue width, fonts, raster DPI, and margins."
    )
    parser.add_argument("input_path", help="Path to PDF, PNG, JPEG, or TIFF figure.")
    parser.add_argument(
        "--venue",
        choices=sorted(VENUE_WIDTHS_IN.keys()),
        help="Target publication venue preset (see references/venue-dimensions.md).",
    )
    parser.add_argument(
        "--column",
        choices=["single", "1.5", "double"],
        default=None,
        help="Column width mode (default: single, or read from --style).",
    )
    parser.add_argument("--width-in", type=float, default=None, help="Explicit target width in inches.")
    parser.add_argument("--style", type=str, default=None, help="Path to paper_style.yaml.")
    parser.add_argument("--min-dpi", type=int, default=300, help="Minimum acceptable DPI (default: 300).")
    parser.add_argument(
        "--max-whitespace-ratio",
        type=float,
        default=0.15,
        help="Warn if any single margin exceeds this fraction of page size (default: 0.15).",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON report.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as FAIL.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.column is None and args.style is None:
        args.column = "single"

    fig_path = Path(args.input_path)
    if not fig_path.is_file():
        print(f"Error: file not found: {fig_path}", file=sys.stderr)
        return 2

    try:
        target_in, target_desc = _resolve_target_width(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    suffix = fig_path.suffix.lower()
    if suffix == ".pdf":
        results = _audit_pdf(fig_path, args, target_in, target_desc)
    elif suffix in (".png", ".jpg", ".jpeg", ".tif", ".tiff"):
        results = _audit_raster(fig_path, args, target_in, target_desc)
    else:
        print(f"Error: unsupported file type '{suffix}'. Use PDF, PNG, JPEG, or TIFF.", file=sys.stderr)
        return 2

    overall = _overall_status(results)

    if args.json:
        payload: dict[str, Any] = {
            "file": str(fig_path),
            "target": target_desc,
            "target_width_in": target_in,
            "overall": overall,
            "checks": [asdict(r) for r in results],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(_format_table(fig_path, results, overall))

    if overall == "FAIL":
        return 1
    if overall == "WARN" and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
