import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from range_detector.settings import DB_PATH

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(DB_PATH.exists(), "Canlı veritabanı yok (data/ git dışı)")
class AppSmokeTests(unittest.TestCase):
    def test_list_view_runs_without_exception(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertEqual(list(app.exception), [])

    def test_coin_view_runs_without_exception(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        app.query_params["symbol"] = "AAVE-USDT-SWAP"
        app.query_params["view"] = "coin"
        app.run()
        self.assertEqual(list(app.exception), [])
