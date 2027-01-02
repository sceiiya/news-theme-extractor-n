# Templater

Turn a news website URL, screenshots or both into an editable Studio V6 theme. You can try **harbor-dispatch.v6.json** directly in Templates → Import theme. It uses the site's own publishing data.

[Download the skill ZIP](https://github.com/sceiiya/news-theme-extractor-n/releases/latest/download/news-theme-extractor-n.zip) · [Download an example theme](https://github.com/sceiiya/news-theme-extractor-n/releases/latest/download/harbor-dispatch.v6.json) · [Read the skill](SKILL.md)

## Templater 1.6.5

Site Settings override theme font families across desktop, tablet and mobile. The display font controls headlines. When only a body font is selected, headlines follow it. A display-only choice leaves body text with the theme. Explicit article formatting still wins.

Recipes keep measured font families as fallbacks by default (`"font_families": "theme"`). Select `"font_families": "inherit"` to omit component and part font families across all pages, including responsive variants. Sizes, weights, colors and spacing stay intact. This option applies when generating a theme. Site Settings work with either export.

Dynamic articles respect each story’s saved font family and text color. Unassigned text uses the receiving site's typography. The builder leaves those choices open at desktop, tablet and mobile widths while retaining the measured type size, spacing, column width and separate headline styling. Existing site copies pick up the reader change when republished. No theme reimport is required.

Use `{"type":"logo"}` for the masthead. The builder upgrades older header name layers to the destination site logo, keeps the site name as a fallback and removes duplicate name labels. Footer text and links to other destinations stay intact.

Category and page menus wrap horizontally by default. The builder checks for repeated menus and adjusts link contrast on solid backgrounds. The Magazine archive uses the publication’s shared header and footer and the site’s published issues. The default archive includes the native Recommended stories list. Set an explicit empty after-main to omit it. Importing the theme leaves Magazine visibility unchanged.

Rebuild older recipes and preview them before replacing a saved layout. Use an explicit column for a vertical footer group. Existing imported themes retain their saved settings.

## Featured articles

The homepage gives one prominent story list **Featured first** priority. The builder prefers a native lead or a photo card in the opening group. It leaves headline strips and sidebars in place. Set `"lead": true` on a homepage body story list to choose the card yourself.

```json
{"type":"stories","lead":true,"count":1,"columns":[1,1,1],"fields":["photo","headline","summary"]}
```

Nexus supplies the assigned article and its site-specific featured image. A homepage without featured articles still shows ordinary stories. Check Site only with one featured story and several newer unfeatured stories.

## Measured layouts

**Compatibility** Measured themes need a Studio reader that supports responsive containers and composed cards. Check support before importing. Use the legacy preset recipe for older installations.

Run `python3 build_theme.py measured.json my-theme.v6.json` to build the nine-layout example. Use `python3 -m unittest` to run the offline tests. The [measurement guide](SKILL.md#compose-without-defaults) explains how to replace the example with a new site’s layout.

## Install with an AI assistant

> Install the news-theme-extractor-n skill (Templater) from https://github.com/sceiiya/news-theme-extractor-n in my personal skills. Review the files first. Keep SKILL.md, build_theme.py, measure.js, compare.py, measured.json, responsive.json, recipe.json and harbor-dispatch.v6.json together in news-theme-extractor-n. If you cannot install skills here, use the instructions for this conversation and tell me how to save them. Whenever I send V6 and a URL or screenshots, return the finished theme as a downloadable .v6.json attachment.

Use a chat with file generation enabled for a direct download. A repository link alone cannot enable tools or persistent installation in every AI.

## Try it

> V6 https://example.org/ — name it Harbor Dispatch V2. Use these screenshots for desktop and mobile. Check an article and a section too. Give me the downloadable Studio V6 .v6.json and tell me which views you inferred.

Replace the URL with the publication you want. A single homepage URL is enough to start. Attach full-page screenshots for blocked references or important details. Avoid personal data and use materials you have permission to share.

## Setup

Download the skill ZIP and extract the **news-theme-extractor-n** folder. Review the files first.

- **ChatGPT** — Where Skills is enabled, use Skills → Add → Upload from your computer with the skill package in the format your workspace accepts. Alternatively, paste SKILL.md into a conversation and attach the sample theme and recipe. Include build_theme.py if your environment supports Python. [OpenAI skills guide](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- **Gemini** — Create a Gem named Templater. Paste the body of SKILL.md into Instructions. Add the example JSON and recipe as knowledge if supported. Save the Gem. You can also paste the instructions in a chat. [Google Gem guide](https://support.google.com/gemini/answer/15235603?hl=en)
- **Agents that discover SKILL.md** — Place the renamed folder in your agent's configured skills directory and reload. Ask for V6 followed by the link.
- **Without an AI runtime** — Edit a copy of measured.json or the legacy recipe.json, then run the command below inside the extracted folder with Python 3.8 or newer. The builder works offline. The AI or a person analyzes the reference and chooses the recipe.

```sh
python3 build_theme.py recipe.json my-theme.v6.json
```

## Import

Choose Templates → Import theme → Import V6 layout JSON. Select the **.v6.json** file, review the result and choose Save as new theme. Keep the original as a separate version. Assign the design separately when ready. The ZIP and recipe are setup files.

The default measured workflow uses editable headers, footers, responsive containers and story parts across nine layouts. See [the example recipe](measured.json) and [verification steps](SKILL.md#verify-and-deliver). This requires a compatible Studio reader. The legacy preset path uses three header families and 23 native story layouts. It creates home, article, section, tag, shared page, missing page, contents and sitemap layouts. It requires a Studio runtime with the Reuters V2, CNN and NBC News presets. It cannot guarantee an exact match or add custom renderers. Test responsiveness and check the output before publishing. The example uses no external assets, tokens or embedded scripts.


## Article and footer examples

The sample shows editable article content, sharing, phone spacing and footer elements. See [Dynamic articles and footer composition](SKILL.md#dynamic-articles-and-footer-composition) for field names and the recipe format. Use a Studio V6 build with article parts and public site bindings to preview these additions.

## Interactions in v1.3

See [Replicate interactions and page widths](SKILL.md#replicate-interactions-and-page-widths). The measurement helper reports motion and visible state for comparison. The assistant maps observed behavior to editable controls in the recipe. The example includes a desktop tooltip, a mobile dialog, expandable details, a responsive carousel and a centered section with an aside. Use a Studio build supporting interactions. Earlier builds can ignore new properties.

## Responsive region example

Run `python3 build_theme.py responsive.json edition.v6.json` for an editable custom masthead, a responsive grid, a bottom ad placement, an editable recommendation list, dynamic article and section layouts, and separate About and Contact compositions. See [Measured layouts](SKILL.md#measured-layouts). These options require Studio support for grid-mode, page-match and suggestions-editable. Use recipe.json on older installations. Reference measurements are supplied by the assistant or designer. The offline builder does not crawl a URL.

## Story grids and advertising

Use the article example in responsive.json. Set balanced to true and fill_ad to true on a stories grid to allow one compatible ad when the last row lacks exactly one story. Four columns with seven stories can show seven stories and an ad. Five or six stories show one complete row. Without an eligible ad the incomplete row disappears. Use fill_ad false to suppress the filler or balanced false to retain partial rows. A single column keeps all stories.

Set fit_aside and include_comments on the article frame to fit whole sidebar cards alongside the article and comments. Leave space after the first card for automatic sidebar advertising. Verify short and long articles and stacked mobile layouts. Check the measured shape and sibling position at each width before choosing a dedicated native ad slot. Avoid duplicating automatic placements or importing source creatives. Site settings and inventory control delivery. These options require a Studio reader that supports them.
