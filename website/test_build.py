import base64
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from build import build


class SiteBuildTest(unittest.TestCase):
    def test_both_routes_have_metadata_and_cache_safe_assets(self) -> None:
        base = "https://example.test/project"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            build(output, base)
            for route, expected_type in (("", "SoftwareApplication"), ("guide/", "BreadcrumbList")):
                html = (output / route / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'rel="canonical" href="{base}/{route}"', html)
                match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html)
                assert match is not None
                schema = match.group(1)
                markup = json.loads(schema)
                self.assertEqual(markup["@type"], expected_type)
                if expected_type == "SoftwareApplication":
                    self.assertEqual(markup["author"]["url"], "https://ahmershah.dev")
                self.assertIn('href="https://ahmershah.dev"', html)
                self.assertIn('href="mailto:support@ahmershah.dev"', html)
                self.assertIn("© 2026 Syed Ahmer Shah", html)
                digest = base64.b64encode(hashlib.sha256(schema.encode()).digest()).decode()
                self.assertIn(f"sha256-{digest}", html)
                assets = re.findall(r"/project/assets/([\w.-]+)", html)
                self.assertGreater(len(assets), 1)
                for file in assets:
                    content = (output / "assets" / file).read_bytes()
                    self.assertIn(hashlib.sha256(content).hexdigest()[:16], file)
            names = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            root = ElementTree.parse(output / "sitemap.xml").getroot()
            self.assertEqual(
                [item.text for item in root.findall("s:url/s:loc", names)],
                [f"{base}/", f"{base}/guide/"],
            )
            self.assertIn(f"Sitemap: {base}/sitemap.xml", (output / "robots.txt").read_text())
            self.assertIn("llms-full.txt", (output / "llms.txt").read_text())
            self.assertIn("CronWitness", (output / "llms-full.txt").read_text(encoding="utf-8"))

    def test_loopback_build_blocks_indexing(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            build(output, "http://127.0.0.1:4470")
            self.assertIn("Disallow: /", (output / "robots.txt").read_text())
            self.assertIn('name="robots" content="noindex"', (output / "index.html").read_text())

    def test_custom_domain_uses_root_relative_assets_and_routes(self) -> None:
        base = "https://cronwitness.ahmershah.dev"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            build(output, base)
            home = (output / "index.html").read_text(encoding="utf-8")
            guide = (output / "guide" / "index.html").read_text(encoding="utf-8")
            self.assertIn(f'rel="canonical" href="{base}/"', home)
            self.assertIn(f'rel="canonical" href="{base}/guide/"', guide)
            self.assertIn('href="/guide/"', home)
            self.assertIn('href="/assets/', guide)
            self.assertIn(f"Sitemap: {base}/sitemap.xml", (output / "robots.txt").read_text())
