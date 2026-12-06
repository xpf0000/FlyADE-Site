import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_downloads as dl


def release(version="12.34.56"):
    # Transpose the real packaging matrix into a new version without network access.
    original = dl.embedded(dl.INDEX.read_text())
    old = original["version"]
    return {
        "tag_name": f"v{version}", "draft": False, "prerelease": False,
        "html_url": original["releaseUrl"].replace(old, version), "published_at": original["publishedAt"],
        "assets": [{"id": a["id"], "name": a["name"].replace(old, version), "size": a["size"],
                    "browser_download_url": a["url"].replace(old, version),
                    "state": "uploaded", "digest": a["digest"]} for a in original["assets"]],
    }


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.index = Path(self.temp.name) / "index.html"
        self.original = dl.INDEX.read_bytes()
        self.index.write_bytes(self.original)
        self.zh = self.index.parent / "zh/index.html"
        self.zh.parent.mkdir()
        self.zh_original = (dl.INDEX.parent / "zh/index.html").read_bytes()
        self.zh.write_bytes(self.zh_original)

    def rejects(self, candidate):
        with self.assertRaises((ValueError, KeyError, TypeError)):
            dl.update(self.index, lambda: candidate)
        self.assertEqual(self.index.read_bytes(), self.original)

    def test_stable_update_is_synchronous_and_idempotent(self):
        data = release()
        data["assets"].reverse()
        manifest, changed = dl.update(self.index, lambda: data)
        self.assertTrue(changed)
        page = self.index.read_text()
        self.assertEqual(dl.embedded(page), manifest)
        self.assertEqual(manifest["version"], "12.34.56")
        self.assertEqual(dl.verify_pages(self.index), manifest)
        self.assertIn("x64 · 便携版", self.zh.read_text())
        schema = dl.parse(dl.section(dl.SCHEMA, page)[2])
        self.assertEqual((schema["softwareVersion"], schema["downloadUrl"]), ("12.34.56", data["html_url"]))
        self.assertIn("/v12.34.56/LICENSE", schema["license"])
        self.assertIn("FlyADE v12.34.56 ↗", page)
        self.assertEqual(page.count(f'href="{data["html_url"]}"'), 4)
        for asset in data["assets"]:
            self.assertIn(f'href="{asset["browser_download_url"]}"', page)
        inode = self.index.stat().st_ino
        self.assertFalse(dl.update(self.index, lambda: data)[1])
        self.assertEqual(self.index.stat().st_ino, inode)

    def test_draft_and_prerelease(self):
        for flag in ("draft", "prerelease"):
            with self.subTest(flag=flag):
                data = release()
                data[flag] = True
                self.rejects(data)
        data = release()
        data["tag_name"] += "-rc.1"
        self.rejects(data)

    def test_partial_and_unknown(self):
        data = release()
        data["assets"].pop()
        self.rejects(data)
        data = release()
        data["assets"][0]["name"] = "other.tar.gz"
        self.rejects(data)

    def test_duplicate_assets(self):
        data = release()
        data["assets"].append(data["assets"][0].copy())
        self.rejects(data)
        data = release()
        data["assets"][0]["id"] = data["assets"][1]["id"]
        self.rejects(data)

    def test_invalid_asset_fields(self):
        for field, value in [("state", "starter"), ("size", 0), ("size", True), ("digest", "unknown"),
                             ("browser_download_url", "https://example.com/flyade.dmg")]:
            with self.subTest(field=field):
                data = release()
                data["assets"][0][field] = value
                self.rejects(data)

    def test_optional_official_digest(self):
        data = release()
        del data["assets"][0]["digest"]
        self.assertIsNone(dl.from_release(data)["assets"][0]["digest"])

    def test_api_failure_and_malformed_response(self):
        for status, body in [(1, ""), (0, "{bad"), (0, '{"a":1,"a":2}')]:
            with self.subTest(status=status, body=body):
                result = subprocess.CompletedProcess([], status, body, "test failure")
                with patch.object(dl.subprocess, "run", return_value=result), self.assertRaises(ValueError):
                    dl.update(self.index)
                self.assertEqual(self.index.read_bytes(), self.original)

    def test_invalid_manifest_and_projection_drift(self):
        page = self.original.decode()
        for broken in (dl.replace_body(page, dl.MANIFEST, "[]"), dl.replace_body(page, dl.MANIFEST, "{"),
                       page.replace('"schemaVersion": 1', '"schemaVersion": 9'),
                       page.replace('"softwareVersion": "', '"softwareVersion": "x'),
                       page.replace("Intel · ZIP", "Intel · unknown")):
            with self.assertRaises((ValueError, TypeError)):
                dl.embedded(broken)

    def test_failed_atomic_replace_preserves_page(self):
        with patch.object(dl.os, "replace", side_effect=OSError("rename failed")), self.assertRaises(OSError):
            dl.update(self.index, release)
        self.assertEqual(set(self.index.parent.iterdir()), {self.index, self.zh.parent})
        self.assertEqual(self.zh.read_bytes(), self.zh_original)
        self.assertEqual(self.index.read_bytes(), self.original)

    def test_second_page_write_failure_restores_both(self):
        replace = dl.os.replace

        def fail_on_translation(source, target):
            if target == self.zh:
                raise OSError("translation write failed")
            replace(source, target)

        with patch.object(dl.os, "replace", side_effect=fail_on_translation), self.assertRaises(OSError):
            dl.update(self.index, release)
        self.assertEqual(self.index.read_bytes(), self.original)
        self.assertEqual(self.zh.read_bytes(), self.zh_original)


if __name__ == "__main__":
    unittest.main()
