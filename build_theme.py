"""Build an editable eight-page Studio V6 theme from a small JSON recipe."""
import argparse
import json
import re
from pathlib import Path

FAMILIES = {"cnn": "network", "reuters-v2": "wire", "nbc-news": "bulletin-blue"}
COUNTS = {
    "wire-lead": 4, "wire-grid": 4, "wire-focus": 5, "wire-feature": 1,
    "wire-briefs": 4, "wire-columns": 8, "wire-report": 3, "wire-analysis": 3, "wire-rows": 12,
    "network-lead": 5, "network-trio": 9, "network-band": 4, "network-world": 10,
    "bulletin-lead": 8, "bulletin-split": 3, "bulletin-grid": 4, "bulletin-rows": 6,
    "bulletin-world": 2, "grid": 4, "list": 5, "row": 3, "hero": 4, "lead-stack": 4,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(recipe):
    require(isinstance(recipe, dict) and set(recipe) <= {"name", "header", "home", "section", "action", "measure", "masthead"}, "Unknown recipe fields")
    name = recipe.get("name")
    require(isinstance(name, str) and 0 < len(name.strip()) <= 80, "Use a design name of 1 to 80 characters")
    slug = re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "publication"
    variant = recipe.get("header")
    require(variant in FAMILIES, "Choose cnn, reuters-v2 or nbc-news")
    family = FAMILIES[variant]
    masthead = recipe.get("masthead", {})
    require(isinstance(masthead, dict), "Use an object for masthead settings")
    for key, value in masthead.items():
        require(isinstance(value, str), "Use string masthead values")
        if key in ("show-top-bar", "show-search"):
            require(value in ("0", "1"), "Use 0 or 1 for visibility")
        elif key == "utility-label":
            require(len(value) <= 80, "Use a short top bar label")
        elif key in ("date-position", "domain-position", "label-position"):
            require(value in ("left", "center", "right", "hidden"), "Invalid top bar position")
        elif key in ("menu-position", "search-position", "actions-position"):
            require(value in ("left", "right"), "Invalid header position")
        elif re.fullmatch(r"studio-(?:tablet-|mobile-)?(?:part-(?:drawer|toggle|mastnav|mastbar)-)?(?:background-)?color", key):
            require(re.fullmatch(r"#[0-9A-Fa-f]{6}", value), "Use a six-digit hex colour")
        else:
            raise ValueError("Unsupported masthead option")
    action = recipe.get("action", "")
    require(isinstance(action, str) and len(action) <= 40, "Use a short button label")
    measure = recipe.get("measure", 800)
    require(type(measure) is int and 520 <= measure <= 1100, "Invalid article width")
    layouts = {}
    for slot in ("home", "article", "section", "tag", "page", "missing", "toc", "sitemap"):
        prefix = slug + "-" + slot
        serial = 0

        def node(kind, **props):
            nonlocal serial
            serial += 1
            return {"type": kind, "props": {"id": f"{prefix}-{serial}", **props}}

        def stories(style, count, offset, heading=""):
            props = {"story-flow": "auto", "story-source": "all", "read-more-enabled": "1" if action else "0"}
            if action:
                props.update({"button": "button-" + family, "read-more-label": action})
            return node("StoryList", layout=style, count=str(count), start=str(offset),
                        sort="newest", meta="date-views", heading=heading, **props)

        frame = node("PageFrame", frame="beams")
        zones = frame["zones"] = {
            "header": [node("Header", variant=variant, logo="left", text="Site title",
                            title_place="with-logo", button="button-" + family, **masthead)],
            "footer": [node("Footer", text="Footer", letterbox="letterbox-" + family)],
        }
        body = []
        if slot in ("home", "section"):
            rows = recipe.get(slot)
            require(isinstance(rows, list) and rows, "Supply story groups for " + slot)
            offset = 0
            for row in rows:
                require(isinstance(row, list) and 1 <= len(row) <= 3, "Expected [layout, heading, count]")
                style, heading = row[0], row[1] if len(row) > 1 else ""
                require(style in COUNTS and isinstance(heading, str) and len(heading) <= 90, "Invalid layout or heading")
                count = row[2] if len(row) == 3 else COUNTS[style]
                require(type(count) is int and 1 <= count <= 12 and offset + count <= 60, "Invalid count or total over 60")
                body.append(stories(style, count, offset, heading))
                offset += count
            if slot == "home":
                frame["props"]["story_budget"] = str(offset)
        elif slot == "article":
            column = node("Container", measure=str(measure))
            column["zones"] = {"content": [
                node("BoundText", bind="title", tag="h1"), node("BoundText", bind="excerpt", tag="p"),
                node("BoundText", bind="author", tag="p"), node("FeaturedImage"), node("ArticleBody")]}
            body = [column, node("ArticleShare")]
            zones["after-main"] = [node("ReaderComments", component="comments-ruled")]
        elif slot == "tag":
            body = [stories("list", 8, 0)]
        elif slot != "page":
            title = {"missing": "Page not found", "toc": "Contents", "sitemap": "Sitemap"}[slot]
            body = [node("BoundText", bind="none", tag="h1", text=title)]
            if slot == "missing":
                body.append(node("BoundText", bind="none", tag="a", href="/", text="Home"))
        if body:
            zones["body"] = body
        layouts[slot] = dict(id="studio-" + prefix, name=name.strip(), scope="page", kind=slot,
                             locked=False, permanent=False, detached=True, studio_copy=True, content=[frame])
    return {"version": 1, "layouts": layouts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        doc = build(json.loads(args.recipe.read_text(encoding="utf-8")))
        with args.output.open("x", encoding="utf-8") as dest:
            json.dump(doc, dest, ensure_ascii=False, indent=2)
            dest.write("\n")
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))
