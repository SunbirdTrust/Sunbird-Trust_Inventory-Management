import json
import shutil
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from inventory_app import EMPTY_RECORD


class AuditBannerTests(unittest.TestCase):
    def test_banner_uses_inventory_records_after_sync(self):
        location = {"location_name": "Test site", "address": "Test address"}
        data = {
            "locations": [location],
            "items": {
                "Beds": [
                    {**EMPTY_RECORD, **location, "month": month, "year": "2026"}
                    for month in ("November", "January")
                ],
            },
        }
        sheet_csv = (
            "Location Name,Address,POC Name,Contact\n"
            "First site,First address,,,0,0,0,0,0,0,0,0,0,0,\n"
            "Second site,Second address,,,0,0,0,0,0,0,0,0,0,0,\n"
        ).encode()

        with TemporaryDirectory() as directory:
            app_path = Path(directory) / "inventory_app.py"
            shutil.copyfile(Path(__file__).with_name(app_path.name), app_path)
            app_path.with_name("inventory_data.json").write_text(json.dumps(data), encoding="utf-8")
            app = AppTest.from_file(str(app_path), default_timeout=15).run()
            self.assert_banner(app, "2 records (1 location, Jan–Nov 2026)")

            with patch("urllib.request.urlopen", side_effect=lambda request: BytesIO(sheet_csv)):
                app.button(key="sync_gsheet_masthead").click().run()

            self.assert_banner(app, "14 records (2 locations, Jan 2026)")

    def assert_banner(self, app, expected):
        self.assertFalse(app.exception)
        banner = next(item.value for item in app.markdown if "Automated Audit Passed" in item.value)
        self.assertIn(expected, banner)
