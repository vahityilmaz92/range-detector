import tomllib
import unittest
from pathlib import Path

from range_detector.panel_style import THEMES, panel_css, theme_tokens

ROOT = Path(__file__).resolve().parent.parent


class ThemeTokenTests(unittest.TestCase):
    def test_dark_and_light_define_same_keys(self):
        self.assertEqual(set(THEMES["dark"]), set(THEMES["light"]))

    def test_unknown_theme_falls_back_to_dark(self):
        self.assertEqual(theme_tokens(None), THEMES["dark"])
        self.assertEqual(theme_tokens("sepia"), THEMES["dark"])
        self.assertEqual(theme_tokens("light"), THEMES["light"])

    def test_config_toml_matches_dark_tokens(self):
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        theme = config["theme"]
        self.assertEqual(theme["base"], "dark")
        self.assertEqual(theme["backgroundColor"], THEMES["dark"]["bg"])
        self.assertEqual(theme["secondaryBackgroundColor"], THEMES["dark"]["surface"])
        self.assertEqual(theme["textColor"], THEMES["dark"]["text"])
        self.assertEqual(theme["borderColor"], THEMES["dark"]["border"])
        self.assertEqual(theme["primaryColor"], THEMES["dark"]["accent"])


class PanelCssTests(unittest.TestCase):
    def test_css_sets_tokens_from_theme(self):
        css = panel_css("dark")
        self.assertTrue(css.startswith("<style>") and css.rstrip().endswith("</style>"))
        self.assertIn("--rd-bg:#0B1220", css)
        self.assertIn("--rd-accent:#38BDF8", css)
        self.assertIn("--rd-bg:#F5F7FB", panel_css("light"))

    def test_preview_is_hidden_until_hover(self):
        compact = panel_css("dark").replace(" ", "")
        self.assertIn(".rd-preview{display:none}", compact)
        self.assertIn(".rd-coin-link:hover.rd-preview", compact)
        self.assertIn("position:fixed", compact)

    def test_css_stays_under_rd_prefix(self):
        css = panel_css("dark")
        self.assertNotIn(".stApp", css)
        self.assertIn(".rd-range-table", css)
