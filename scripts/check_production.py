#!/usr/bin/env python3
"""Check the static publish directory and its complete local asset inventory."""
from pathlib import Path
import re
import subprocess
import sys
import update_downloads as downloads


def check(root):
    entries = {
        "index.html", "404.html", "assets", "closing.css", "workflow.css", "styles.css",
        "downloads.js", "_headers", "robots.txt", "sitemap.xml", "zh",
    }
    downloads.require({p.name for p in root.iterdir()} == entries, "Unexpected or missing production entry")
    downloads.require(not root.is_symlink() and not any(p.is_symlink() for p in root.rglob("*")),
                      "Production must contain regular files only")
    downloads.require({p.name for p in (root / "zh").iterdir()} == {"index.html"}, "Unexpected Chinese page files")
    downloads.verify_pages(root / "index.html")
    refs = set()
    for name in (entries - {"assets", "zh"}) | {"zh/index.html"}:
        refs.update(re.findall(r"\bassets/([A-Za-z0-9][A-Za-z0-9._-]*)", (root / name).read_text()))
    files = list((root / "assets").iterdir())
    for asset in files:
        downloads.require(asset.is_file() and asset.stat().st_size > 0 and
                          asset.suffix in {".webp", ".jpg", ".png", ".mp4", ".vtt"}, f"Unexpected asset: {asset.name}")
    inventory = {p.name for p in files}
    downloads.require(refs == inventory, f"Missing assets: {refs-inventory}; unused: {inventory-refs}")
    if (root.parent / ".git").exists():
        internal = subprocess.check_output([
            "git", "-C", str(root.parent), "ls-files", "-z", "--", "review", "tmp",
            "FlyADE-V*-Design-Package*", "FlyADE-V*-review.zip", ":(glob)**/CODEX-PROMPT.md",
        ]).decode().strip("\0")
        downloads.require(not internal, f"Internal files in Git index: {internal.split(chr(0))}")
    print(f"Verified {len(entries)-1} runtime/config files and {len(files)} referenced assets")


if __name__ == "__main__":
    try:
        check(Path(__file__).resolve().parents[1] / "v5.1")
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Production check failed: {error}")
