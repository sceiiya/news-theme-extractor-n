import json
import unittest
from pathlib import Path

from build_theme import build, descendants

ROOT = Path(__file__).parent
RECIPE = json.loads((ROOT / "recipe.json").read_text(encoding="utf-8"))


class ThemeTests(unittest.TestCase):
    def test_theme_and_inherited_families(self):
        recipe = json.loads((ROOT / "measured.json").read_text())
        expected = build(recipe)
        removed = set()
        for layout in expected["layouts"].values():
            for node in descendants(layout["content"]):
                props = node.get("props", {})
                for key in list(props):
                    if key.endswith("-font-family"):
                        removed.add(key)
                        del props[key]
        self.assertTrue(removed)
        self.assertEqual(build(dict(recipe, font_families="inherit")), expected)
        self.assertEqual(build(dict(recipe, font_families="theme")), build(recipe))
        with self.assertRaises(ValueError):
            build(dict(recipe, font_families="Arial"))

    def test_article_typography_comes_from_its_editor(self):
        recipe = json.loads((ROOT/"responsive.json").read_text())
        article = recipe["regions"]["article"]["body"][0]
        styles = {"font-family":"mono", "color":"#f100ff", "hover-color":"#ffffff", "font-size":19}
        devices = dict.fromkeys(("desktop","tablet","mobile"), styles)
        article.update(devices)
        article["parts"] = {"articlecontent":devices, "articletitle":devices}
        props = build(recipe)["layouts"]["article"]["content"][0]["zones"]["body"][0]["props"]
        for prefix in ("studio-", "studio-tablet-", "studio-mobile-"):
            for key in ("font-family", "color", "hover-color"):
                self.assertNotIn(prefix+key, props)
                self.assertNotIn(prefix+"part-articlecontent-"+key, props)
                self.assertEqual(props[prefix+"part-articletitle-"+key], styles[key])
            self.assertEqual(props[prefix+"part-articlecontent-font-size"], "19")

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
        self.assertEqual(set(doc["layouts"]), {"home", "article", "section", "page", "tag", "missing", "sitemap", "toc", "magazine"})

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


class MeasuredTests(unittest.TestCase):
    def setUp(self):
        self.recipe = json.loads((ROOT / "measured.json").read_text())

    def test_dark_and_duplicate_menus(self):
        menu = {"type":"navigation","mode":"categories"}
        self.recipe["shared"]["header"] = [{"type":"group","desktop":{"background-color":"#112233"},
            "children":[menu,menu]}]
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            build(self.recipe)
        self.recipe["shared"]["header"][0]["children"] = [dict(menu,mobile={"display":"none"}),
            dict(menu,desktop={"display":"none"},mobile={"display":"flex"})]
        group = build(self.recipe)["layouts"]["home"]["content"][0]["zones"]["header"][0]["zones"]["after"][0]
        self.assertEqual(group["zones"]["content"][0]["props"]["studio-part-link-color"],"#ffffff")

    def test_native_archive_recommendations(self):
        def zones():
            return build(self.recipe)["layouts"]["magazine"]["content"][0]["zones"]
        region = self.recipe["regions"]["magazine"]
        self.assertEqual(zones()["after-main"][0]["props"]["id"],"magazine-recommended")
        region["after-main"] = []
        self.assertFalse(zones()["after-main"])
        region["after-main"] = [{"type":"stories","heading":"Editors’ picks"}]
        self.assertEqual([n["props"]["heading"] for n in zones()["after-main"]],["Editors’ picks"])
        del region["after-main"]
        region["body"].append({"type":"stories"})
        self.assertFalse(zones().get("after-main"))
        del self.recipe["regions"]["magazine"]
        self.assertEqual(zones()["after-main"][0]["props"]["count"],"3")

    def test_magazine(self):
        spec = self.recipe["regions"]["magazine"]["body"][0]
        spec.update(columns=3,page_size=12,filters=False)
        block = build(self.recipe)["layouts"]["magazine"]["content"][0]["zones"]["body"][0]
        self.assertEqual(block["type"],"MagazineIssues")
        self.assertEqual(block["props"]["page-size"],"12")
        self.assertEqual(block["props"]["filters"],"off")
        for key,value in [("columns",5),("page_size",49),("filters",1)]:
            with self.assertRaises(ValueError):
                build({**self.recipe,"regions":{**self.recipe["regions"],"magazine":{"body":[dict(spec,**{key:value})]}}})
        del self.recipe["coverage"]["magazine"]
        del self.recipe["regions"]["magazine"]
        self.assertIn("MagazineIssues",json.dumps(build(self.recipe)["layouts"]["magazine"]))

    def home_stories(self, body):
        self.recipe["regions"]["home"]["body"] = body
        layouts = build(self.recipe)["layouts"]
        for slot, layout in layouts.items():
            if slot != "home":
                self.assertNotIn('"story-source": "priority"', json.dumps(layout))
        zones = layouts["home"]["content"][0]["zones"]
        return [n["props"] for n in descendants(zones["body"]) if n["type"] == "StoryList"]

    def test_featured_in_opening_group(self):
        def grid(size, count):
            return {"type":"stories", "fields":["headline", "photo"], "count":count,
                    "parts":{"headline":{"desktop":{"font-size":size}}}}
        strip = {"type":"stories", "fields":["date","headline"]}
        opening = {"type":"group", "children":[grid(16, 3), grid(30, 1)]}
        body = [strip, opening, grid(48, 1)]
        original = json.dumps(body)
        stories = self.home_stories(body)
        self.assertEqual([s["story-source"] for s in stories], ["all","all","priority","all"])
        self.assertEqual(stories[0]["card-fields"], "date,headline")
        self.assertEqual(stories[2]["card-fields"], "headline,photo")
        self.assertEqual(stories[2]["grid-columns"], "1")
        self.assertEqual(json.dumps(body), original)
        self.assertEqual(self.home_stories([grid(20,3), grid(42,1)])[0]["story-source"], "priority")

    def test_featured_overrides_and_plain_grids(self):
        plain = {"type":"stories", "fields":["headline","date"]}
        hero = {"type":"stories", "layout":"hero"}
        self.assertEqual(self.home_stories([plain,plain])[0]["card-fields"], "photo,headline,date")
        self.assertEqual(self.home_stories([{"type":"stories"},hero])[1]["story-source"], "priority")
        selected = dict(plain, lead=True)
        stories = self.home_stories([hero,selected])
        self.assertEqual([s["story-source"] for s in stories], ["all","priority"])
        self.assertEqual(stories[1]["card-fields"], "photo,headline,date")
        for bad in ([selected,selected], [dict(plain, lead="yes")], [{"type":"stories","lead":True,"layout":"wire-briefs"}]):
            with self.assertRaises(ValueError):
                self.home_stories(bad)
        self.recipe["regions"]["article"]["after-main"] = [selected]
        with self.assertRaises(ValueError):
            self.home_stories([hero])

    def test_featured_ignores_asides_and_hidden_groups(self):
        hero = {"type":"stories", "layout":"hero"}
        hidden = {"type":"group", "mobile":{"display":"none"}, "children":[hero]}
        self.recipe["regions"]["home"]["aside-start"] = [hero]
        stories = self.home_stories([hidden, {"type":"stories"}])
        self.assertEqual([s["story-source"] for s in stories], ["all","priority"])
        home = build(self.recipe)["layouts"]["home"]["content"][0]["zones"]
        self.assertEqual(home["aside-start"][0]["props"]["story-source"], "all")

    def test_masthead_binding(self):
        from build_theme import descendants
        header = self.recipe["shared"]["header"]
        small = {"type":"text", "element":{"source":"name"}}
        big = {"type":"text", "element":{"source":"name","tag":"a","href":"/"},
               "desktop":{"font-size":36}}
        link = {"type":"text", "element":{"source":"name","tag":"a","href":"/about"}}
        header[0]["children"].append(small)
        header.append(link)
        self.recipe["shared"]["footer"].append(small)
        for legacy in (False, True):
            if legacy:
                header[1]["children"][0] = big
            for layout in build(self.recipe)["layouts"].values():
                zones = layout["content"][0]["zones"]
                props = [n["props"] for n in descendants(zones["header"])]
                logos = [p for p in props if p.get("bind") == "site-logo"]
                self.assertEqual(len(logos), 1)
                self.assertEqual([p.get("href") for p in props if p.get("bind") == "public-name"], ["/about"])
                self.assertIn("public-name", json.dumps(zones["footer"]))
                if legacy:
                    self.assertEqual(logos[0]["studio-font-size"], "36")
                    self.assertNotIn("href", logos[0])
                    self.assertNotIn("tag", logos[0])

    def test_navigation_rows(self):
        from build_theme import descendants
        import copy
        self.recipe["shared"]["footer"][0]["children"].pop()  # Replace the example pages menu.
        for region in ("header", "footer"):
            self.recipe["shared"][region].append({
                "type":"navigation", "mode":"categories" if region=="header" else "pages",
                "desktop":{"color":"#ffffff"}, "mobile":{"gap":10}
            })
        original = copy.deepcopy(self.recipe)
        for layout in build(self.recipe)["layouts"].values():
            for region in ("header", "footer"):
                blocks = layout["content"][0]["zones"][region][0]["zones"]["after"]
                nav = blocks[-1]["props"]
                self.assertEqual(nav["studio-display"], "flex")
                self.assertEqual(nav["studio-flex-direction"], "row")
                self.assertEqual(nav["studio-flex-wrap"], "wrap")
                self.assertEqual(nav["studio-mobile-gap"], "10")
                self.assertEqual(nav["studio-part-link-color"], "#ffffff")
                for item in descendants(blocks):
                    if item["props"].get("navigation-mode") == "drawer":
                        self.assertNotIn("studio-flex-wrap", item["props"])
            column = blocks[0]["zones"]["content"][1]["props"]
            self.assertEqual(column["studio-flex-direction"], "column")
            self.assertEqual(column["studio-mobile-flex-direction"], "row")
        self.assertEqual(self.recipe, original)

    def test_measured(self):
        from build_theme import descendants
        layouts = build(self.recipe)["layouts"]
        self.assertEqual(set(layouts), set(self.recipe["coverage"]))
        ids=set()
        for slot, layout in layouts.items():
            frame=layout["content"][0]
            self.assertEqual(frame["props"]["studio-container"],"0:0:15,768:720:15,992:960:15,1200:1140:15,1900:1610:15")
            footer=frame["zones"]["footer"][0]
            self.assertEqual(footer["props"]["mantle-mode"],"custom-only")
            self.assertNotIn("public-email", json.dumps(footer))
            self.assertNotIn("Home", json.dumps(footer))
            self.assertNotIn("letterbox", json.dumps(footer))
            self.assertNotIn("reuters", json.dumps(frame))
            for block in descendants([frame]):
                props=block["props"]
                self.assertTrue(all(isinstance(v,str) for v in props.values()))
                self.assertNotIn(props["id"],ids)
                ids.add(props["id"])
        home=layouts["home"]["content"][0]
        self.assertEqual(home["props"]["story_budget"],"40")
        lead=home["zones"]["body"][0]["zones"]["content"][0]["props"]
        self.assertEqual(lead["studio-part-topic-slant"],"20")
        self.assertEqual(lead["studio-part-photo-offset-x"],"10")
        self.assertEqual(lead["studio-mobile-part-headline-font-size"],"24")

    def test_no_unmeasured_fallback(self):
        for patch in [dict(container=[]),dict(container=[[0,0,15],[0,0,32]]),dict(coverage={}),dict(shared={}),dict(regions={}),dict(footer=[{"source":"email"}])]:
            with self.assertRaises(ValueError):
                build(dict(self.recipe,**patch))

    def test_unsafe_style(self):
        lead=self.recipe["regions"]["home"]["body"][0]["children"][0]
        for bad in [{"offset-x":999},{"font-family":"url(x)"},{"tracks":[0,2]},{"aspect-ratio":"5/0"},{"color":"#abc;display:none"}]:
            lead["desktop"]=bad
            with self.assertRaises(ValueError):
                build(self.recipe)

    def test_compare(self):
        from compare import compare
        a={"width":390,"footer":dict(email=False,home=False,signup=False),
           "blocks":[dict(box=[15,100,360,200],borders=[["3px","solid","red"]]*4)]}
        b=json.loads(json.dumps(a))
        self.assertFalse(compare(a,b,{"photo":[0,0]}))
        b["blocks"][0]["box"][0]=0
        b["blocks"][0]["borders"][0][0]="0px"
        b["footer"]["email"]=True
        self.assertEqual(len(compare(a,b,{"photo":[0,0]})),3)
