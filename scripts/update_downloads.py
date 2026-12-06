#!/usr/bin/env python3
"""Refresh the embedded release manifest and its HTML/JSON-LD projections together."""
import argparse
from contextlib import ExitStack
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

REPO = "xpf0000/FlyADE"
BASE = f"https://github.com/{REPO}"
INDEX = Path(__file__).resolve().parents[1] / "v5.1/index.html"
VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
MANIFEST = r'(<script type="application/json" id="download-manifest">)(.*?)(</script>)'
SCHEMA = r'(<script type="application/ld\+json">)(.*?)(</script>)'
OPTIONS = r'(<!-- release-options:start -->\n)(.*?)(\n      <!-- release-options:end -->)'

# The desktop build matrix produces these ten installer slots. Patterns classify names
# returned by the API. Links and checksums always come from the uploaded assets.
SLOTS = [
    ("macOS", "arm64", "dmg", "FlyADE-{v}-mac-arm64.dmg", "Apple silicon · DMG"),
    ("macOS", "arm64", "zip", "FlyADE-{v}-mac-arm64.zip", "Apple silicon · ZIP"),
    ("macOS", "x64", "dmg", "FlyADE-{v}-mac-x64.dmg", "Intel · DMG"),
    ("macOS", "x64", "zip", "FlyADE-{v}-mac-x64.zip", "Intel · ZIP"),
    ("Windows", "x64", "portable", "FlyADE-Portable-{v}-win-x64.exe", "x64 · Portable"),
    ("Windows", "x64", "installer", "FlyADE-Setup-{v}.exe", "x64 · Installer"),
    ("Linux", "arm64", "rpm", "FlyADE-{v}-linux-aarch64.rpm", "ARM64 · RPM"),
    ("Linux", "x64", "deb", "FlyADE-{v}-linux-amd64.deb", "x64 · DEB"),
    ("Linux", "arm64", "deb", "FlyADE-{v}-linux-arm64.deb", "ARM64 · DEB"),
    ("Linux", "x64", "rpm", "FlyADE-{v}-linux-x86_64.rpm", "x64 · RPM"),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate JSON key: {key}")
        obj[key] = value
    return obj


def parse(data):
    return json.loads(data, object_pairs_hook=unique_object)


def section(pattern, page):
    matches = list(re.finditer(pattern, page, re.DOTALL))
    require(len(matches) == 1, f"Expected one managed section: {pattern[:46]}")
    return matches[0]


def replace_body(page, pattern, body):
    match = section(pattern, page)
    return page[:match.start(2)] + body + page[match.end(2):]


def classify(version, name):
    for position, (platform, arch, kind, pattern, _) in enumerate(SLOTS):
        if name == pattern.format(v=version):
            return position, platform, arch, kind
    raise ValueError(f"Unrecognized release asset: {name!r}")


def validate(manifest):
    require(isinstance(manifest, dict) and set(manifest) == {
        "schemaVersion", "version", "publishedAt", "releaseUrl", "assets"
    }, "Invalid download manifest fields")
    require(type(manifest["schemaVersion"]) is int and manifest["schemaVersion"] == 1,
            "Unsupported download manifest schema")
    version = manifest["version"]
    require(re.fullmatch(VERSION, version), "Expected a stable semantic version")
    tag = f"v{version}"
    require(manifest["releaseUrl"] == f"{BASE}/releases/tag/{tag}", "Invalid release URL")
    timestamp = manifest["publishedAt"]
    require(re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", timestamp),
            "Invalid publication time")
    datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    assets = manifest["assets"]
    require(isinstance(assets, list), "Expected an asset array")
    positions = set()
    ids = set()
    for asset in assets:
        require(isinstance(asset, dict) and set(asset) == {
            "platform", "arch", "type", "id", "name", "size", "url", "digest"
        }, "Invalid asset fields")
        name = asset["name"]
        position, platform, arch, kind = classify(version, name)
        require((asset["platform"], asset["arch"], asset["type"]) == (platform, arch, kind),
                f"Installer metadata mismatch: {name}")
        require(position not in positions and asset["id"] not in ids, f"Duplicate asset: {name}")
        positions.add(position)
        ids.add(asset["id"])
        for key in ("size", "id"):
            require(type(asset[key]) is int and asset[key] > 0, f"Invalid {key}: {name}")
        require(asset["url"] == f"{BASE}/releases/download/{tag}/{name}", f"Invalid URL: {name}")
        digest = asset["digest"]
        require(digest is None or re.fullmatch(r"sha256:[a-f0-9]{64}", digest),
                f"Invalid GitHub asset digest: {name}")
    require(len(positions) == len(SLOTS), "Incomplete platform/architecture/format matrix")


def from_release(release):
    require(release["draft"] is False and release["prerelease"] is False,
            "Draft or prerelease cannot be published")
    tag = release["tag_name"]
    require(re.fullmatch("v" + VERSION, tag), "Invalid stable release tag")
    manifest = {"schemaVersion": 1, "version": tag[1:], "publishedAt": release["published_at"],
                "releaseUrl": release["html_url"], "assets": []}
    ranked = []
    for item in release["assets"]:
        require(item["state"] == "uploaded", f"Asset is not uploaded: {item['name']}")
        rank, platform, arch, kind = classify(tag[1:], item["name"])
        asset = {"platform": platform, "arch": arch, "type": kind, "id": item["id"],
                 "name": item["name"], "size": item["size"], "url": item["browser_download_url"],
                 "digest": item.get("digest")}
        ranked.append((rank, asset))
    manifest["assets"] = [a for _, a in sorted(ranked, key=lambda entry: entry[0])]
    validate(manifest)
    return manifest


def render(page, manifest):
    validate(manifest)
    version = manifest["version"]
    release_url = manifest["releaseUrl"]
    chinese = '<html lang="zh-Hans">' in page
    if not chinese:
        page = replace_body(page, MANIFEST, json.dumps(manifest, indent=2))
    schema = parse(section(SCHEMA, page)[2])
    require(schema["@type"] == "SoftwareApplication", "Expected SoftwareApplication JSON-LD")
    schema.update(softwareVersion=version, downloadUrl=release_url,
                  license=f"{BASE}/blob/v{version}/LICENSE")
    page = replace_body(page, SCHEMA, json.dumps(schema, indent=2, ensure_ascii=False))
    groups = []
    for platform in ("macOS", "Windows", "Linux"):
        links = []
        for asset in manifest["assets"]:
            if asset["platform"] == platform:
                rank, *_ = classify(version, asset["name"])
                label = SLOTS[rank][4]
                if chinese:
                    label = label.replace("Apple silicon", "Apple 芯片").replace("Portable", "便携版").replace("Installer", "安装版")
                links.append(f'            <li><a href="{asset["url"]}">{label}</a></li>')
        groups.append(f'        <div><h3 id="build-{platform.lower()}" tabindex="-1">{platform}</h3>\n'
                      '          <ul>\n' + '\n'.join(links) + '\n          </ul>\n        </div>')
    options = (f'      <p><a href="{release_url}">FlyADE v{version} ↗</a></p>\n'
               '      <div class="build-options">\n' + '\n'.join(groups) + '\n      </div>')
    page = replace_body(page, OPTIONS, options)
    for platform in ("macos", "windows", "linux"):
        pattern = f'(<a data-build="{platform}" href=")([^"]+)(")'
        page = replace_body(page, pattern, release_url)
    return page


def embedded(page):
    manifest = parse(section(MANIFEST, page)[2])
    validate(manifest)
    require(render(page, manifest) == page, "Manifest, HTML links or SoftwareApplication out of sync")
    return manifest


def fetch_latest():
    # gh uses the existing local login or Actions' short-lived GH_TOKEN.
    result = subprocess.run(["gh", "api", "--hostname", "github.com",
                             f"repos/{REPO}/releases/latest"], capture_output=True,
                            text=True, timeout=60)
    require(result.returncode == 0, f"GitHub release request failed: {result.stderr.strip()}")
    return parse(result.stdout)


def verify_pages(index):
    manifest = embedded(index.read_text())
    translation = (index.parent / "zh/index.html").read_text()
    require(render(translation, manifest) == translation, "Chinese downloads or JSON-LD out of sync")
    return manifest


def stage(path, data, cleanup):
    fd, filename = tempfile.mkstemp(dir=path.parent)
    staged = Path(filename)
    cleanup.callback(staged.unlink, missing_ok=True)
    with os.fdopen(fd, "wb") as stream:
        os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode))
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return staged


def update(index=INDEX, fetch=fetch_latest):
    # Validate both projections before writing. Workflows publish both pages in one commit.
    paths = [index, index.parent / "zh/index.html"]
    with ExitStack() as cleanup:
        directory = os.open(index.parent, os.O_RDONLY)
        cleanup.callback(os.close, directory)
        fcntl.flock(directory, fcntl.LOCK_EX)
        original = {path: path.read_bytes() for path in paths}
        manifest = from_release(fetch())
        prepared = {}
        backups = {}
        for path in paths:
            page = render(original[path].decode(), manifest)
            data = page.encode()
            if path == index:
                embedded(page)
            if data != original[path]:
                prepared[path] = stage(path, data, cleanup)
                backups[path] = stage(path, original[path], cleanup)
        require(all(path.read_bytes() == original[path] for path in paths), "Page changed during update; retry")
        installed = []
        try:
            for path, staged in prepared.items():
                os.replace(staged, path)
                installed.append(path)
        except OSError:
            for path in installed:
                os.replace(backups[path], path)
            raise
        return manifest, bool(prepared)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the checked-in page offline")
    mode.add_argument("--print-manifest", action="store_true", help="export the validated JSON")
    args = parser.parse_args()
    if args.check or args.print_manifest:
        manifest = verify_pages(INDEX)
        if args.print_manifest:
            print(json.dumps(manifest, indent=2))
            return
        status = "verified"
    else:
        manifest, changed = update()
        status = "updated" if changed else "unchanged"
    print(f'{status}: FlyADE v{manifest["version"]}, {len(manifest["assets"])} installers')


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"download update failed: {error}")
