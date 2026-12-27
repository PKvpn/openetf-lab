# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Cover candidate acceptance with synthetic regression tests.
"""Run separately with the browser test extra and installed Chromium."""
import csv
import json
import os
from pathlib import Path
import tempfile
import unittest

from playwright.sync_api import sync_playwright

from openetf_lab.cli import write_report
from openetf_lab.provenance import canonical
from openetf_lab.samples import DEMO_CUTOFF, DEMO_DAY, synthetic


class DashboardTest(unittest.TestCase):
    def test_offline_dashboard(self):
        # 2026-12-27 | Codex (GPT-6) | Allow local Chromium for offline verification.
        """Compare exact export values and exercise view history at two widths."""
        with tempfile.TemporaryDirectory() as directory, sync_playwright() as playwright:
            path = write_report(canonical(synthetic()), directory, DEMO_DAY, DEMO_CUTOFF)
            result = json.loads(path.with_name("report.json").read_bytes())
            browser = playwright.chromium.launch(executable_path=os.environ.get("OPENETF_CHROMIUM"))
            try:
                for width in (1240, 390):
                    context = browser.new_context(viewport={"width": width, "height": 900},
                                                  offline=True, accept_downloads=True)
                    try:
                        page = context.new_page()
                        page.goto(path.as_uri())
                        self.assertEqual(page.locator("#rows tr").count(), 5)
                        self.assertEqual(page.locator("#rows tr").first.locator("td").nth(3)
                                         .get_attribute("data-cny"), result["pools"][0]["aum"])
                        self.assertEqual(page.locator("#rows tr").first.locator("td").nth(4)
                                         .get_attribute("data-cny"), result["pools"][0]["flow"])
                        page.select_option("#group", index=2)
                        self.assertEqual(page.locator("#rows tr").count(), 2)
                        page.select_option("#sort", "flow")
                        page.fill("#query", "Fictional A2")
                        page.locator("#query").press("Tab")
                        self.assertEqual(page.locator("#rows tr").count(), 1)
                        self.assertIn("2.2 CNY", page.locator("#status").inner_text())
                        page.reload()
                        self.assertEqual(page.locator("#rows tr").count(), 1)
                        page.go_back()
                        self.assertEqual(page.locator("#rows tr").count(), 2)
                        page.go_forward()
                        self.assertEqual(page.locator("#rows tr").count(), 1)
                        page.click("#copy")
                        with page.expect_download() as download:
                            page.click("#csv")
                        with Path(download.value.path()).open(newline="", encoding="utf-8") as stream:
                            rows = list(csv.DictReader(stream))
                        self.assertEqual(len(rows), 1)
                        for field, value in rows[0].items():
                            self.assertEqual(value, result["pools"][0][field] or "")
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.screenshot(path=f"reports/browser-{width}.png", full_page=True)
                    finally:
                        context.close()
            finally:
                browser.close()
