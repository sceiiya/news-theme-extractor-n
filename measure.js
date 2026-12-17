// Evaluate in the reference viewport. Only layout metadata leaves the page.
(() => {
  const blocks = []
  const ids = new Map()
  for (const el of document.querySelectorAll("header,nav,main,aside,footer,article,section,div,ul,ol,h1,h2,h3,p,img,video,iframe,form,button,figure")) {
    if (blocks.length >= 600) break
    const rect = el.getBoundingClientRect()
    if (rect.width < 8 || rect.height < 8) continue
    const css = getComputedStyle(el)
    if (css.visibility === "hidden" || css.opacity === "0") continue
    const tag = el.localName
    const tokens = (el.id + " " + el.className).toLowerCase()
    const role = /\b(ad|ads|advertisement|sponsor|adslot)\b/.test(tokens) ? "ad"
      : tag === "video" || /\b(video|player)\b/.test(tokens) ? "video"
      : el.querySelectorAll(":scope > article").length >= 2 ? "stories"
      : tag === "iframe" ? "embed" : tag
    if (role === "div" && el.childElementCount < 2 && !/grid|flex/.test(css.display)) continue
    let parent = el.parentElement
    while (parent && !ids.has(parent)) parent = parent.parentElement
    const id = blocks.length
    ids.set(el, id)
    blocks.push({
      id, parent: ids.get(parent) ?? null, role,
      box: [rect.x + scrollX, rect.y + scrollY, rect.width, rect.height].map(Math.round),
      display: css.display, tracks: css.gridTemplateColumns, gap: css.gap,
      direction: css.flexDirection, order: css.order, padding: css.padding,
      align: css.textAlign, size: css.fontSize, weight: css.fontWeight,
      color: css.color, background: css.backgroundColor, fit: css.objectFit
    })
  }
  return { width: innerWidth, height: innerHeight, blocks }
})()
