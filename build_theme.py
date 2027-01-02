"""Build an editable nine-page Studio V6 theme from a small JSON recipe."""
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


def interactions(value, kind):
    require(isinstance(value, dict) and set(value) <= {"desktop","tablet","mobile"}, "Unknown interaction viewport")
    effects = {"fade","rise","slide","scale","lift","zoom"}
    result = {}
    for device, spec in value.items():
        require(isinstance(spec, dict) and set(spec) <= {"trigger","action","duration","easing","delay","text","title","motion"}, "Invalid interaction options")
        action = spec.get("action")
        require(action in effects | {"dialog","tooltip","expand","carousel","none"}, "Unknown action")
        if action == "none":
            result[device] = {"action":"none"}
            continue
        if action == "carousel":
            require(kind in ("stories","group"), "Use a story grid or group for a carousel")
        events = ["click"]
        if action in effects or action == "tooltip":
            events += ["hover","focus"]
        if action in effects:
            events += ["load","scroll"]
        trigger = spec.get("trigger", "scroll" if action in effects else "click")
        require(trigger in events, "Invalid trigger for action")
        if action in ("tooltip","expand","dialog"):
            require(isinstance(spec.get("text"),str) and spec["text"].strip() and len(spec["text"])<=1000, "Add plain message text")
        require(isinstance(spec.get("title",""),str) and len(spec.get("title",""))<=100, "Invalid title")
        for key,limit in (("duration",3000),("delay",2000)):
            require(type(spec.get(key,0)) is int and 0<=spec.get(key,0)<=limit, "Invalid timing")
        require(spec.get("motion","none") in effects | {"none"}, "Invalid motion")
        require(spec.get("easing","ease-out") in ("ease","ease-in","ease-out","ease-in-out","linear"), "Invalid easing")
        result[device] = dict(spec, trigger=trigger)
    return json.dumps(result, ensure_ascii=False, separators=(",",":"))


SLOTS = ("home", "article", "section", "tag", "page", "missing", "toc", "sitemap", "magazine")
PARTS = set("card topic headline summary photo metadata date action heading image link title copy time links brand input button caption label".split())
FIELDS = set("category photo headline date metadata summary action".split())
DEVICES = {"desktop": "", "tablet": "tablet-", "mobile": "mobile-"}
TOKENS = {
    "display": "block none grid flex inline-block inline-flex",
    "text-align": "left center right",
    "flex-direction": "row column row-reverse column-reverse",
    "flex-wrap": "wrap nowrap",
    "justify-content": "start center end space-around space-between",
    "align-items": "start center end stretch",
    "font-family": "serif sans system mono",
    "text-decoration": "underline none",
    "text-transform": "none capitalize uppercase lowercase",
    "box-shadow": "none soft raised",
}
BOUNDS = {k: (0, 320) for k in "gap padding padding-inline padding-block margin-bottom font-size order border-radius height block-min-height".split()}
BOUNDS.update({"grid-template-columns": (1,6), "width": (1,100), "max-width": (1,100),
               "border-width": (0,32), "border-top-width": (0,32), "line-percent": (80,300),
               "offset-x": (0,64), "offset-y": (0,64), "slant": (0,30)})


def luminance(color):
    rgb = [int(color[i:i+2], 16)/255 for i in (1,3,5)]
    return sum(w*(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4)
               for w,v in zip((.2126,.7152,.0722),rgb))


def chrome_style(path, device):
    result = {}
    for layer in path:
        for key in DEVICES:
            style = layer.get(key, {})
            require(isinstance(style,dict), "Invalid navigation styles")
            result.update(style)
            if key == device:
                break
    bg, fg = result.get("background-color"), result.get("color")
    for value in (bg,fg):
        if value is not None:
            require(isinstance(value,str) and re.fullmatch("#[a-fA-F0-9]{6}",value), "Invalid colour")
    if bg:
        light = luminance(bg)+.05
        if not fg or max(light,luminance(fg)+.05)/min(light,luminance(fg)+.05) < 4.5:
            fg = "#ffffff" if light*light < .0525 else "#000000"
    out = {"text-decoration":result.get("text-decoration","none")}
    if fg:
        out["color"] = fg
    if "hover-color" in result:
        out["hover-color"] = result["hover-color"]
    return out


def check_menus(blocks, hidden=(), visible=None):
    if visible is None:
        visible = set()
    for block in blocks:
        props = block["props"]
        mode = props.get("navigation-mode")
        display = ""
        masked = set(hidden)
        for device,prefix in DEVICES.items():
            display = props.get("studio-"+prefix+"display",display)
            if display == "none":
                masked.add(device)
            if mode and device not in masked:
                require((mode,device) not in visible, f"Duplicate {mode} navigation on {device}. Hide one menu at this breakpoint.")
                visible.add((mode,device))
        for children in block.get("zones",{}).values():
            check_menus(children,masked,visible)


def write_styles(props, spec, part=""):
    for device, pre in DEVICES.items():
        styles = spec.get(device, {})
        require(isinstance(styles, dict), "Use an object for device styles")
        for key, value in styles.items():
            if key in ("color","background-color","border-color","hover-color","hover-background-color"):
                require(isinstance(value, str) and re.fullmatch("#[a-fA-F0-9]{6}", value), "Invalid colour")
            elif key in TOKENS:
                require(value in TOKENS[key].split(), "Invalid " + key)
            elif key == "font-weight":
                require(type(value) is int and value in range(400,901,100), "Invalid weight")
            elif key == "tracks":
                require(isinstance(value,list) and 1<=len(value)<=6 and all(type(i) is int and 1<=i<=9999 for i in value), "Use 1 to 6 positive track weights")
                value = " ".join(map(str,value))
            elif key == "aspect-ratio":
                require(isinstance(value,str) and re.fullmatch(r"[1-9][0-9]{0,3}/[1-9][0-9]{0,3}",value), "Use width/height")
            else:
                require(key in BOUNDS and (key!="slant" or part=="topic") and (not part or key!="block-min-height"), "Unsupported style "+key)
                low, high = BOUNDS[key]
                require(type(value) is int and low<=value<=high, "Invalid "+key)
            props["studio-"+pre+("part-"+part+"-" if part else "")+key] = str(value)


def container_rules(rows):
    require(isinstance(rows,list) and 1<=len(rows)<=12, "Supply responsive widths")
    last = -1
    result = []
    for row in rows:
        require(isinstance(row,list) and len(row)==3 and all(type(n) is int for n in row), "Use [minimum viewport, outer width, inset]")
        start, width, pad = row
        require(last<start<=4096 and (last>=0 or start==0) and (width==0 or 320<=width<=3840) and 0<=pad<=160, "Invalid container or breakpoint")
        result.append(f"{start}:{width}:{pad}")
        last = start
    return ",".join(result)


def normalize_masthead(parts):
    """Use a single site logo for legacy home-linked or unlinked wordmarks."""
    def wordmark(node):
        props = node["props"]
        return props.get("bind") == "public-name" and props.get("href", "") in ("", "/")

    names = [node for node in descendants(parts) if wordmark(node)]
    if not names:
        return
    if not any(node["props"].get("bind") == "site-logo" for node in descendants(parts)):
        brand = max(names, key=lambda n: int(n["props"].get("studio-font-size", 0)))
        props = brand["props"]
        for key in ("href", "text", "tag"):
            props.pop(key, None)
        props.update({"bind": "site-logo", "component-name": "Site logo", "studio-text-decoration": "none"})

    def drop_duplicates(nodes):
        nodes[:] = [node for node in nodes if not wordmark(node)]
        for node in nodes:
            for children in node.get("zones", {}).values():
                drop_duplicates(children)

    drop_duplicates(parts)


def descendants(nodes):
    for node in nodes:
        yield node
        for children in node.get("zones",{}).values():
            yield from descendants(children)


def select_home_lead(body):
    """Mark the opening image card, leaving headline strips and sidebars alone."""
    def candidates(nodes):
        for node in nodes:
            p = node["props"]
            if any(p.get("studio-" + prefix + "display") == "none" for prefix in DEVICES.values()):
                continue
            if node["type"] == "StoryList" and p["layout"] not in ("wire-briefs", "wire-analysis"):
                if not any(p.get("studio-" + prefix + "part-photo-display") == "none" for prefix in DEVICES.values()):
                    yield p
            for children in node.get("zones", {}).values():
                yield from candidates(children)

    groups = [list(candidates([block])) for block in body]
    lists = [p for group in groups for p in group]
    explicit = [n["props"] for n in descendants(body) if n["props"].get("story-source") == "priority"]
    require(len(explicit) <= 1, "Choose only one homepage lead")
    if explicit:
        lead = explicit[0]
        require(lead in lists, "Use a homepage lead with a photo visible at all widths")
    elif lists:
        # A native lead has a dedicated image. For composed layouts compare
        # cards within the opening group only, ahead of later section leads.
        native = ("hero", "lead-stack", "wire-lead", "network-lead", "bulletin-lead")
        lead = next((p for p in lists if p["layout"] in native), None)
        if lead is None:
            for group in groups:
                photos = [p for p in group if "photo" in p.get("card-fields", "photo").split(",")]
                if photos:
                    lead = photos[0]
                    if lead["count"] != "1":
                        single = [p for p in photos if p["count"] == "1"]
                        lead = max([lead] + single, key=lambda p: int(p.get("studio-part-headline-font-size", 0)))
                    break
        if lead is None:
            lead = lists[0]  # All candidates are composed text grids.
    else:
        return

    lead["story-source"] = "priority"
    if "card-fields" in lead and "photo" not in lead["card-fields"].split(","):
        lead["card-fields"] = "photo," + lead["card-fields"]
    if lead["layout"] == "grid" and "grid-mode" in lead and lead["count"] == "1":
        for key in ("grid-columns", "grid-tablet-columns", "grid-mobile-columns"):
            lead[key] = "1"


def build(recipe):
    require(isinstance(recipe, dict) and set(recipe) <= {"font_families", "banner_position", "container", "shared", "coverage", "frames", "regions", "name", "header", "home", "section", "action", "measure", "masthead", "article_fields", "article_spacing", "footer", "footer_only", "article_elements"}, "Unknown recipe fields")
    families = recipe.get("font_families", "theme")
    require(families in ("theme", "inherit"), "Use theme or inherit for font_families")
    name = recipe.get("name")
    require(isinstance(name, str) and 0 < len(name.strip()) <= 80, "Use a design name of 1 to 80 characters")
    slug = re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "publication"
    variant = recipe.get("header")
    require(recipe.get("banner_position","below") in ("above","below"),"Invalid header ad position")
    shared = recipe.get("shared", {})
    require(isinstance(shared,dict) and set(shared)<={"header","footer"}, "Share only header and footer")
    measured = variant == "custom"
    if measured:
        require("container" in recipe, "Measure the container at each breakpoint")
        require(set(shared)=={"header","footer"} and shared["header"], "Supply a measured header and footer. Use [] for an absent footer.")
        require(not any(recipe.get(k) for k in ("footer","footer_only","masthead","home","section")), "Remove legacy presets when using measured layouts")
        coverage = recipe.get("coverage")
        require(isinstance(coverage,dict) and set(coverage) in (set(SLOTS),set(SLOTS)-{"magazine"}) and all(v in ("observed","inferred") for v in coverage.values()), "Mark layouts observed or inferred")
    else:
        require(variant in FAMILIES, "Choose custom, cnn, reuters-v2 or nbc-news")
    family = FAMILIES.get(variant,"wire")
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
    allowed = set("title description author byline date updated created publisher categories image content tags share note corrections keywords views reading featured slug url status seotitle seodescription contents".split())
    fields = recipe.get("article_fields", ["content", "share"])
    require(isinstance(fields, list) and all(isinstance(k, str) and k in allowed for k in fields)
            and len(fields) == len(set(fields)), "Invalid or duplicate article fields")
    article = {"article-width": str(measure), "article-content": "body", "article-fields": ",".join(fields) or "empty"}
    spacing = recipe.get("article_spacing", {})
    require(isinstance(spacing, dict), "Invalid article spacing")
    for key, value in spacing.items():
        require(re.fullmatch(r"(?:(?:tablet|mobile)-)?(?:margin|padding)-(?:inline|block)", key)
                and type(value) is int and 0 <= value <= 120, "Invalid article spacing")
        article["article-" + key] = str(value)
    footer = recipe.get("footer", [])
    elements = recipe.get("article_elements", [])
    require(isinstance(elements, list) and isinstance(footer, list) and type(recipe.get("footer_only", False)) is bool,
            "Supply lists of editable elements")
    require(footer or not recipe.get("footer_only"), "Supply custom footer elements first")
    frames = recipe.get("frames", {})
    require(isinstance(frames,dict) and set(frames)<=set(SLOTS),"Unknown frame")
    regions = recipe.get("regions", {})
    require(isinstance(regions,dict) and set(regions) <= set(SLOTS), "Invalid layout slot")
    if "magazine" not in regions:
        regions = {**regions, "magazine": {"body": [{"type": "issues"}]}}
    layouts = {}
    for slot in SLOTS:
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
        settings = frames.get(slot,{})
        require(isinstance(settings,dict) and set(settings)<={"container","pagination","width","aside","aside_percent","main_max_px","fit_aside","include_comments"},"Invalid frame options")
        for key, prop in (("fit_aside","aside-fit"),("include_comments","aside-comments")):
            if key in settings:
                require(slot == "article" and type(settings[key]) is bool, "Use a boolean on the article frame")
                frame["props"][prop] = "1" if settings[key] else "0"
        if "container" in settings or "container" in recipe:
            frame["props"]["studio-container"] = container_rules(settings.get("container", recipe.get("container")))
        if "pagination" in settings:
            require(slot in ("section","home") and type(settings["pagination"]) is bool, "Pagination requires a home or section feed")
        if "width" in settings:
            require(settings["width"] in ("reading","desktop","wide","fluid"),"Unknown frame width")
            frame["props"]["studio-frame-cap"]=settings["width"]
        if "main_max_px" in settings:
            n=settings["main_max_px"]
            require(type(n) is int and 320<=n<=2400,"Use a 320 to 2400 pixel main width")
            frame["props"]["main-max-px"]=str(n)
        if "aside" in settings:
            require(settings["aside"] in ("off","left","right"),"Unknown aside position")
            frame["props"]["rail"]=settings["aside"]
        if "aside_percent" in settings:
            n=settings["aside_percent"]
            require(type(n) is int and 15<=n<=45,"Use a 15 to 45 percent aside")
            frame["props"]["rail-width"]=str(n)
        zones = frame["zones"] = {
            "header": [node("Header", variant=variant, logo="left", text="Site title",
                            title_place="with-logo", button="button-" + family, **masthead)],
            "footer": [node("Footer", text="Footer", letterbox="letterbox-" + family)],
        }
        if measured:
            zones["header"] = [node("Header",text="Header")]
            zones["footer"] = [node("Footer",text="Footer")]
            require(isinstance(regions.get(slot),dict) and regions[slot].get("body"), "Compose the body for " + slot)

        if "banner_position" in recipe:
            zones["header"][0]["props"]["banner-position"]=recipe["banner_position"]

        def element(item, sources, binding):
            require(isinstance(item, dict) and set(item) <= {"tag", "source", "text", "href", "button", "mailbox"}, "Invalid element")
            tag, source = item.get("tag", "p"), item.get("source", "")
            require(tag in ("h1", "h2", "h3", "p", "a", "strong", "span", "blockquote"), "Invalid element tag")
            require(isinstance(source, str) and (not source or source in sources), "Invalid data source")
            text = item.get("text", "")
            require(isinstance(text, str) and (source or text.strip()), "Choose a field or label")
            props = dict(tag=tag, bind=binding + source if source else "none", text=text)
            if source == "email":
                role = item.get("mailbox", "press")
                require(role in ("admin", "press", "partnerships"), "Invalid mailbox")
                props["mailbox"] = role
            if "href" in item:
                href = item["href"]
                require(tag == "a" and isinstance(href, str) and re.fullmatch(r"(?:/(?!/)|https://[a-zA-Z0-9.-]+(?:/|$))[^\s]*", href)
                        and not any(c in href for c in ('\\', ' ', '<', '>', '"')) and not any(c.isspace() for c in href), "Invalid link")
                props["href"] = href
            if item.get("button"):
                require(tag == "a", "Use a link for a button")
                props.update({"studio-display":"inline-block", "studio-padding":"12", "studio-border-radius":"8",
                              "studio-color":"#ffffff", "studio-background-color":"#1855c5"})
            return node("BoundText", **props)

        if footer:
            foot = zones["footer"][0]
            foot["zones"] = {"after": [element(item, {"name","domain","url","description","language","newsletter","email"}, "public-") for item in footer]}
            if recipe.get("footer_only"):
                foot["props"]["mantle-mode"] = "custom-only"
        body = []
        if isinstance(regions.get(slot),dict) and "body" in regions[slot]:
            pass
        elif slot in ("home", "section"):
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
            body = [element(item, allowed, "article-") for item in elements]
            body.append(node("ArticleBody", **article))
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
        # A measured region replaces only that part of the standard layout.
        overrides = regions.get(slot, {})
        require(isinstance(overrides, dict) and set(overrides) <= {
            "header", "before-main", "aside-start", "body", "aside-end", "after-main", "footer"
        }, "Unknown frame region")
        overrides = {**shared, **overrides}
        cursor = 0

        def component(spec, depth=0, ancestors=()):
            nonlocal cursor
            require(depth <= 10 and serial < 300 and isinstance(spec, dict), "Invalid or oversized component tree")
            kind = spec.get("type")
            options = {
                "group": {"children", "match"}, "video": {"children"},
                "stories": {"fields", "side", "layout", "heading", "count", "columns", "balanced", "suggested", "fill_ad", "lead"},
                "text": {"element"}, "ad": {"slot"}, "logo": set(), "navigation": {"mode"}, "copyright": set(), "date": set(), "search-link": set(), "listing-title": set(),
                "article": set(), "title": set(), "content": set(), "comments": set(),
                "issues": {"heading", "page_size", "columns", "filters"}, "links": set(), "search": set(), "letterbox": set(),
            }
            require(kind in options and set(spec) <= options[kind] | {"breakpoints", "parts", "interactions", "type", "name", "desktop", "tablet", "mobile"}, "Invalid component or options")
            label = spec.get("name", kind.title())
            require(isinstance(label, str) and 0 < len(label.strip()) <= 80, "Name the layer")
            if kind in ("group", "video"):
                children = spec.get("children", [])
                require(isinstance(children, list), "Use a list of children")
                block = node("Container")
                block["zones"] = {"content": [component(x, depth+1, ancestors+(spec,)) for x in children]}
                if kind == "video":
                    require(children, "Add an editable caption or overlay for the video background")
                    block["props"]["studio-media"] = "video"
                if "match" in spec:
                    require(slot == "page" and spec["match"] in ("about", "contact", "other"), "Invalid page match")
                    block["props"]["page-match"] = spec["match"]
            elif kind == "issues":
                require(slot == "magazine" and region == "body", "Use issues in the magazine body")
                block = node("MagazineIssues")
                for key, limit in (("columns",4), ("page_size",48)):
                    if key in spec:
                        require(type(spec[key]) is int and 1 <= spec[key] <= limit, "Invalid issue "+key)
                        block["props"][key.replace("_","-")] = str(spec[key])
                if "heading" in spec:
                    require(isinstance(spec["heading"],str) and len(spec["heading"]) <= 90, "Invalid archive heading")
                    block["props"]["heading"] = spec["heading"]
                require(type(spec.get("filters",True)) is bool, "Use boolean filters")
                if not spec.get("filters",True):
                    block["props"]["filters"] = "off"
            elif kind == "stories":
                style = spec.get("layout", "grid")
                count = spec.get("count", 6 if style == "grid" else COUNTS.get(style))
                heading = spec.get("heading", "")
                require(style in COUNTS and type(count) is int and 1 <= count <= 12 and cursor+count <= 60, "Invalid story group")
                require(isinstance(heading, str) and len(heading) <= 90, "Invalid heading")
                block = stories(style, count, cursor, heading)
                if "lead" in spec:
                    require(slot == "home" and region == "body" and type(spec["lead"]) is bool,
                            "Use a boolean lead on a homepage body story list")
                    if spec["lead"]:
                        block["props"]["story-source"] = "priority"
                if "fields" in spec:
                    order = spec["fields"]
                    require(style=="grid" and isinstance(order,list) and all(isinstance(x,str) and x in FIELDS for x in order)
                            and "headline" in order and len(order)==len(set(order)) and not ("date" in order and "metadata" in order), "Invalid card fields")
                    block["props"]["card-fields"] = ",".join(order)
                if "side" in spec:
                    require(spec["side"] in ("left","right") and "photo" in spec.get("fields",[]), "Place a photo beside the text")
                    block["props"]["card-side"]=spec["side"]
                if "fill_ad" in spec:
                    require(style == "grid" and type(spec["fill_ad"]) is bool, "Use a boolean on a grid")
                    block["props"]["grid-fill-ad"] = "1" if spec["fill_ad"] else "0"
                if "suggested" in spec:
                    require(slot == "article" and type(spec["suggested"]) is bool, "Suggestions belong on article pages")
                    if spec["suggested"]:
                        block["props"].update({"suggest":"1","suggestions-editable":"1"})
                cursor += count
                if style == "grid":
                    cols = spec.get("columns", [3, 2, 1])
                    require(isinstance(cols, list) and len(cols)==3 and all(type(n) is int and 1<=n<=6 for n in cols), "Provide three column counts")
                    require(type(spec.get("balanced", True)) is bool, "Use true or false")
                    block["props"]["grid-mode"] = "balanced" if spec.get("balanced", True) else "responsive"
                    for key, value in zip(("columns","tablet-columns","mobile-columns"), cols):
                        block["props"]["grid-"+key] = str(value)
                else:
                    require("columns" not in spec and "balanced" not in spec, "Columns require a grid")
            elif kind == "text":
                public = {"name","domain","url","description","language","newsletter","email"}
                block = element(spec.get("element"), allowed if slot=="article" and region not in shared_regions else public, "article-" if slot=="article" and region not in shared_regions else "public-")
            elif kind == "ad":
                require(spec.get("slot") in ("horizontal","vertical","square","card","pair","carousel"), "Choose a native ad placement")
                block = node("AdSlot", **{"ad-behavior":spec["slot"]})
            elif kind=="listing-title":
                require(slot in ("tag","section"), "Use a listing title on a tag or section")
                block=node("BoundText",bind=kind)
            elif kind in ("logo","navigation","search-link","date","copyright"):
                block = node("BoundText", bind="site-"+kind)
                if "mode" in spec:
                    require(spec["mode"] in ("drawer","categories","pages"),"Invalid navigation mode")
                    block["props"]["navigation-mode"]=spec["mode"]
            else:
                require(kind not in ("article","comments") or slot=="article", "Use on article only")
                require(kind not in ("title","content") or slot=="page", "Use on page only")
                require(kind!="links" or slot in ("sitemap","toc"), "Invalid links placement")
                block = node({"article":"ArticleBody","title":"PageTitle","content":"PageContent","links":"PageLinks",
                              "comments":"ReaderComments","letterbox":"Letterbox","search":"ArticleSearch"}[kind],
                             **(article if kind=="article" else {}))
            props = block["props"]
            props["component-name"] = label
            if "interactions" in spec:
                require(kind not in ("ad","comments"),"Use a surrounding group for this interaction")
                props["interactions"]=interactions(spec["interactions"],kind)
                if any(item.get("action")=="carousel" for item in spec["interactions"].values()):
                    require(kind=="group" and len(children)>=2 or kind=="stories" and style=="grid","Provide multiple slides or a grid")
            if "breakpoints" in spec:
                bp=spec["breakpoints"]
                require(isinstance(bp,list) and len(bp)==2 and all(type(n) is int for n in bp) and
                        320<=bp[0]<=900 and 601<=bp[1]<=1600 and bp[0]<bp[1], "Use [mobile max, tablet max]")
                props["studio-mobile-max"],props["studio-tablet-max"]=map(str,bp)
            # The reader uses an inline single-column grid for these bindings.
            # Style the actual nav, not just its surrounding masthead or footer.
            menu = kind == "navigation" and spec.get("mode") in ("categories", "pages")
            if menu:
                write_styles(props, {"desktop": {
                    "display": "flex", "flex-direction": "row", "flex-wrap": "wrap",
                    "align-items": "center", "justify-content": "center" if region == "header" else "start",
                    "gap": 20
                }})
            write_styles(props,spec)
            if region in ("header","footer") and kind in ("logo","navigation","search-link"):
                # An anchor has its own browser/theme color. Resolve the nearest
                # measured surface and foreground across responsive overrides.
                target = "link" if menu else ""
                previous = {}
                for device in DEVICES:
                    link = chrome_style(ancestors+(spec,), device)
                    changed = {k:v for k,v in link.items() if previous.get(k) != v}
                    write_styles(props, {device:changed}, target)
                    previous = link
            parts=spec.get("parts",{})
            require(isinstance(parts,dict), "Use a part map")
            for part, styles in parts.items():
                require((part in PARTS or kind=="article" and part.startswith("article") and part[7:] in allowed)
                        and isinstance(styles,dict) and set(styles)<=set(DEVICES), "Unsupported component part "+part)
                write_styles(props,styles,part)
            if kind == "article":
                # Keep the reference's geometry. Each destination article
                # supplies its own text styles, with site typography as fallback.
                for prefix in DEVICES.values():
                    for part in ("", "part-articlecontent-"):
                        for key in ("font-family", "color", "hover-color"):
                            props.pop("studio-"+prefix+part+key, None)
            return block

        shared_regions = ("header","footer")
        for region in ("header","before-main","aside-start","body","aside-end","after-main","footer"):
            if region not in overrides:
                continue
            specs = overrides[region]
            require(isinstance(specs, list), "Use an array for each region")
            parts = [component(x) for x in specs]
            if region in ("header","footer"):
                if region == "header":
                    normalize_masthead(parts)
                check_menus(parts)
                shell = zones[region][0]
                shell["props"].update({"mantle-mode":"custom-only","share-mode":"independent"})
                shell["zones"] = {"after":parts}
            else:
                zones[region] = parts
        if slot == "home":
            select_home_lead(zones.get("body", []))
        if slot == "magazine":
            # Keep the reader's native opt-out and sparse-feed behavior. An
            # explicit after-main (including []) always belongs to the editor.
            if "after-main" not in overrides and not any(
                b["type"] in ("StoryList", "ArticleList") for b in descendants([frame])
            ):
                zones["after-main"] = [{"type": "StoryList", "props": {
                    "id": "magazine-recommended", "heading": "Recommended stories",
                    "layout": "grid", "count": "3", "start": "0", "read-more-enabled": "0"
                }}]
            require(sum(b["type"]=="MagazineIssues" for b in descendants(zones["body"]))==1,
                    "Include exactly one issues component in the magazine body")
        if measured:
            body_nodes=list(descendants(zones["body"]))
            types=[b["type"] for b in body_nodes]
            if slot=="article":
                require(types.count("ArticleBody")==1 and "content" in fields, "Keep the full article")
            if slot=="page":
                require("PageContent" in types, "Keep the site page content")
            if slot in ("toc","sitemap"):
                require("PageLinks" in types,"Keep the page links")
            if slot in ("home","section","tag"):
                require("StoryList" in types, "Missing feed on "+slot)
        if slot == "article" and overrides:
            frame["props"]["suggestions-editable"] = "1"
        if "body" in overrides:
            if slot in ("page","toc","sitemap"):
                frame["props"]["page-links-editable"] = "1"
            if slot=="home":
                frame["props"]["story_budget"] = str(cursor)
        layouts[slot] = dict(id="studio-" + prefix, name=name.strip(), scope="page", kind=slot,
                             locked=False, permanent=False, detached=True, studio_copy=True, content=[frame])
        if settings.get("pagination"):
            layouts[slot]["show_pagination"]=True
    # Normally the reader keeps measured families as fallbacks for sites
    # with Default selected. An inherit recipe omits those fallback overrides.
    if families == "inherit":
        for layout in layouts.values():
            for block in descendants(layout["content"]):
                props = block.get("props", {})
                for key in list(props):
                    if key.startswith("studio-") and key.endswith("-font-family"):
                        del props[key]
    doc = {"version": 1, "layouts": layouts}
    require(len(json.dumps(doc,ensure_ascii=False,indent=2).encode()) < 4*1024*1024, "Theme exceeds 4 MB")
    return doc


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
