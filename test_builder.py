import json
import unittest
from pathlib import Path

from build_theme import build

ROOT = Path(__file__).parent
RECIPE = json.loads((ROOT / "recipe.json").read_text(encoding="utf-8"))


class ThemeTests(unittest.TestCase):
    def test_ad_and_aside_options(self):
        recipe = json.loads((ROOT/"responsive.json").read_text())
        for enabled in (True, False):
            recipe["frames"]["article"]["fit_aside"] = enabled
            grid = recipe["regions"]["article"]["after-main"][1]
            grid["fill_ad"] = enabled
            article = build(recipe)["layouts"]["article"]["content"][0]
            self.assertEqual(article["props"]["aside-fit"], str(int(enabled)))
            self.assertEqual(article["props"]["aside-comments"], "1")
            self.assertEqual(article["zones"]["after-main"][1]["props"]["grid-fill-ad"], str(int(enabled)))
        grid["fill_ad"] = "false"
        with self.assertRaises(ValueError):
            build(recipe)

    def test_responsive(self):
        recipe = json.loads((ROOT/"responsive.json").read_text())
        doc = build(recipe)["layouts"]
        home = doc["home"]["content"][0]["zones"]
        self.assertEqual(home["header"][0]["props"]["share-mode"], "independent")
        self.assertEqual(home["header"][0]["zones"]["after"][0]["props"]["studio-mobile-gap"], "8")
        self.assertEqual(home["body"][0]["props"]["grid-mode"], "balanced")
        self.assertEqual(home["after-main"][0]["type"], "AdSlot")
        article = doc["article"]["content"][0]
        self.assertEqual(article["props"]["suggestions-editable"], "1")
        self.assertEqual(article["zones"]["after-main"][1]["props"]["suggest"], "1")
        article_only = build(dict(recipe, regions={**recipe["regions"], "article":{"body":[{"type":"article"}]}}))
        self.assertNotIn("after-main",article_only["layouts"]["article"]["content"][0]["zones"])
        page = doc["page"]["content"][0]
        self.assertEqual([b["props"]["page-match"] for b in page["zones"]["body"]], ["about","contact","other"])
        self.assertEqual(page["props"]["page-links-editable"], "1")
        for bad in [{"type":"stories","columns":[3,2,0]}, {"type":"group","match":"contact"},
                    {"type":"text","element":{"text":"OK"},"mobile":{"display":"url(x)"}},
                    {"type":"group","share-id":"private"}, {"type":"ad","slot":"script"}]:
            with self.assertRaises(ValueError):
                build(dict(RECIPE,regions={"home":{"body":[bad]}}))

    def test_interactions(self):
        doc = build(json.loads((ROOT/"responsive.json").read_text()))
        frame=doc["layouts"]["section"]["content"][0]
        self.assertEqual(frame["props"]["studio-frame-cap"],"desktop")
        self.assertEqual(frame["props"]["rail-width"],"25")
        config=json.loads(frame["zones"]["aside-end"][0]["props"]["interactions"])
        self.assertEqual(config["desktop"]["trigger"],"hover")
        self.assertEqual(config["mobile"]["action"],"dialog")
        for spec in [{"action":"script"},{"action":"dialog"},{"action":"rise","duration":4000},
                     {"action":"expand","trigger":"scroll","text":"Bad"},{"action":"carousel"}]:
            with self.assertRaises(ValueError):
                build(dict(RECIPE, regions={"home":{"body":[{"type":"text","element":{"text":"Test"},"interactions":{"mobile":spec}}]}}))

    def test_example(self):
        doc = build(RECIPE)
        self.assertEqual(doc, json.loads((ROOT / "harbor-dispatch.v6.json").read_text(encoding="utf-8")))
        self.assertEqual(doc["version"], 1)
        self.assertEqual(set(doc["layouts"]), {"home", "article", "section", "page", "tag", "missing", "sitemap", "toc"})

    def test_offsets_and_headers(self):
        for header in ("cnn", "nbc-news", "reuters-v2"):
            doc = build(dict(RECIPE, header=header))
            for key, layout in doc["layouts"].items():
                self.assertEqual(key, layout["kind"])
                zones = layout["content"][0]["zones"]
                self.assertEqual(header, zones["header"][0]["props"]["variant"])
                if key in ("home", "section"):
                    start = 0
                    for item in zones["body"]:
                        self.assertEqual(item["props"]["start"], str(start))
                        start += int(item["props"]["count"])

    def test_invalid_rows(self):
        for rows in ([], [["unknown"]], [["grid", "", 0]], [["list", "", True]], [["wire-rows"]] * 6):
            with self.assertRaises(ValueError):
                build(dict(RECIPE, home=rows))

    def test_editable_masthead(self):
        settings = {"show-top-bar": "1", "date-position": "right", "studio-mobile-part-drawer-background-color": "#114455"}
        for layout in build(dict(RECIPE, masthead=settings))["layouts"].values():
            header = layout["content"][0]["zones"]["header"][0]
            self.assertTrue(settings.items() <= header["props"].items())
        with self.assertRaises(ValueError):
            build(dict(RECIPE, masthead={"share-id": "private"}))

    def test_article_and_footer(self):
        book = build(dict(RECIPE, article_elements=[{"tag":"h2","source":"title"}], footer_only=True))
        zones = book["layouts"]["article"]["content"][0]["zones"]
        self.assertEqual(zones["body"][0]["props"]["bind"], "article-title")
        self.assertEqual(zones["body"][1]["props"]["article-mobile-padding-inline"], "12")
        self.assertEqual(zones["body"][1]["props"]["article-fields"], "content,share")
        self.assertEqual(zones["footer"][0]["zones"]["after"][1]["props"]["bind"], "public-email")
        for invalid in [dict(footer=[{"source":"secret"}]),dict(article_fields=["content","content"]),
                        dict(footer=[{"tag":"a","text":"Bad","href":"javascript:alert(1)"}]),
                        dict(article_spacing={"mobile-padding-inline":-1})]:
            with self.assertRaises(ValueError):
                build(dict(RECIPE, **invalid))
