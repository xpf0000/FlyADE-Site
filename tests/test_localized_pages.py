import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urljoin
import xml.etree.ElementTree as ET


SITE = Path(__file__).resolve().parents[1] / "v5.1"
ORIGIN = "https://flyade.app/"
ALTERNATES = {"en": ORIGIN, "zh-Hans": ORIGIN + "zh/", "x-default": ORIGIN}


class Head(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.metadata = {}
        self.alternates = {}
        self.switches = {}
        self.title = ""
        self.schema = ""
        self.capture = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs["lang"]
        elif tag == "link" and attrs.get("rel") == "alternate":
            self.alternates[attrs["hreflang"]] = attrs["href"]
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs["href"]
        elif tag == "a" and "hreflang" in attrs:
            self.switches[attrs["hreflang"]] = attrs["href"]
        elif tag == "meta":
            self.metadata[attrs.get("name") or attrs.get("property")] = attrs.get("content")
        elif tag == "title":
            self.capture = "title"
        elif tag == "script" and attrs.get("type") == "application/ld+json":
            self.capture = "schema"

    def handle_endtag(self, tag):
        if tag in ("script", "title"):
            self.capture = None

    def handle_data(self, value):
        if self.capture:
            setattr(self, self.capture, getattr(self, self.capture) + value)


class LocalizedPages(unittest.TestCase):
    def test_language_and_social_metadata(self):
        titles, descriptions = set(), set()
        for name, lang, other, locale in [
            ("index.html", "en", "zh-Hans", "en_US"),
            ("zh/index.html", "zh-Hans", "en", "zh_CN"),
        ]:
            with self.subTest(lang=lang):
                head = Head((SITE / name).read_text())
                self.assertEqual(head.lang, lang)
                self.assertEqual(head.canonical, ALTERNATES[lang])
                self.assertEqual(head.alternates, ALTERNATES)
                self.assertEqual(urljoin(head.canonical, head.switches[other]), ALTERNATES[other])
                self.assertEqual(head.metadata["og:url"], head.canonical)
                self.assertEqual(head.metadata["og:locale"], locale)
                desc = head.metadata["description"]
                for network in ("og", "twitter"):
                    self.assertEqual(head.metadata[network + ":title"], head.title)
                    self.assertEqual(head.metadata[network + ":description"], desc)
                    self.assertTrue(head.metadata[network + ":image"].startswith(ORIGIN))
                    self.assertTrue((SITE / head.metadata[network + ":image"].removeprefix(ORIGIN)).is_file())
                app = json.loads(head.schema)
                self.assertEqual(app["@id"], ORIGIN + "#app")
                self.assertEqual(app["mainEntityOfPage"]["@id"], head.canonical)
                self.assertEqual(app["mainEntityOfPage"]["inLanguage"], lang)
                titles.add(head.title)
                descriptions.add(desc)
        self.assertEqual(len(titles), 2)
        self.assertEqual(len(descriptions), 2)

    def test_sitemap_declares_both_languages(self):
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
        entries = ET.parse(SITE / "sitemap.xml").findall("s:url", ns)
        self.assertCountEqual([u.findtext("s:loc", namespaces=ns) for u in entries], [ORIGIN, ORIGIN + "zh/"])
        for item in entries:
            self.assertEqual({a.attrib["hreflang"]: a.attrib["href"] for a in item.findall("x:link", ns)}, ALTERNATES)
        self.assertIn("Sitemap: " + ORIGIN + "sitemap.xml", (SITE / "robots.txt").read_text())
