#!/usr/bin/env python3
"""Export the validated static site for a GitHub Pages repository or custom domain."""
import argparse
from pathlib import Path
import re
import shutil
import tempfile

from check_production import check

SITE = Path(__file__).resolve().parents[1] / "v5.1"


def export(destination, base_path):
    if not re.fullmatch(r"(?:/[A-Za-z0-9._-]+)?/?", base_path) or base_path.strip("/") in {".", ".."}:
        raise ValueError("Expected a Pages base path such as /FlyADE-Site or /")
    prefix = base_path.rstrip("/")
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(SITE):
        raise ValueError("Choose a new output directory outside v5.1")
    check(SITE)
    # Only the error document is served at an arbitrary URL depth. Give its
    # local links the host's mount point. The homepage already uses relative URLs.
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        bundle = Path(staging) / "site"
        shutil.copytree(SITE, bundle, ignore=shutil.ignore_patterns("_headers"))
        error_page = bundle / "404.html"
        html = error_page.read_text().replace('href="/', f'href="{prefix}/')
        error_page.write_text(html)
        bundle.rename(destination)
    print(f"GitHub Pages artifact ready for {prefix}/ in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory within an existing parent")
    parser.add_argument("--base-path", required=True, help="site URL path from GitHub Pages")
    args = parser.parse_args()
    try:
        export(args.destination, args.base_path)
    except (OSError, ValueError) as error:
        parser.exit(1, f"GitHub Pages export failed: {error}\n")
