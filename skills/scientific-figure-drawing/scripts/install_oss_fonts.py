#!/usr/bin/env python3
"""Optional cross-platform installer for open-source sans-serif scientific fonts.

Helps Linux (and macOS/Windows) users who lack proprietary Arial/Aptos/Myriad Pro
install metrically compatible, permissively licensed Google Fonts (Arimo, Inter,
Noto Sans, IBM Plex Sans) using only the Python standard library.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAW_BASE = "https://raw.githubusercontent.com/google/fonts/main"

# Curated catalog of permissively licensed, publication-ready sans-serif fonts.
FONT_CATALOG: dict[str, dict[str, object]] = {
    "arimo": {
        "license": "Apache-2.0",
        "description": "Metrically compatible with Arial (drop-in replacement for CVPR/IEEE/Nature).",
        "files": [
            ("Arimo[wght].ttf", f"{RAW_BASE}/apache/arimo/Arimo%5Bwght%5D.ttf"),
            ("Arimo-Italic[wght].ttf", f"{RAW_BASE}/apache/arimo/Arimo-Italic%5Bwght%5D.ttf"),
        ],
    },
    "inter": {
        "license": "OFL-1.1",
        "description": "Modern high-legibility geometric/neo-grotesque sans-serif for ML/CV papers.",
        "files": [
            ("Inter[opsz,wght].ttf", f"{RAW_BASE}/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf"),
            ("Inter-Italic[opsz,wght].ttf", f"{RAW_BASE}/ofl/inter/Inter-Italic%5Bopsz%2Cwght%5D.ttf"),
        ],
    },
    "noto-sans": {
        "license": "OFL-1.1",
        "description": "Neutral humanist sans-serif with broad Unicode scientific glyph coverage.",
        "files": [
            ("NotoSans[wdth,wght].ttf", f"{RAW_BASE}/ofl/notosans/NotoSans%5Bwdth%2Cwght%5D.ttf"),
            ("NotoSans-Italic[wdth,wght].ttf", f"{RAW_BASE}/ofl/notosans/NotoSans-Italic%5Bwdth%2Cwght%5D.ttf"),
        ],
    },
    "ibm-plex-sans": {
        "license": "OFL-1.1",
        "description": "Crisp technical sans-serif with static weights (great compatibility with older PDF tools).",
        "files": [
            ("IBMPlexSans-Regular.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-Regular.ttf"),
            ("IBMPlexSans-Medium.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-Medium.ttf"),
            ("IBMPlexSans-SemiBold.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-SemiBold.ttf"),
            ("IBMPlexSans-Bold.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-Bold.ttf"),
            ("IBMPlexSans-Italic.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-Italic.ttf"),
            ("IBMPlexSans-BoldItalic.ttf", f"{RAW_BASE}/ofl/ibmplexsans/IBMPlexSans-BoldItalic.ttf"),
        ],
    },
}

CHECK_FAMILIES = [
    "Arial",
    "Helvetica",
    "Aptos",
    "Myriad Pro",
    "Arimo",
    "Liberation Sans",
    "Inter",
    "Noto Sans",
    "IBM Plex Sans",
    "DejaVu Sans",
]

VALID_FONT_MAGIC = (
    b"\x00\x01\x00\x00",  # TrueType
    b"OTTO",              # OpenType CFF
    b"true",              # Apple TrueType
    b"typ1",              # PostScript Type 1 sfnt
)


def default_font_dir() -> Path:
    system = platform.system().lower()
    if system == "darwin":
        return Path.home() / "Library" / "Fonts" / "scientific-figure-fonts"
    if system == "windows":
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local_app) / "Microsoft" / "Windows" / "Fonts"
    return Path.home() / ".local" / "share" / "fonts" / "scientific-figure-fonts"


def check_installed_fonts() -> None:
    print("Checking recommended sans-serif fonts on this system:")
    fc_families: set[str] = set()
    if shutil.which("fc-list"):
        res = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, check=False)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                for part in line.split(","):
                    name = part.strip().lower()
                    if name:
                        fc_families.add(name)

    mpl_families: set[str] = set()
    try:
        import matplotlib.font_manager as fm

        mpl_families = {f.name.lower() for f in fm.fontManager.ttflist}
    except Exception:
        pass

    if not fc_families and not mpl_families:
        print("  Neither `fc-list` nor Matplotlib is available in this environment.")
        return

    for fam in CHECK_FAMILIES:
        low = fam.lower()
        in_fc = "yes" if low in fc_families else ("n/a" if not fc_families else "no")
        in_mpl = "yes" if low in mpl_families else ("n/a" if not mpl_families else "no")
        print(f"  {fam:<18} fontconfig={in_fc:<4} matplotlib={in_mpl}")


def download_font_file(url: str, dest_path: Path, dry_run: bool = False) -> bool:
    if dry_run:
        print(f"  [DRY-RUN] Would download {url} -> {dest_path}")
        return True

    req = urllib.request.Request(url, headers={"User-Agent": "scientific-figure-drawing/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"  [FAIL] Could not download {url}: {exc}", file=sys.stderr)
        return False

    if len(data) < 1024 or data[:4] not in VALID_FONT_MAGIC:
        print(f"  [FAIL] Downloaded content is not a valid TTF/OTF font: {url}", file=sys.stderr)
        return False

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(data)
    print(f"  [OK] Saved {dest_path} ({len(data) / 1024:.1f} KB)")
    return True


def refresh_font_cache(dest_dir: Path, clear_mpl_cache: bool, dry_run: bool) -> None:
    if platform.system().lower() == "linux" and shutil.which("fc-cache"):
        cmd = ["fc-cache", "-fv", str(dest_dir)]
        if dry_run:
            print(f"[DRY-RUN] Would run: {' '.join(cmd)}")
        else:
            subprocess.run(cmd, check=False)

    if clear_mpl_cache:
        cache_dir = Path.home() / ".cache" / "matplotlib"
        matches = list(cache_dir.glob("fontlist-*.json")) if cache_dir.exists() else []
        if not matches:
            print("No Matplotlib font cache files found.")
        for p in matches:
            if dry_run:
                print(f"[DRY-RUN] Would remove {p}")
            else:
                p.unlink(missing_ok=True)
                print(f"Removed Matplotlib font cache: {p}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check or install open-source sans-serif fonts for scientific figures."
    )
    parser.add_argument("--list", action="store_true", help="List available font families in the catalog.")
    parser.add_argument("--check", action="store_true", help="Check which recommended sans-serif fonts are installed.")
    parser.add_argument(
        "--fonts",
        nargs="+",
        choices=sorted(FONT_CATALOG.keys()),
        default=["arimo", "inter"],
        help="Font families to install (default: arimo inter).",
    )
    parser.add_argument("--dest", type=str, default=None, help="Override destination font directory.")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without downloading or modifying files.")
    parser.add_argument(
        "--clear-mpl-cache",
        action="store_true",
        help="Remove ~/.cache/matplotlib/fontlist-*.json so Matplotlib rediscovers new fonts.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list:
        print("Available open-source font families:")
        for key, info in FONT_CATALOG.items():
            print(f"  {key:<15} ({info['license']}) - {info['description']}")
        return 0

    if args.check:
        check_installed_fonts()
        return 0

    dest_dir = Path(args.dest).expanduser() if args.dest else default_font_dir()
    print(f"Target font directory: {dest_dir}")

    ok = True
    for key in args.fonts:
        info = FONT_CATALOG[key]
        print(f"\nInstalling {key} ({info['license']}):")
        for filename, url in info["files"]:  # type: ignore[index]
            if not download_font_file(url, dest_dir / filename, dry_run=args.dry_run):
                ok = False

    print()
    refresh_font_cache(dest_dir, clear_mpl_cache=args.clear_mpl_cache, dry_run=args.dry_run)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
